"""Listado de documentos del paciente (ACO-046 §8.2, AC-08).

Base propia migrada por test, como la fixture de ACO-038; se salta sin
`DATABASE_URL`. Datos inventados, sin red ni modelos.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine

from app.api.auth import get_jwks_client
from app.main import app
from app.services.auth.config import ISSUER_ENV, JWKS_URL_ENV
from app.services.documents.service import hash_texto

from .helpers import auth_as

BASE = datetime(2026, 12, 17, 10, 0)
URL = "/api/documents"


def paciente(connection, paciente_id: uuid.UUID) -> None:
    connection.execute(
        sa.text(
            "INSERT INTO paciente (paciente_id, creado_en, activo) "
            "VALUES (:id, :creado, true) ON CONFLICT DO NOTHING"
        ),
        {"id": paciente_id, "creado": BASE},
    )


def documento(
    connection,
    paciente_id: uuid.UUID,
    *,
    nombre: str,
    texto: str,
    estado: str = "validado",
    creado_en: datetime = BASE,
    documento_id: uuid.UUID | None = None,
    posiciones_validas: bool = True,
) -> uuid.UUID:
    documento_id = documento_id or uuid.uuid4()
    paciente(connection, paciente_id)
    connection.execute(
        sa.text(
            "INSERT INTO documento (documento_id, paciente_id, nombre, "
            "texto_anonimizado, hash_fichero, estado_anon, validado_en, "
            "creado_en, hash_texto_anonimizado, posiciones_validas) "
            "VALUES (:id, :paciente, :nombre, :texto, :hash_f, :estado, "
            ":validado_en, :creado, :hash_t, :posiciones)"
        ),
        {
            "id": documento_id,
            "paciente": paciente_id,
            "nombre": nombre,
            "texto": texto,
            "hash_f": uuid.uuid4().hex * 2,
            "estado": estado,
            "validado_en": creado_en if estado == "validado" else None,
            "creado": creado_en,
            "hash_t": hash_texto(texto),
            "posiciones": posiciones_validas,
        },
    )
    return documento_id


def listar(paciente_id: uuid.UUID):
    auth_as(paciente_id)
    return TestClient(app).get(URL)


def test_listado_vacio(migrated: str) -> None:
    """Un paciente sin documentos recibe la lista vacía."""
    response = listar(uuid.uuid4())

    assert response.status_code == 200
    assert response.json() == {"documentos": []}


def test_solo_documentos_del_paciente_en_orden_de_creado_en(
    engine: Engine,
) -> None:
    """AC-08: solo las filas del paciente del token, en orden ascendente."""
    mio, otro = uuid.uuid4(), uuid.uuid4()
    segundo = uuid.UUID("03600000-0000-4000-8000-000000000002")
    primero = uuid.UUID("03600000-0000-4000-8000-000000000001")
    with engine.begin() as connection:
        documento(
            connection,
            mio,
            documento_id=segundo,
            nombre="Documento · 17 dic 2026",
            texto="Texto B.",
            estado="pendiente",
            creado_en=BASE + timedelta(minutes=2),
        )
        documento(
            connection,
            otro,
            nombre="Ajeno · 17 dic 2026",
            texto="Texto ajeno.",
        )
        documento(
            connection,
            mio,
            documento_id=primero,
            nombre="Documento · 17 dic 2026",
            texto="Texto A.",
            estado="validado",
            posiciones_validas=False,
            creado_en=BASE + timedelta(minutes=1),
        )

    response = listar(mio)

    assert response.status_code == 200
    body = response.json()
    assert list(body) == ["documentos"]
    assert [fila["documento_id"] for fila in body["documentos"]] == [
        str(primero),
        str(segundo),
    ]
    assert [fila["estado_anon"] for fila in body["documentos"]] == [
        "validado",
        "pendiente",
    ]
    assert [fila["posiciones_validas"] for fila in body["documentos"]] == [
        False,
        True,
    ]


def test_campos_justos_y_creado_en_sin_sufijo_de_zona(engine: Engine) -> None:
    """AC-08 y §8.2: forma exacta, ISO UTC sin zona y sin texto ni etiquetas."""
    mio = uuid.uuid4()
    documento_id = uuid.UUID("03600000-0000-4000-8000-000000000003")
    with engine.begin() as connection:
        documento(
            connection,
            mio,
            documento_id=documento_id,
            nombre="Documento · 17 dic 2026",
            texto="Paciente: [PACIENTE].",
            creado_en=datetime(2026, 12, 17, 10, 5, 9),
        )
        tipo = connection.execute(
            sa.text(
                "SELECT tipo_etiqueta_id FROM tipo_etiqueta "
                "WHERE etiqueta = '[PACIENTE]'"
            )
        ).scalar_one()
        connection.execute(
            sa.text(
                "INSERT INTO etiqueta_anonimizacion (etiqueta_id, documento_id, "
                "tipo_etiqueta_id, numero, tipo_entidad, fuente, confirmada, "
                "posicion_inicio, posicion_fin) "
                "VALUES (:id, :doc, :tipo, 1, 'PACIENTE', 'presidio', true, 10, 20)"
            ),
            {"id": uuid.uuid4(), "doc": documento_id, "tipo": tipo},
        )

    response = listar(mio)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "documentos": [
            {
                "documento_id": str(documento_id),
                "nombre": "Documento · 17 dic 2026",
                "estado_anon": "validado",
                "posiciones_validas": True,
                "creado_en": "2026-12-17T10:05:09",
            }
        ]
    }
    creado_en = body["documentos"][0]["creado_en"]
    assert "+" not in creado_en and creado_en[-1] != "Z"
    for prohibido in (
        "texto",
        "etiquetas",
        "hash_fichero",
        "hash_texto_anonimizado",
        "paciente_id",
        "[PACIENTE]",
    ):
        assert prohibido not in response.text


def test_empate_de_creado_en_se_ordena_por_documento_id(engine: Engine) -> None:
    mio = uuid.uuid4()
    primero = uuid.UUID("00000000-0000-4000-8000-000000000001")
    segundo = uuid.UUID("00000000-0000-4000-8000-000000000002")
    with engine.begin() as connection:
        documento(
            connection,
            mio,
            documento_id=segundo,
            nombre="B",
            texto="Texto B.",
        )
        documento(
            connection,
            mio,
            documento_id=primero,
            nombre="A",
            texto="Texto A.",
        )

    response = listar(mio)

    assert [fila["documento_id"] for fila in response.json()["documentos"]] == [
        str(primero),
        str(segundo),
    ]


def test_sin_token_responde_401(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-08 y §8.2: sin token, 401 como el resto de `documents`."""
    monkeypatch.setenv(ISSUER_ENV, "http://localhost:8080/realms/acompas")
    monkeypatch.setenv(
        JWKS_URL_ENV,
        "http://keycloak:8080/realms/acompas/protocol/openid-connect/certs",
    )
    app.dependency_overrides[get_jwks_client] = lambda: None
    try:
        response = TestClient(app).get(URL)
        assert response.status_code == 401
        assert response.json() == {"detail": "unauthorized"}
    finally:
        app.dependency_overrides.pop(get_jwks_client, None)
