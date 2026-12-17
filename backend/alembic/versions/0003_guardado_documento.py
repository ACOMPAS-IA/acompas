"""Guardado del documento anonimizado (ACO-043)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17

Añade `documento.texto_anonimizado TEXT NOT NULL` y retira `ruta_almacen`
(ADR-030), siembra el catálogo `tipo_etiqueta` de ACO-023 P8 sin numeración y
sustituye la unicidad de `etiqueta_anonimizacion` por una fila por mención
(ACO-043 P1 y P3). No hay datos reales que migrar (ADR-008): los datos
sintéticos locales se vuelven a sembrar.

`downgrade` revierte en orden sobre una base vacía de la fixture de ACO-038.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UNICA_ANTIGUA = "uq_etiqueta_anonimizacion_documento_id"
UNICA_NUEVA = "uq_etiqueta_anonimizacion_documento_tipo_numero_pos"

# Las 19 etiquetas de ACO-023 P8 sin numeración (ACO-043 P1 y §8.2). Sin
# `[MARCA_USUARIO]`, que añade ACO-036. Los UUID son fijos para que `upgrade`
# sea determinista.
ETIQUETAS = (
    "[PACIENTE]",
    "[SANITARIO]",
    "[FAMILIAR]",
    "[PERSONA]",
    "[DNI]",
    "[NIE]",
    "[NHC]",
    "[ID_ASEGURAMIENTO]",
    "[ID_CONTACTO]",
    "[ID_EMPLEO]",
    "[ID_TITULACION]",
    "[TELEFONO]",
    "[EMAIL]",
    "[DIRECCION]",
    "[FECHA_NACIMIENTO]",
    "[HOSPITAL]",
    "[CENTRO_SALUD]",
    "[INSTITUCION]",
    "[TERRITORIO]",
)


def _uuid_etiqueta(indice: int) -> uuid.UUID:
    return uuid.UUID(f"04300000-0000-4000-8000-{indice:012d}")


def upgrade() -> None:
    # `texto_anonimizado` se añade NOT NULL sin `server_default`: sobre una
    # base con filas de `documento` (sintéticos locales viejos) el `upgrade`
    # falla; hay que vaciarlas o recrear la base (ADR-008; ficha §8.1).
    op.add_column(
        "documento",
        sa.Column("texto_anonimizado", sa.Text(), nullable=False),
    )
    op.drop_column("documento", "ruta_almacen")

    tipo_etiqueta = sa.table(
        "tipo_etiqueta",
        sa.column("tipo_etiqueta_id", postgresql.UUID(as_uuid=True)),
        sa.column("etiqueta", sa.String()),
        sa.column("descripcion", sa.Text()),
    )
    op.bulk_insert(
        tipo_etiqueta,
        [
            {
                "tipo_etiqueta_id": _uuid_etiqueta(indice),
                "etiqueta": etiqueta,
                "descripcion": None,
            }
            for indice, etiqueta in enumerate(ETIQUETAS, start=1)
        ],
    )

    op.drop_constraint(
        UNICA_ANTIGUA, "etiqueta_anonimizacion", type_="unique"
    )
    op.create_unique_constraint(
        UNICA_NUEVA,
        "etiqueta_anonimizacion",
        ["documento_id", "tipo_etiqueta_id", "numero", "posicion_inicio"],
    )


def downgrade() -> None:
    op.drop_constraint(
        UNICA_NUEVA, "etiqueta_anonimizacion", type_="unique"
    )
    op.create_unique_constraint(
        UNICA_ANTIGUA,
        "etiqueta_anonimizacion",
        ["documento_id", "tipo_etiqueta_id", "numero"],
    )

    tipo_etiqueta = sa.table(
        "tipo_etiqueta",
        sa.column("tipo_etiqueta_id", postgresql.UUID(as_uuid=True)),
    )
    op.execute(
        tipo_etiqueta.delete().where(
            tipo_etiqueta.c.tipo_etiqueta_id.in_(
                [_uuid_etiqueta(indice) for indice in range(1, len(ETIQUETAS) + 1)]
            )
        )
    )

    op.add_column(
        "documento",
        sa.Column("ruta_almacen", sa.String(), nullable=False),
    )
    op.drop_column("documento", "texto_anonimizado")
