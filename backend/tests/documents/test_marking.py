"""Nivel 3: lectura, marca, traslado, hash, estados y privacidad (ACO-036).

Datos sintéticos, sin red ni modelos: el extractor y el servicio de
anonimización se sustituyen por dobles (ficha §9; ADR-008).
"""

from __future__ import annotations

import logging
import uuid

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine

from app.api.auth import get_current_user, get_jwks_client
from app.main import app
from app.services.auth.config import ISSUER_ENV, JWKS_URL_ENV
from app.services.extraction import ExtractionResult

from .helpers import (
    DNI,
    NAME,
    PDF_BYTES,
    FakeExtractor,
    auth_as,
    install,
    service_with,
    sha256_text,
)

URL = "/api/documents"
MARCA = "[MARCA_USUARIO]"
TEL = "600111222"
TEXTO = (
    "Paciente: Rosario Albendea Quintanar. Teléfono: 600111222. "
    "DNI: 12345678Z."
)
CANONICO = "Paciente: [PACIENTE]. Teléfono: 600111222. DNI: [DNI]."
DETECCIONES = [
    ("PACIENTE", TEXTO, NAME),
    ("ES_DNI", TEXTO, DNI),
]
CONTRACT_FIELDS = {"documento_id", "estado_anon", "posiciones_validas", "texto", "etiquetas"}
LABEL_FIELDS = {
    "numero",
    "etiqueta",
    "tipo_entidad",
    "fuente",
    "confirmada",
    "posicion_inicio",
    "posicion_fin",
}

client = TestClient(app)


def crear_documento(paciente: uuid.UUID, texto: str = TEXTO) -> uuid.UUID:
    """Sube un documento sintético por el alta de ACO-043."""
    service, _ = service_with(texto, DETECCIONES)
    install(FakeExtractor(ExtractionResult(text=texto)), service)
    auth_as(paciente)
    response = client.post(
        URL,
        files={"file": ("sintetico.pdf", PDF_BYTES, "application/pdf")},
    )
    assert response.status_code == 201
    return uuid.UUID(response.json()["documento_id"])


def filas_etiqueta(connection, documento_id: uuid.UUID) -> list[dict]:
    filas = connection.execute(
        sa.text(
            "SELECT e.numero, e.tipo_entidad, e.fuente, e.confirmada, "
            "e.posicion_inicio, e.posicion_fin, e.tipo_etiqueta_id, "
            "t.etiqueta AS catalogo "
            "FROM etiqueta_anonimizacion e "
            "JOIN tipo_etiqueta t "
            "ON t.tipo_etiqueta_id = e.tipo_etiqueta_id "
            "WHERE e.documento_id = :id "
            "ORDER BY e.posicion_inicio, e.numero"
        ),
        {"id": documento_id},
    ).mappings().all()
    return [dict(fila) for fila in filas]


def documento_fila(connection, documento_id: uuid.UUID) -> dict:
    return dict(
        connection.execute(
            sa.text("SELECT * FROM documento WHERE documento_id = :id"),
            {"id": documento_id},
        ).mappings().one()
    )


def contar(connection, tabla: str) -> int:
    return connection.execute(
        sa.text(f"SELECT count(*) FROM {tabla}")
    ).scalar_one()


def tramo(texto: str, fragmento: str) -> tuple[int, int]:
    inicio = texto.index(fragmento)
    return inicio, inicio + len(fragmento)


def test_get_contrato_y_marca_sustituye_texto_etiqueta_y_hash(
    migrated: str, engine: Engine
) -> None:
    """AC-01, AC-02, AC-03, AC-05 y contrato de §8.1."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)

    lectura = client.get(f"{URL}/{documento_id}")
    assert lectura.status_code == 200
    inicial = lectura.json()
    assert set(inicial) == CONTRACT_FIELDS
    assert inicial["documento_id"] == str(documento_id)
    assert inicial["estado_anon"] == "pendiente"
    assert inicial["posiciones_validas"] is True
    assert inicial["texto"] == CANONICO
    assert [e["etiqueta"] for e in inicial["etiquetas"]] == [
        "[PACIENTE]",
        "[DNI]",
    ]
    for etiqueta in inicial["etiquetas"]:
        assert set(etiqueta) == LABEL_FIELDS
        assert inicial["texto"][
            etiqueta["posicion_inicio"] : etiqueta["posicion_fin"]
        ] == etiqueta["etiqueta"]

    inicio, fin = tramo(CANONICO, TEL)
    expected = CANONICO[:inicio] + MARCA + CANONICO[fin:]
    response = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == CONTRACT_FIELDS
    assert body["documento_id"] == str(documento_id)
    assert body["estado_anon"] == "pendiente"
    assert body["posiciones_validas"] is True
    assert body["texto"] == expected
    assert TEL not in body["texto"]
    assert MARCA in body["texto"]
    assert len(body["etiquetas"]) == 3

    nueva = next(
        e for e in body["etiquetas"] if e["fuente"] == "paciente"
    )
    assert nueva == {
        "numero": 1,
        "etiqueta": MARCA,
        "tipo_entidad": "MARCA_USUARIO",
        "fuente": "paciente",
        "confirmada": False,
        "posicion_inicio": inicio,
        "posicion_fin": inicio + len(MARCA),
    }
    for etiqueta in body["etiquetas"]:
        assert body["texto"][
            etiqueta["posicion_inicio"] : etiqueta["posicion_fin"]
        ] == etiqueta["etiqueta"]

    with engine.connect() as connection:
        documento = documento_fila(connection, documento_id)
        assert documento["texto_anonimizado"] == expected
        assert TEL not in documento["texto_anonimizado"]
        assert documento["hash_texto_anonimizado"] == sha256_text(expected)
        assert documento["estado_anon"] == "pendiente"
        assert documento["validado_en"] is None
        assert documento["posiciones_validas"] is True
        assert contar(connection, "auditoria") == 1

        filas = filas_etiqueta(connection, documento_id)
        assert len(filas) == 3
        marca = next(f for f in filas if f["fuente"] == "paciente")
        assert marca["catalogo"] == MARCA
        assert marca["tipo_entidad"] == "MARCA_USUARIO"
        assert marca["confirmada"] is False
        assert marca["numero"] == 1
        assert marca["posicion_inicio"] == inicio
        assert marca["posicion_fin"] == inicio + len(MARCA)
        for fila in filas:
            assert expected[
                fila["posicion_inicio"] : fila["posicion_fin"]
            ] == fila["catalogo"]

    # La lectura devuelve el texto guardado, sin regenerarlo ni volver a marcar.
    segunda = client.get(f"{URL}/{documento_id}")
    assert segunda.status_code == 200
    assert segunda.json() == body


def test_traslado_de_etiquetas_anteriores_y_posteriores_y_numeracion(
    migrated: str, engine: Engine
) -> None:
    """AC-03, AC-04 y §8.2: anteriores quietas, posteriores desplazadas."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio, fin = tramo(CANONICO, TEL)
    delta = len(MARCA) - len(TEL)

    before = client.get(f"{URL}/{documento_id}").json()["etiquetas"]
    paciente_antes = next(e for e in before if e["etiqueta"] == "[PACIENTE]")
    dni_antes = next(e for e in before if e["etiqueta"] == "[DNI]")

    primera = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    ).json()
    tras_primera = primera["etiquetas"]
    paciente_despues = next(
        e for e in tras_primera if e["etiqueta"] == "[PACIENTE]"
    )
    dni_despues = next(e for e in tras_primera if e["etiqueta"] == "[DNI]")
    assert paciente_despues["posicion_inicio"] == paciente_antes["posicion_inicio"]
    assert paciente_despues["posicion_fin"] == paciente_antes["posicion_fin"]
    assert paciente_despues["numero"] == paciente_antes["numero"]
    assert dni_despues["posicion_inicio"] == dni_antes["posicion_inicio"] + delta
    assert dni_despues["posicion_fin"] == dni_antes["posicion_fin"] + delta
    assert dni_despues["numero"] == dni_antes["numero"]

    # Segunda marca antes de todas las etiquetas: todas se desplazan y el
    # número de la marca es el siguiente de su tipo en el documento.
    texto_1 = primera["texto"]
    etiquetas_1 = tras_primera
    inicio_2, fin_2 = tramo(texto_1, "Paciente")
    delta_2 = len(MARCA) - (fin_2 - inicio_2)
    segunda = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio_2, "fin": fin_2}
    )
    assert segunda.status_code == 200
    body = segunda.json()
    assert body["texto"] == MARCA + texto_1[fin_2:]
    assert body["texto"].count(MARCA) == 2

    marcas = [e for e in body["etiquetas"] if e["fuente"] == "paciente"]
    assert sorted(m["numero"] for m in marcas) == [1, 2]
    assert [m["etiqueta"] for m in marcas] == [MARCA, MARCA]
    for m in marcas:
        assert body["texto"][m["posicion_inicio"] : m["posicion_fin"]] == MARCA
    segunda_marca = next(
        m for m in marcas if m["posicion_inicio"] == inicio_2
    )
    assert segunda_marca["numero"] == 2
    assert segunda_marca["posicion_fin"] == inicio_2 + len(MARCA)

    for antes in etiquetas_1:
        despues = next(
            e
            for e in body["etiquetas"]
            if e["fuente"] == antes["fuente"]
            and e["posicion_inicio"] == antes["posicion_inicio"] + delta_2
        )
        assert despues["numero"] == antes["numero"]
        assert despues["posicion_fin"] == antes["posicion_fin"] + delta_2
        assert despues["tipo_entidad"] == antes["tipo_entidad"]

    with engine.connect() as connection:
        documento = documento_fila(connection, documento_id)
        assert documento["texto_anonimizado"] == body["texto"]
        assert documento["hash_texto_anonimizado"] == sha256_text(body["texto"])
        assert contar(connection, "etiqueta_anonimizacion") == 4


def test_tramo_invalido_responde_422_sin_modificar_nada(
    migrated: str, engine: Engine
) -> None:
    """AC-11: vacío, fuera del texto o solapado con etiqueta."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio_paciente, fin_paciente = tramo(CANONICO, "[PACIENTE]")
    inicio_dni, fin_dni = tramo(CANONICO, "[DNI]")
    casos = [
        {"inicio": 5, "fin": 5},
        {"inicio": 6, "fin": 5},
        {"inicio": -1, "fin": 2},
        {"inicio": 0, "fin": len(CANONICO) + 1},
        {"inicio": inicio_paciente + 1, "fin": inicio_paciente + 3},
        {"inicio": inicio_paciente, "fin": fin_paciente},
        {"inicio": inicio_dni - 1, "fin": fin_dni + 1},
        {"inicio": 0, "fin": len(CANONICO)},
    ]
    with engine.connect() as connection:
        antes_documento = documento_fila(connection, documento_id)
        antes_etiquetas = filas_etiqueta(connection, documento_id)
        antes_auditoria = contar(connection, "auditoria")

    for payload in casos:
        response = client.post(
            f"{URL}/{documento_id}/marks", json=payload
        )
        assert response.status_code == 422, payload
        assert response.json() == {"detail": "invalid_range"}

    with engine.connect() as connection:
        assert documento_fila(connection, documento_id) == antes_documento
        assert filas_etiqueta(connection, documento_id) == antes_etiquetas
        assert contar(connection, "auditoria") == antes_auditoria

    # Un tramo adyacente a una etiqueta no la solapa: [inicio, fin) es semiabierto.
    inicio_adyacente, fin_adyacente = inicio_paciente, inicio_paciente
    texto = CANONICO
    # El texto entre el final de "Paciente" y "[PACIENTE]" es ": " (2 puntos).
    assert texto[8:inicio_paciente] == ": "
    response = client.post(
        f"{URL}/{documento_id}/marks",
        json={"inicio": 8, "fin": inicio_paciente},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["texto"][inicio_paciente + (len(MARCA) - 2) :] == texto[
        inicio_paciente:
    ]
    assert body["texto"].count(MARCA) == 1


def test_validar_pasa_a_validado_y_bloquea_marcas_posteriores(
    migrated: str, engine: Engine
) -> None:
    """AC-06: puerta de estados, `validado_en` y 409 tras confirmar."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)

    response = client.post(f"{URL}/{documento_id}/validate")

    assert response.status_code == 200
    body = response.json()
    assert body["estado_anon"] == "validado"
    assert body["posiciones_validas"] is True
    with engine.connect() as connection:
        documento = documento_fila(connection, documento_id)
        assert documento["estado_anon"] == "validado"
        assert documento["validado_en"] is not None
        assert documento["texto_anonimizado"] == CANONICO
        assert documento["hash_texto_anonimizado"] == sha256_text(CANONICO)
        estados = {
            fila[0]
            for fila in connection.execute(
                sa.text("SELECT DISTINCT estado_anon FROM documento")
            ).all()
        }
        assert estados <= {"pendiente", "validado"}
        auditoria_antes = contar(connection, "auditoria")

    inicio, fin = tramo(CANONICO, TEL)
    marca = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    )
    assert marca.status_code == 409
    assert marca.json() == {"detail": "document_not_pending"}

    segunda = client.post(f"{URL}/{documento_id}/validate")
    assert segunda.status_code == 409
    assert segunda.json() == {"detail": "document_not_pending"}

    with engine.connect() as connection:
        assert documento_fila(connection, documento_id)["texto_anonimizado"] == CANONICO
        assert filas_etiqueta(connection, documento_id) == filas_etiqueta(
            connection, documento_id
        )
        assert all(
            f["fuente"] != "paciente"
            for f in filas_etiqueta(connection, documento_id)
        )
        assert contar(connection, "auditoria") == auditoria_antes


def test_hash_no_coincide_en_lectura_invalida_y_borra_marcas(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-07 y §8.5: invalidez, borrado de marcas, log sin contenido y 409."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio, fin = tramo(CANONICO, TEL)
    assert client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    ).status_code == 200
    manipulado = "Texto alterado sin relación con el original."
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "UPDATE documento SET texto_anonimizado = :texto "
                "WHERE documento_id = :id"
            ),
            {"texto": manipulado, "id": documento_id},
        )
        assert contar(connection, "auditoria") == 1
    caplog.clear()
    caplog.set_level(logging.INFO)

    lectura = client.get(f"{URL}/{documento_id}")

    assert lectura.status_code == 200
    body = lectura.json()
    assert body["posiciones_validas"] is False
    assert body["estado_anon"] == "pendiente"
    assert body["texto"] == manipulado
    assert all(e["fuente"] != "paciente" for e in body["etiquetas"])
    assert [e["etiqueta"] for e in body["etiquetas"]] == [
        "[PACIENTE]",
        "[DNI]",
    ]
    with engine.connect() as connection:
        documento = documento_fila(connection, documento_id)
        assert documento["posiciones_validas"] is False
        assert documento["estado_anon"] == "pendiente"
        assert documento["texto_anonimizado"] == manipulado
        assert contar(connection, "etiqueta_anonimizacion") == 2
        assert all(
            f["fuente"] == "presidio"
            for f in filas_etiqueta(connection, documento_id)
        )
        assert contar(connection, "auditoria") == 1
    for prohibido in (TEXTO, CANONICO, TEL, NAME, DNI, manipulado):
        assert prohibido not in caplog.text
    assert str(documento_id) in caplog.text

    marca = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": 0, "fin": 4}
    )
    assert marca.status_code == 409
    assert marca.json() == {"detail": "document_invalid"}
    confirmacion = client.post(f"{URL}/{documento_id}/validate")
    assert confirmacion.status_code == 409
    assert confirmacion.json() == {"detail": "document_invalid"}


@pytest.mark.parametrize("accion", ["marks", "validate"])
def test_marca_y_confirmacion_invalidan_si_el_hash_no_coincide(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
    accion: str,
) -> None:
    """AC-07: la operación que detecta el hash roto lo invalida."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio, fin = tramo(CANONICO, TEL)
    assert client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    ).status_code == 200
    manipulado = "Contenido manipulado de prueba."
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "UPDATE documento SET texto_anonimizado = :texto "
                "WHERE documento_id = :id"
            ),
            {"texto": manipulado, "id": documento_id},
        )
    caplog.clear()
    caplog.set_level(logging.INFO)

    if accion == "marks":
        response = client.post(
            f"{URL}/{documento_id}/marks", json={"inicio": 0, "fin": 4}
        )
    else:
        response = client.post(f"{URL}/{documento_id}/validate")

    assert response.status_code == 409
    assert response.json() == {"detail": "document_invalid"}
    with engine.connect() as connection:
        documento = documento_fila(connection, documento_id)
        assert documento["posiciones_validas"] is False
        assert documento["estado_anon"] == "pendiente"
        assert documento["texto_anonimizado"] == manipulado
        filas = filas_etiqueta(connection, documento_id)
        assert all(f["fuente"] != "paciente" for f in filas)
        assert contar(connection, "auditoria") == 1
    for prohibido in (TEXTO, CANONICO, TEL, NAME, DNI, manipulado, MARCA):
        assert prohibido not in caplog.text


def test_privacidad_de_la_marca_sin_rastro_en_fila_logs_ni_auditoria(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-08: el tramo no queda en la fila, el log ni la auditoría."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio, fin = tramo(CANONICO, TEL)
    caplog.clear()
    caplog.set_level(logging.INFO)

    response = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    )
    assert response.status_code == 200
    assert TEL not in response.text
    for prohibido in (TEL, NAME, DNI, TEXTO):
        assert prohibido not in caplog.text

    with engine.connect() as connection:
        for fila in connection.execute(
            sa.text("SELECT * FROM etiqueta_anonimizacion")
        ).mappings().all():
            assert TEL not in str(dict(fila))
            assert NAME not in str(dict(fila))
        for fila in connection.execute(
            sa.text("SELECT * FROM auditoria")
        ).mappings().all():
            texto = str(dict(fila))
            for prohibido in (TEL, NAME, DNI, TEXTO, CANONICO):
                assert prohibido not in texto
        assert contar(connection, "auditoria") == 1
        acciones = {
            fila[0]
            for fila in connection.execute(
                sa.text("SELECT accion FROM auditoria")
            ).all()
        }
        assert acciones == {"documento_cargado"}

    confirmacion = client.post(f"{URL}/{documento_id}/validate")
    assert confirmacion.status_code == 200
    with engine.connect() as connection:
        assert contar(connection, "auditoria") == 1


def test_acceso_ajeno_inexistente_y_sin_token(
    migrated: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-09: otro paciente recibe 404; sin token, 401."""
    dueno = uuid.uuid4()
    documento_id = crear_documento(dueno)
    inicio, fin = tramo(CANONICO, TEL)
    ajeno = uuid.uuid4()
    auth_as(ajeno)

    lectura = client.get(f"{URL}/{documento_id}")
    assert lectura.status_code == 404
    assert lectura.json() == {"detail": "document_not_found"}

    marca = client.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    )
    assert marca.status_code == 404
    assert marca.json() == {"detail": "document_not_found"}

    confirmacion = client.post(f"{URL}/{documento_id}/validate")
    assert confirmacion.status_code == 404
    assert confirmacion.json() == {"detail": "document_not_found"}

    inexistente = uuid.uuid4()
    for response in (
        client.get(f"{URL}/{inexistente}"),
        client.post(
            f"{URL}/{inexistente}/marks", json={"inicio": 0, "fin": 1}
        ),
        client.post(f"{URL}/{inexistente}/validate"),
    ):
        assert response.status_code == 404
        assert response.json() == {"detail": "document_not_found"}

    app.dependency_overrides.pop(get_current_user, None)
    monkeypatch.setenv(ISSUER_ENV, "http://localhost:8080/realms/acompas")
    monkeypatch.setenv(
        JWKS_URL_ENV,
        "http://keycloak:8080/realms/acompas/protocol/openid-connect/certs",
    )
    app.dependency_overrides[get_jwks_client] = lambda: None
    try:
        for response in (
            client.get(f"{URL}/{documento_id}"),
            client.post(
                f"{URL}/{documento_id}/marks", json={"inicio": 0, "fin": 1}
            ),
            client.post(f"{URL}/{documento_id}/validate"),
        ):
            assert response.status_code == 401
            assert response.json() == {"detail": "unauthorized"}
    finally:
        app.dependency_overrides.pop(get_jwks_client, None)


def test_validacion_de_las_rutas_nuevas_se_sanea_sin_eco(
    migrated: str, engine: Engine
) -> None:
    """§8.6: cuerpo o UUID inválido no repiten el valor recibido."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    secreto = "SECRETO_SINTETICO_NO_ECO"

    mal_json = client.post(
        f"{URL}/{documento_id}/marks",
        content=f'{{"inicio": "{secreto}", "fin": 1}}',
        headers={"Content-Type": "application/json"},
    )
    assert mal_json.status_code == 422
    assert mal_json.json() == {"detail": "invalid_request"}
    assert secreto not in mal_json.text

    uuid_invalido = client.get(f"{URL}/{secreto}")
    assert uuid_invalido.status_code == 422
    assert uuid_invalido.json() == {"detail": "invalid_request"}
    assert secreto not in uuid_invalido.text

    for path in (f"{URL}/{secreto}/marks", f"{URL}/{secreto}/validate"):
        if path.endswith("marks"):
            response = client.post(path, json={"inicio": 0, "fin": 1})
        else:
            response = client.post(path)
        assert response.status_code == 422
        assert response.json() == {"detail": "invalid_request"}
        assert secreto not in response.text


def test_error_inesperado_de_la_marca_se_sanea(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """§8.6: un fallo inesperado no filtra texto ni el tramo."""
    paciente = uuid.uuid4()
    documento_id = crear_documento(paciente)
    inicio, fin = tramo(CANONICO, TEL)

    def boom(*args, **kwargs):
        raise RuntimeError(TEXTO)

    import app.api.documents as documents_api

    monkeypatch.setattr(documents_api, "marcar_documento", boom)
    caplog.clear()
    caplog.set_level(logging.INFO)
    failing = TestClient(app, raise_server_exceptions=False)

    response = failing.post(
        f"{URL}/{documento_id}/marks", json={"inicio": inicio, "fin": fin}
    )

    assert response.status_code == 500
    for prohibido in (TEXTO, TEL, NAME, DNI, CANONICO):
        assert prohibido not in response.text
        assert prohibido not in caplog.text
    with engine.connect() as connection:
        assert documento_fila(connection, documento_id)["texto_anonimizado"] == CANONICO
        assert contar(connection, "auditoria") == 1
