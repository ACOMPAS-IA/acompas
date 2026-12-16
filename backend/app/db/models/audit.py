"""Auditoría de accesos y operaciones sensibles (ACO-039).

Dos tablas con la forma de ADR-024 §3: `auditoria` guarda los cuatro eventos
generales y `auditoria_retencion` guarda `documento_retenido` con fecha sin
hora, tipo de documento y motivo. Ninguna tiene `detalle` ni texto libre.

Las funciones, los índices y los privilegios viven en la migración `0002`
(ADR-024 §4 y §8): aquí solo se declara la forma que Alembic compara.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Listas cerradas de ADR-024 §1 y §2. El `CHECK` de la migración las repite; si
# se añade un evento, se cambian las dos y el ADR (ADR-024 §1).
ACCIONES = (
    "documento_cargado",
    "documento_borrado",
    "historial_consultado",
    "cuenta_borrada",
)
ACTORES = ("paciente", "administrador", "sistema")
ENTIDADES = ("documento", "historial", "paciente")
RESULTADOS = ("exito", "error")
MOTIVOS = ("baja_confianza",)


def _lista(valores: tuple[str, ...]) -> str:
    """Lista de literales para un `CHECK ... IN (...)`."""
    return ", ".join(f"'{valor}'" for valor in valores)


class Auditoria(Base):
    """Evento de acceso u operación sensible (ADR-024 §3).

    `paciente_id`, `actor_id`, `entidad_id` e `ip_origen` admiten nulo porque
    la anonimización del paciente borrado los deja a nulo (ADR-024 §6). No hay
    `detalle`: un campo de texto libre podría llevar contenido clínico.
    """

    __tablename__ = "auditoria"
    __table_args__ = (
        CheckConstraint(f"accion IN ({_lista(ACCIONES)})", name="accion"),
        CheckConstraint(f"actor_tipo IN ({_lista(ACTORES)})", name="actor_tipo"),
        CheckConstraint(
            f"entidad_afectada IN ({_lista(ENTIDADES)})", name="entidad_afectada"
        ),
        CheckConstraint(f"resultado IN ({_lista(RESULTADOS)})", name="resultado"),
        # El índice del E/R §4 y el de la purga (ADR-024 §3).
        Index("ix_auditoria_paciente_id_ocurrido_en", "paciente_id", "ocurrido_en"),
        Index("ix_auditoria_ocurrido_en", "ocurrido_en"),
    )

    auditoria_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    accion: Mapped[str] = mapped_column(String, nullable=False)
    actor_tipo: Mapped[str] = mapped_column(String, nullable=False)
    # Actor polimórfico: puede ser un paciente o un administrador, sin una
    # única tabla a la que apuntar (ADR-024 §2).
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    paciente_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("paciente.paciente_id", ondelete="RESTRICT"),
    )
    entidad_afectada: Mapped[str] = mapped_column(String, nullable=False)
    # También polimórfico, sin clave foránea (ADR-024 §2).
    entidad_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Dato personal: solo la IP del cliente, y solo aquí (ADR-024 §3).
    ip_origen: Mapped[str | None] = mapped_column(String(45))
    resultado: Mapped[str] = mapped_column(String, nullable=False)
    ocurrido_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AuditoriaRetencion(Base):
    """Registro mínimo de un documento retenido (#81; ADR-024 §3).

    Sin paciente, actor, entidad, IP ni texto libre: fecha UTC sin hora, tipo
    de documento y motivo de enumeración cerrada.
    """

    __tablename__ = "auditoria_retencion"
    __table_args__ = (
        CheckConstraint(f"motivo IN ({_lista(MOTIVOS)})", name="motivo"),
        Index("ix_auditoria_retencion_ocurrido_en", "ocurrido_en"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    ocurrido_en: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        server_default=text("(now() AT TIME ZONE 'UTC')::date"),
    )
    # Mientras la subida no pida el tipo, vale `desconocido` (#81).
    tipo_documento: Mapped[str] = mapped_column(
        String, nullable=False, server_default=text("'desconocido'")
    )
    motivo: Mapped[str] = mapped_column(String, nullable=False)
