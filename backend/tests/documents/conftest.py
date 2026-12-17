"""Fixtures de los tests del guardado de documentos (ACO-043).

Cada test usa su propia base migrada, como la fixture de ACO-038, y se salta
si falta `DATABASE_URL`. Los extractores y servicios de anonimización se
sustituyen por dobles sin modelo ni red (ficha §9).
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Engine

from app.api.anonymization import (
    get_anonymization_service,
    get_document_extractor,
)
from app.api.auth import get_current_user, get_jwks_client
from app.db.audit_roles import ensure_audit_roles
from app.db.session import dispose_engine
from app.main import app
from app.services.anonymization.config import (
    DOCUMENT_THRESHOLD_ENV,
    FINDING_THRESHOLD_ENV,
)

BACKEND = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND / "alembic.ini"


def _base_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        pytest.skip(
            "DATABASE_URL no está definida: los tests de documentos "
            "necesitan PostgreSQL con pgvector (docker compose up -d postgres)"
        )
    return url


def _admin_engine(url: sa.URL) -> Engine:
    return sa.create_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )


@pytest.fixture
def database_url() -> Iterator[str]:
    base = sa.engine.make_url(_base_url())
    name = f"acompas_docs_{uuid.uuid4().hex[:12]}"
    admin = _admin_engine(base)
    try:
        with admin.connect() as connection:
            connection.execute(sa.text(f'CREATE DATABASE "{name}" TEMPLATE template0'))
        yield base.set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(
                sa.text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
            )
        admin.dispose()


@pytest.fixture
def migrated(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    monkeypatch.setenv("DATABASE_URL", database_url)
    engine = sa.create_engine(database_url)
    try:
        ensure_audit_roles(engine)
    finally:
        engine.dispose()
    command.upgrade(Config(str(ALEMBIC_INI)), "head")
    dispose_engine()
    yield database_url
    dispose_engine()


@pytest.fixture
def engine(migrated: str) -> Iterator[Engine]:
    engine = sa.create_engine(migrated)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def clean_overrides():
    yield
    app.dependency_overrides.pop(get_document_extractor, None)
    app.dependency_overrides.pop(get_anonymization_service, None)
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_jwks_client, None)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv(FINDING_THRESHOLD_ENV, raising=False)
    monkeypatch.delenv(DOCUMENT_THRESHOLD_ENV, raising=False)
    monkeypatch.delenv("TRUSTED_PROXIES", raising=False)
