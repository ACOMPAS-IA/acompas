"""Altas simultáneas y violación concurrente de unicidad (ACO-043: AC-09, AC-10)."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.db.session import get_engine
from app.main import app
from app.services.documents import service as documents_service

from .helpers import (
    PDF_BYTES,
    FakeExtractor,
    auth_as,
    install,
    sha256,
    standard_service,
)

URL = "/api/documents"


def _subir(data: bytes, barrera: threading.Barrier):
    cliente = TestClient(app)
    barrera.wait(timeout=10)
    return cliente.post(
        URL, files={"file": ("sintetico.pdf", data, "application/pdf")}
    )


def test_dos_altas_simultaneas_con_dos_previos_dejan_tres(
    migrated: str, engine: Engine
) -> None:
    """AC-09: una 201 y una 409 `limit_exceeded`; nunca cuatro filas."""
    paciente = uuid.uuid4()
    ahora = datetime.now(UTC).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO paciente (paciente_id, creado_en, activo) "
                "VALUES (:id, :creado, true)"
            ),
            {"id": paciente, "creado": ahora},
        )
        for indice in range(2):
            connection.execute(
                sa.text(
                    "INSERT INTO documento (documento_id, paciente_id, nombre, "
                    "texto_anonimizado, hash_fichero, estado_anon, creado_en, "
                    "hash_texto_anonimizado) VALUES (:doc, :paciente, "
                    "'Documento - 2026-12-17', :texto, :hash_f, 'pendiente', "
                    ":creado, :hash_t)"
                ),
                {
                    "doc": uuid.uuid4(),
                    "paciente": paciente,
                    "texto": f"Texto previo {indice}",
                    "hash_f": f"{indice + 1:064x}",
                    "creado": ahora,
                    "hash_t": f"{indice + 11:064x}",
                },
            )
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])

    barrera = threading.Barrier(2)
    datos = [
        b"%PDF-1.7\n" + bytes([10]) * 512,
        b"%PDF-1.7\n" + bytes([11]) * 512,
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futuros = [pool.submit(_subir, data, barrera) for data in datos]
        respuestas = [futuro.result(timeout=30) for futuro in futuros]

    codigos = sorted(respuesta.status_code for respuesta in respuestas)
    assert codigos == [201, 409]
    rechazo = next(r for r in respuestas if r.status_code == 409)
    assert rechazo.json() == {"detail": "limit_exceeded"}

    with engine.connect() as connection:
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM documento "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 3
        )
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM auditoria "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 1
        )


def test_dos_altas_simultaneas_del_mismo_fichero_dejan_una(
    migrated: str, engine: Engine
) -> None:
    """AC-09 y AC-10: una 201 y una 409 `duplicate_document`, sin 500."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])

    barrera = threading.Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futuros = [
            pool.submit(_subir, PDF_BYTES, barrera) for _ in range(2)
        ]
        respuestas = [futuro.result(timeout=30) for futuro in futuros]

    codigos = sorted(respuesta.status_code for respuesta in respuestas)
    assert codigos == [201, 409]
    rechazo = next(r for r in respuestas if r.status_code == 409)
    assert rechazo.json() == {"detail": "duplicate_document"}

    with engine.connect() as connection:
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM documento "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 1
        )
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM auditoria "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 1
        )


def test_violacion_concurrente_de_unicidad_devuelve_409(
    migrated: str, engine: Engine, monkeypatch
) -> None:
    """AC-10: `uq_documento_paciente_id` capturada y traducida a 409."""
    paciente = uuid.uuid4()
    ahora = datetime.now(UTC).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO paciente (paciente_id, creado_en, activo) "
                "VALUES (:id, :creado, true)"
            ),
            {"id": paciente, "creado": ahora},
        )
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])

    # Se simula que otra transacción confirma la misma clave justo entre la
    # comprobación de duplicado y el INSERT del documento.
    monkeypatch.setattr(
        documents_service,
        "_asegurar_paciente_bloqueado",
        lambda session, paciente_id, momento: None,
    )
    motor_externo = sa.create_engine(migrated)
    disparado = {"hecho": False}

    def insertar_conflictivo():
        with motor_externo.begin() as connection:
            connection.execute(
                sa.text(
                    "INSERT INTO documento (documento_id, paciente_id, nombre, "
                    "texto_anonimizado, hash_fichero, estado_anon, creado_en, "
                    "hash_texto_anonimizado) VALUES (:doc, :paciente, "
                    "'Documento - 2026-12-17', 'Texto ajeno.', :hash_f, "
                    "'pendiente', :creado, :hash_t)"
                ),
                {
                    "doc": uuid.uuid4(),
                    "paciente": paciente,
                    "hash_f": sha256(PDF_BYTES),
                    "creado": ahora,
                    "hash_t": "f" * 64,
                },
            )

    def antes_de_ejecutar(
        conn, cursor, statement, parameters, context, executemany
    ):
        if disparado["hecho"]:
            return
        if statement.lstrip().lower().startswith("insert into documento"):
            disparado["hecho"] = True
            insertar_conflictivo()

    motor_app = get_engine()
    event.listen(motor_app, "before_cursor_execute", antes_de_ejecutar)
    try:
        response = TestClient(app).post(
            URL, files={"file": ("sintetico.pdf", PDF_BYTES, "application/pdf")}
        )
    finally:
        event.remove(motor_app, "before_cursor_execute", antes_de_ejecutar)
        motor_externo.dispose()

    assert disparado["hecho"] is True
    assert response.status_code == 409
    assert response.json() == {"detail": "duplicate_document"}
    with engine.connect() as connection:
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM documento "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 1
        )
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM auditoria "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 0
        )
