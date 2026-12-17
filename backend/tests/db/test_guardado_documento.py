"""Migración, catálogo y unicidad del guardado (ACO-043: AC-01, AC-02, AC-03)."""

from __future__ import annotations

import importlib.util
import uuid
from datetime import datetime
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

BACKEND = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND / "alembic.ini"
MIGRACION = BACKEND / "alembic" / "versions" / "0003_guardado_documento.py"

AHORA = datetime(2026, 12, 17, 10, 0, 0)


def config() -> Config:
    return Config(str(ALEMBIC_INI))


def _migracion():
    spec = importlib.util.spec_from_file_location("migracion_0003", MIGRACION)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_catalogo_tiene_las_19_filas_con_uuid_fijo(engine: Engine) -> None:
    """AC-02: 19 etiquetas sin numeral, UUID fijo y sin `[MARCA_USUARIO]`."""
    with engine.connect() as connection:
        filas = connection.execute(
            sa.text(
                "SELECT tipo_etiqueta_id, etiqueta, descripcion "
                "FROM tipo_etiqueta ORDER BY etiqueta"
            )
        ).all()

    migracion = _migracion()
    assert len(filas) == 19
    assert {fila.etiqueta for fila in filas} == set(migracion.ETIQUETAS)
    assert "[MARCA_USUARIO]" not in {fila.etiqueta for fila in filas}
    assert {fila.descripcion for fila in filas} == {None}
    esperados = {
        etiqueta: migracion._uuid_etiqueta(indice)
        for indice, etiqueta in enumerate(migracion.ETIQUETAS, start=1)
    }
    assert {fila.etiqueta: fila.tipo_etiqueta_id for fila in filas} == esperados


def test_downgrade_restaura_el_esquema_y_retira_el_catalogo(
    migrated: str,
) -> None:
    """AC-01 y AC-02: bajar a `0002` y volver a subir."""
    command.downgrade(config(), "0002")
    engine = sa.create_engine(migrated)
    try:
        inspector = inspect(engine)
        documento = {
            columna["name"] for columna in inspector.get_columns("documento")
        }
        assert "ruta_almacen" in documento
        assert "texto_anonimizado" not in documento
        with engine.connect() as connection:
            assert (
                connection.execute(
                    sa.text("SELECT count(*) FROM tipo_etiqueta")
                ).scalar_one()
                == 0
            )
    finally:
        engine.dispose()

    command.upgrade(config(), "head")
    command.check(config())
    engine = sa.create_engine(migrated)
    try:
        with engine.connect() as connection:
            assert (
                connection.execute(
                    sa.text("SELECT count(*) FROM tipo_etiqueta")
                ).scalar_one()
                == 19
            )
    finally:
        engine.dispose()


def test_unicidad_de_etiquetas_admite_mismo_numero_en_distinta_posicion(
    engine: Engine,
) -> None:
    """AC-03: una fila por mención; misma clave y misma posición se rechaza."""
    paciente_id = uuid.uuid4()
    documento_id = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO paciente (paciente_id, creado_en, activo) "
                "VALUES (:paciente_id, :creado_en, true)"
            ),
            {"paciente_id": paciente_id, "creado_en": AHORA},
        )
        connection.execute(
            sa.text(
                "INSERT INTO documento (documento_id, paciente_id, nombre, "
                "texto_anonimizado, hash_fichero, estado_anon, creado_en, "
                "hash_texto_anonimizado) VALUES (:documento_id, :paciente_id, "
                "'Documento - 2026-12-17', '[SANITARIO_1] y [SANITARIO_1]', "
                ":hash_fichero, 'pendiente', :creado_en, :hash_texto)"
            ),
            {
                "documento_id": documento_id,
                "paciente_id": paciente_id,
                "hash_fichero": "a" * 64,
                "creado_en": AHORA,
                "hash_texto": "b" * 64,
            },
        )
        tipo_etiqueta_id = connection.execute(
            sa.text(
                "SELECT tipo_etiqueta_id FROM tipo_etiqueta "
                "WHERE etiqueta = '[SANITARIO]'"
            )
        ).scalar_one()

        def insertar(posicion: int) -> None:
            connection.execute(
                sa.text(
                    "INSERT INTO etiqueta_anonimizacion (etiqueta_id, "
                    "documento_id, tipo_etiqueta_id, numero, tipo_entidad, "
                    "fuente, confirmada, posicion_inicio, posicion_fin) "
                    "VALUES (:etiqueta_id, :documento_id, :tipo_etiqueta_id, "
                    "1, 'PERSONAL_SANITARIO', 'presidio', true, :posicion, "
                    ":fin)"
                ),
                {
                    "etiqueta_id": uuid.uuid4(),
                    "documento_id": documento_id,
                    "tipo_etiqueta_id": tipo_etiqueta_id,
                    "posicion": posicion,
                    "fin": posicion + len("[SANITARIO_1]"),
                },
            )

        insertar(0)
        insertar(16)

    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "INSERT INTO etiqueta_anonimizacion (etiqueta_id, "
                    "documento_id, tipo_etiqueta_id, numero, tipo_entidad, "
                    "fuente, confirmada, posicion_inicio, posicion_fin) "
                    "VALUES (:etiqueta_id, :documento_id, :tipo_etiqueta_id, "
                    "1, 'PERSONAL_SANITARIO', 'presidio', true, 0, 13)"
                ),
                {
                    "etiqueta_id": uuid.uuid4(),
                    "documento_id": documento_id,
                    "tipo_etiqueta_id": tipo_etiqueta_id,
                },
            )
