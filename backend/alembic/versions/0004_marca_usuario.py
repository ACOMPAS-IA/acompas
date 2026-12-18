"""Fila del catálogo `[MARCA_USUARIO]` para el Nivel 3 (ACO-036).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18

Añade a `tipo_etiqueta` la fila de la marca manual del paciente con UUID fijo
y la descripción de ACO-036 P3. El `tipo_entidad='MARCA_USUARIO'` vive en
`etiqueta_anonimizacion`, no en el catálogo (ADR-027 §6).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ETIQUETA = "[MARCA_USUARIO]"
DESCRIPCION = "Marca manual del paciente (Nivel 3)"
UUID_MARCA = uuid.UUID("03600000-0000-4000-8000-000000000001")


def upgrade() -> None:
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
                "tipo_etiqueta_id": UUID_MARCA,
                "etiqueta": ETIQUETA,
                "descripcion": DESCRIPCION,
            }
        ],
    )


def downgrade() -> None:
    tipo_etiqueta = sa.table(
        "tipo_etiqueta",
        sa.column("tipo_etiqueta_id", postgresql.UUID(as_uuid=True)),
    )
    op.execute(
        tipo_etiqueta.delete().where(
            tipo_etiqueta.c.tipo_etiqueta_id == UUID_MARCA
        )
    )
