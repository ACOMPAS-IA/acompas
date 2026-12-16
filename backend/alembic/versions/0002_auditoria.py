"""Auditoría de accesos y operaciones sensibles (ACO-039)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14

Crea las dos tablas de ADR-024 §3, sus índices, las funciones de registro,
purga, anonimización y vencimiento, y los `GRANT`/`REVOKE` de §4.

Los cinco roles los crea el despliegue (`scripts/apply-audit-roles.sh`), no
esta migración. Las tablas y las funciones pertenecen a `audit_owner`, sin
`LOGIN`: es el propietario dedicado no superusuario que ADR-024 §4 exige para
la purga. La migración corre con un superusuario en local y en la CI; el rol
del despliegue es de ACO-054.

`downgrade` no deja tablas, funciones ni privilegios de auditoría. Los roles
se quedan: los crea el despliegue y son suyos.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Firmas completas para `GRANT`, `REVOKE` y `DROP` (PostgreSQL identifica la
# función por sus tipos de argumento).
REGISTRAR = "public.auditoria_registrar(text, text, uuid, uuid, text, uuid, varchar, text)"
PURGAR = "public.auditoria_purgar()"
ANONIMIZAR = "public.auditoria_anonimizar(uuid)"
VENCIMIENTO = "public.auditoria_vencimiento(timestamptz)"


def upgrade() -> None:
    op.create_table(
        "auditoria",
        sa.Column(
            "auditoria_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Lista cerrada de los cuatro eventos generales; `documento_retenido`
        # solo vive en `auditoria_retencion` (ADR-024 §1).
        sa.Column("accion", sa.String(), nullable=False),
        sa.Column("actor_tipo", sa.String(), nullable=False),
        # Actor y entidad polimórficos, sin clave foránea (ADR-024 §2).
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        # Nulo porque la anonimización lo deja a nulo; la fila de `paciente`
        # no se borra (ADR-024 §6; ADR-025 §2).
        sa.Column("paciente_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entidad_afectada", sa.String(), nullable=False),
        sa.Column("entidad_id", postgresql.UUID(as_uuid=True), nullable=True),
        # Dato personal: la IP del cliente y nada más (ADR-024 §3).
        sa.Column("ip_origen", sa.String(length=45), nullable=True),
        sa.Column("resultado", sa.String(), nullable=False),
        sa.Column(
            "ocurrido_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "accion IN ('documento_cargado', 'documento_borrado', "
            "'historial_consultado', 'cuenta_borrada')",
            name="ck_auditoria_accion",
        ),
        sa.CheckConstraint(
            "actor_tipo IN ('paciente', 'administrador', 'sistema')",
            name="ck_auditoria_actor_tipo",
        ),
        sa.CheckConstraint(
            "entidad_afectada IN ('documento', 'historial', 'paciente')",
            name="ck_auditoria_entidad_afectada",
        ),
        sa.CheckConstraint(
            "resultado IN ('exito', 'error')",
            name="ck_auditoria_resultado",
        ),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["paciente.paciente_id"],
            name="fk_auditoria_paciente_id",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("auditoria_id", name="pk_auditoria"),
    )
    op.create_index(
        "ix_auditoria_paciente_id_ocurrido_en",
        "auditoria",
        ["paciente_id", "ocurrido_en"],
        unique=False,
    )
    op.create_index(
        "ix_auditoria_ocurrido_en",
        "auditoria",
        ["ocurrido_en"],
        unique=False,
    )

    op.create_table(
        "auditoria_retencion",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Fecha UTC sin hora (#81; ADR-024 §3).
        sa.Column(
            "ocurrido_en",
            sa.Date(),
            nullable=False,
            server_default=sa.text("(now() AT TIME ZONE 'UTC')::date"),
        ),
        sa.Column(
            "tipo_documento",
            sa.String(),
            nullable=False,
            server_default=sa.text("'desconocido'"),
        ),
        sa.Column("motivo", sa.String(), nullable=False),
        sa.CheckConstraint(
            "motivo IN ('baja_confianza')",
            name="ck_auditoria_retencion_motivo",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_auditoria_retencion"),
    )
    op.create_index(
        "ix_auditoria_retencion_ocurrido_en",
        "auditoria_retencion",
        ["ocurrido_en"],
        unique=False,
    )

    # `auditoria_vencimiento` es la regla única de los seis meses naturales:
    # fecha del día UTC de `ocurrido_en` más seis meses, con el ajuste al
    # último día del mes cuando el día no existe (ADR-024 §8).
    op.execute(
        """
        CREATE FUNCTION public.auditoria_vencimiento(ocurrido_en timestamptz)
        RETURNS date
        LANGUAGE sql
        STABLE
        SET search_path = pg_catalog, public
        AS $$
            SELECT ((ocurrido_en AT TIME ZONE 'UTC')::date
                    + INTERVAL '6 months')::date
        $$
        """
    )

    # La lista cerrada la validan los `CHECK`; el identificador lo genera el
    # servidor y se inserta sin `RETURNING`, porque `INSERT ... RETURNING`
    # exige `SELECT` y `acompas_app` no lee (ficha P4).
    op.execute(
        """
        CREATE FUNCTION public.auditoria_registrar(
            p_accion text,
            p_actor_tipo text,
            p_actor_id uuid,
            p_paciente_id uuid,
            p_entidad_afectada text,
            p_entidad_id uuid,
            p_ip_origen varchar,
            p_resultado text
        )
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY INVOKER
        SET search_path = pg_catalog, public
        AS $$
        DECLARE
            v_auditoria_id uuid := gen_random_uuid();
        BEGIN
            INSERT INTO public.auditoria (
                auditoria_id, accion, actor_tipo, actor_id, paciente_id,
                entidad_afectada, entidad_id, ip_origen, resultado
            ) VALUES (
                v_auditoria_id, p_accion, p_actor_tipo, p_actor_id,
                p_paciente_id, p_entidad_afectada, p_entidad_id,
                p_ip_origen, p_resultado
            );
            RETURN v_auditoria_id;
        END;
        $$
        """
    )

    # Purga las dos tablas con la misma regla. No acepta fechas: el corte se
    # calcula dentro, fila a fila (ADR-024 §8; #81).
    op.execute(
        """
        CREATE FUNCTION public.auditoria_purgar()
        RETURNS bigint
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
        DECLARE
            v_auditoria bigint := 0;
            v_retencion bigint := 0;
        BEGIN
            DELETE FROM public.auditoria
            WHERE public.auditoria_vencimiento(ocurrido_en)
                  < (now() AT TIME ZONE 'UTC')::date;
            GET DIAGNOSTICS v_auditoria = ROW_COUNT;

            DELETE FROM public.auditoria_retencion
            WHERE (ocurrido_en + INTERVAL '6 months')::date
                  < (now() AT TIME ZONE 'UTC')::date;
            GET DIAGNOSTICS v_retencion = ROW_COUNT;

            RETURN v_auditoria + v_retencion;
        END;
        $$
        """
    )

    # Anula los cuatro identificadores en todas las filas del UUID, incluida
    # la del evento final. No borra filas: se conserva el hecho, no el
    # vínculo (ADR-024 §6).
    op.execute(
        """
        CREATE FUNCTION public.auditoria_anonimizar(p_paciente_id uuid)
        RETURNS bigint
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $$
        DECLARE
            v_actualizadas bigint := 0;
        BEGIN
            UPDATE public.auditoria
            SET paciente_id = NULL,
                actor_id = NULL,
                entidad_id = NULL,
                ip_origen = NULL
            WHERE paciente_id = p_paciente_id
               OR actor_id = p_paciente_id
               OR entidad_id = p_paciente_id;
            GET DIAGNOSTICS v_actualizadas = ROW_COUNT;
            RETURN v_actualizadas;
        END;
        $$
        """
    )

    # Propietario dedicado no superusuario (ADR-024 §4). En local y en la CI
    # la migración corre como superusuario; el rol del despliegue es de
    # ACO-054.
    for firma in (REGISTRAR, PURGAR, ANONIMIZAR, VENCIMIENTO):
        op.execute(f"ALTER FUNCTION {firma} OWNER TO audit_owner")
    op.execute("ALTER TABLE public.auditoria OWNER TO audit_owner")
    op.execute("ALTER TABLE public.auditoria_retencion OWNER TO audit_owner")

    # `PUBLIC` no puede nada en las tablas ni en las funciones (ADR-024 §4).
    op.execute(
        "REVOKE ALL ON TABLE public.auditoria, public.auditoria_retencion "
        "FROM PUBLIC"
    )
    for firma in (REGISTRAR, PURGAR, ANONIMIZAR, VENCIMIENTO):
        op.execute(f"REVOKE ALL ON FUNCTION {firma} FROM PUBLIC")

    op.execute(
        "GRANT USAGE ON SCHEMA public TO "
        "acompas_app, audit_reader, audit_retention, audit_erasure"
    )
    op.execute(
        "GRANT INSERT ON TABLE public.auditoria, public.auditoria_retencion "
        "TO acompas_app"
    )
    op.execute(
        "GRANT SELECT ON TABLE public.auditoria, public.auditoria_retencion "
        "TO audit_reader"
    )
    op.execute(f"GRANT EXECUTE ON FUNCTION {REGISTRAR} TO acompas_app")
    op.execute(f"GRANT EXECUTE ON FUNCTION {PURGAR} TO audit_retention")
    op.execute(f"GRANT EXECUTE ON FUNCTION {ANONIMIZAR} TO audit_erasure")


def downgrade() -> None:
    for firma in (REGISTRAR, PURGAR, ANONIMIZAR, VENCIMIENTO):
        op.execute(f"DROP FUNCTION IF EXISTS {firma}")

    op.execute(
        "REVOKE USAGE ON SCHEMA public FROM "
        "acompas_app, audit_reader, audit_retention, audit_erasure"
    )

    op.drop_index(
        "ix_auditoria_retencion_ocurrido_en", table_name="auditoria_retencion"
    )
    op.drop_index("ix_auditoria_ocurrido_en", table_name="auditoria")
    op.drop_index(
        "ix_auditoria_paciente_id_ocurrido_en", table_name="auditoria"
    )
    op.drop_table("auditoria_retencion")
    op.drop_table("auditoria")
