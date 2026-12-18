"""Alta de texto para `.txt` por `POST /api/documents/text` (ACO-036).

Reutiliza la transacción del alta de ACO-043 sin extractor: se envía el texto
ya leído y validado en el cliente. Datos sintéticos, sin red ni modelos.
"""

from __future__ import annotations

import logging
import uuid

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine

from app.main import app

from .helpers import (
    DNI,
    NAME,
    TEXT,
    auth_as,
    install,
    service_with,
    sha256,
    sha256_text,
    standard_service,
)

URL = "/api/documents/text"
CONTRACT_FIELDS = {
    "status",
    "confidence",
    "anonymized_text",
    "entities_count",
    "reason",
}
client = TestClient(app)


def contar(connection, tabla: str, paciente: uuid.UUID | None = None) -> int:
    if paciente is None:
        return connection.execute(
            sa.text(f"SELECT count(*) FROM {tabla}")
        ).scalar_one()
    return connection.execute(
        sa.text(f"SELECT count(*) FROM {tabla} WHERE paciente_id = :id"),
        {"id": paciente},
    ).scalar_one()


def documento_de(connection, documento_id: uuid.UUID) -> dict:
    return dict(
        connection.execute(
            sa.text("SELECT * FROM documento WHERE documento_id = :id"),
            {"id": documento_id},
        ).mappings().one()
    )


def test_alta_de_texto_guarda_documento_etiquetas_hash_y_auditoria(
    migrated: str, engine: Engine
) -> None:
    """Mismo alta que ACO-043 con `hash_fichero` del UTF-8 del texto."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, analyzer = standard_service()
    install(service=service)

    response = client.post(URL, json={"text": TEXT})

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"documento_id"}
    documento_id = uuid.UUID(body["documento_id"])
    assert analyzer.calls == 1
    assert NAME not in response.text and DNI not in response.text

    canonical = "Paciente: [PACIENTE]. DNI: [DNI]."
    with engine.connect() as connection:
        documento = documento_de(connection, documento_id)
        assert documento["paciente_id"] == paciente
        assert documento["texto_anonimizado"] == canonical
        assert documento["hash_fichero"] == sha256(TEXT.encode("utf-8"))
        assert documento["hash_texto_anonimizado"] == sha256_text(canonical)
        assert documento["estado_anon"] == "pendiente"
        assert documento["validado_en"] is None
        assert documento["posiciones_validas"] is True
        filas = connection.execute(
            sa.text(
                "SELECT e.tipo_entidad, e.fuente, e.confirmada, "
                "e.posicion_inicio, e.posicion_fin, t.etiqueta "
                "FROM etiqueta_anonimizacion e "
                "JOIN tipo_etiqueta t "
                "ON t.tipo_etiqueta_id = e.tipo_etiqueta_id "
                "WHERE e.documento_id = :id ORDER BY e.posicion_inicio"
            ),
            {"id": documento_id},
        ).mappings().all()
        assert len(filas) == 2
        for fila in filas:
            assert canonical[
                fila["posicion_inicio"] : fila["posicion_fin"]
            ] == fila["etiqueta"]
            assert fila["fuente"] == "presidio"
            assert fila["confirmada"] is True

        auditoria = connection.execute(
            sa.text("SELECT accion, actor_tipo, paciente_id, entidad_id FROM auditoria")
        ).mappings().one()
        assert auditoria["accion"] == "documento_cargado"
        assert auditoria["actor_tipo"] == "paciente"
        assert auditoria["paciente_id"] == paciente
        assert auditoria["entidad_id"] == documento_id


def test_retenido_e_ilegible_responden_200_y_no_guardan_nada(
    migrated: str, engine: Engine
) -> None:
    """Mismo contrato de ACO-043: un resultado no validado no deja rastro."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, analyzer = service_with(TEXT, [("ES_DNI", TEXT, DNI, 0.5)])
    install(service=service)

    retenido = client.post(URL, json={"text": TEXT})
    assert retenido.status_code == 200
    body = retenido.json()
    assert set(body) == CONTRACT_FIELDS
    assert body["status"] == "retenido"
    assert body["reason"] == "baja_confianza"
    assert body["anonymized_text"] is None
    assert analyzer.calls == 1

    vacio = client.post(URL, json={"text": "   "})
    assert vacio.status_code == 200
    assert vacio.json()["status"] == "ilegible"
    assert vacio.json()["reason"] == "texto_vacio"
    assert analyzer.calls == 1

    with engine.connect() as connection:
        assert contar(connection, "documento") == 0
        assert contar(connection, "etiqueta_anonimizacion") == 0
        assert contar(connection, "auditoria") == 0
        assert contar(connection, "paciente") == 0


def test_duplicado_limite_inactivo_y_largo(
    migrated: str, engine: Engine
) -> None:
    """Errores del alta reutilizados por la entrada de texto."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, analyzer = service_with(TEXT, [])
    install(service=service)

    primero = client.post(URL, json={"text": "Documento sintético uno."})
    assert primero.status_code == 201
    assert analyzer.calls == 1
    repetido = client.post(URL, json={"text": "Documento sintético uno."})
    assert repetido.status_code == 409
    assert repetido.json() == {"detail": "duplicate_document"}
    assert analyzer.calls == 1

    assert client.post(URL, json={"text": "Documento sintético dos."}).status_code == 201
    assert client.post(URL, json={"text": "Documento sintético tres."}).status_code == 201
    assert analyzer.calls == 3
    cuarto = client.post(URL, json={"text": "Documento sintético cuatro."})
    assert cuarto.status_code == 409
    assert cuarto.json() == {"detail": "limit_exceeded"}
    assert analyzer.calls == 3
    with engine.connect() as connection:
        assert contar(connection, "documento", paciente) == 3
        assert contar(connection, "auditoria", paciente) == 3

    inactivo = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO paciente (paciente_id, creado_en, activo) "
                "VALUES (:id, :creado, false)"
            ),
            {"id": inactivo, "creado": "2026-01-01 12:00:00"},
        )
    auth_as(inactivo)
    antes = analyzer.calls
    prohibido = client.post(URL, json={"text": "Texto de paciente inactivo."})
    assert prohibido.status_code == 403
    assert prohibido.json() == {"detail": "forbidden"}
    assert analyzer.calls == antes
    with engine.connect() as connection:
        assert contar(connection, "documento", inactivo) == 0
        fila = connection.execute(
            sa.text("SELECT activo FROM paciente WHERE paciente_id = :id"),
            {"id": inactivo},
        ).mappings().one()
        assert fila["activo"] is False

    largo = client.post(URL, json={"text": NAME + "a" * 30_001})
    assert largo.status_code == 422
    assert largo.json() == {"detail": "text_too_long"}
    assert NAME not in largo.text
    assert analyzer.calls == antes


def test_validacion_saneada_y_privacidad_de_logs(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sin eco del texto ni del valor recibido; fallo inesperado saneado."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, _ = standard_service()
    install(service=service)
    caplog.clear()
    caplog.set_level(logging.INFO)

    for payload in ({}, {"text": 123}, {"texto": TEXT}):
        response = client.post(URL, json=payload)
        assert response.status_code == 422
        assert response.json() == {"detail": "invalid_request"}
        assert NAME not in response.text
        assert DNI not in response.text

    response = client.post(URL, json={"text": TEXT})
    assert response.status_code == 201
    for prohibido in (TEXT, NAME, DNI):
        assert prohibido not in response.text
        assert prohibido not in caplog.text
    with engine.connect() as connection:
        auditoria = connection.execute(
            sa.text("SELECT * FROM auditoria")
        ).mappings().one()
        texto_auditoria = str(dict(auditoria))
        for prohibido in (TEXT, NAME, DNI):
            assert prohibido not in texto_auditoria

    import app.api.documents as documents_api

    def boom(*args, **kwargs):
        raise RuntimeError(TEXT)

    monkeypatch.setattr(documents_api, "guardar_texto_documento", boom)
    caplog.clear()
    failing = TestClient(app, raise_server_exceptions=False)
    auth_as(uuid.uuid4())
    fallo = failing.post(URL, json={"text": TEXT})
    assert fallo.status_code == 500
    for prohibido in (TEXT, NAME, DNI):
        assert prohibido not in fallo.text
        assert prohibido not in caplog.text
