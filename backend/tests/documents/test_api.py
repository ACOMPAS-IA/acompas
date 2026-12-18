"""Alta, etiquetas, límite, lectura, auditoría y privacidad (ACO-043).

Datos sintéticos, sin red ni modelos: el extractor y el servicio de
anonimización se sustituyen por dobles (ficha §9; ADR-008).
"""

from __future__ import annotations

import logging
import tempfile
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.api.auth import get_jwks_client
from app.db.session import get_engine
from app.main import app
from app.services.anonymization.config import (
    AnonymizationConfigurationError,
)
from app.services.anonymization.models import (
    REASON_LOW_OCR_CONFIDENCE,
)
from app.services.extraction import (
    ExtractionConfigurationError,
    ExtractionResult,
    FileTooLargeError,
    TextTooLongError,
    UnsupportedFormatError,
)
from app.services.documents import nombre_generico
from app.services.documents import service as documents_service
from app.services.auth.config import ISSUER_ENV, JWKS_URL_ENV

from .helpers import (
    DNI,
    NAME,
    PDF_BYTES,
    TEXT,
    FakeExtractor,
    auth_as,
    install,
    service_with,
    sha256,
    sha256_text,
    standard_service,
)

URL = "/api/documents"
CONTRACT_FIELDS = {
    "status",
    "confidence",
    "anonymized_text",
    "entities_count",
    "reason",
}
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


def post_bytes(
    data: bytes = PDF_BYTES,
    filename: str = "informe_sintetico.pdf",
    content_type: str = "application/pdf",
    target=None,
    headers=None,
):
    return (target or client).post(
        URL,
        files={"file": (filename, data, content_type)},
        headers=headers,
    )


def count(connection, table: str, paciente_id: uuid.UUID | None = None) -> int:
    if paciente_id is None:
        return connection.execute(
            sa.text(f"SELECT count(*) FROM {table}")
        ).scalar_one()
    return connection.execute(
        sa.text(f"SELECT count(*) FROM {table} WHERE paciente_id = :id"),
        {"id": paciente_id},
    ).scalar_one()


def etiquetas_de(connection, documento_id: uuid.UUID) -> list[dict]:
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


def documento_de(connection, documento_id: uuid.UUID) -> dict:
    return dict(
        connection.execute(
            sa.text("SELECT * FROM documento WHERE documento_id = :id"),
            {"id": documento_id},
        ).mappings().one()
    )


def test_alta_valida_guarda_documento_etiquetas_y_auditoria(
    migrated: str, engine: Engine
) -> None:
    """AC-04, AC-05, AC-12."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    extractor = FakeExtractor()
    service, analyzer = standard_service()
    install(extractor, service)

    antes = datetime.now(UTC).replace(tzinfo=None)
    response = post_bytes()
    despues = datetime.now(UTC).replace(tzinfo=None)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"documento_id"}
    documento_id = uuid.UUID(body["documento_id"])
    assert extractor.calls == 1
    assert analyzer.calls == 1
    assert NAME not in response.text and DNI not in response.text

    canonical = "Paciente: [PACIENTE]. DNI: [DNI]."
    with engine.connect() as connection:
        documento = documento_de(connection, documento_id)
        assert documento["paciente_id"] == paciente
        assert documento["tipo_doc_id"] is None
        assert documento["texto_anonimizado"] == canonical
        assert documento["hash_texto_anonimizado"] == sha256_text(canonical)
        assert documento["hash_fichero"] == sha256(PDF_BYTES)
        assert documento["estado_anon"] == "pendiente"
        assert documento["validado_en"] is None
        assert documento["posiciones_validas"] is True
        assert Decimal(documento["confianza_automatica"]) == Decimal("1")
        # ACO-044 P3: formato legible con la fecha de Madrid.
        assert documento["nombre"] == nombre_generico(None, documento["creado_en"])
        assert documento["nombre"].startswith("Documento · ")
        assert antes <= documento["creado_en"] <= despues

        paciente_fila = connection.execute(
            sa.text(
                "SELECT activo, creado_en FROM paciente "
                "WHERE paciente_id = :id"
            ),
            {"id": paciente},
        ).mappings().one()
        assert paciente_fila["activo"] is True
        assert antes <= paciente_fila["creado_en"] <= despues

        etiquetas = etiquetas_de(connection, documento_id)
        assert len(etiquetas) == 2
        for fila in etiquetas:
            assert fila["fuente"] == "presidio"
            assert fila["confirmada"] is True
            inicio, fin = fila["posicion_inicio"], fila["posicion_fin"]
            assert canonical[inicio:fin] == fila["catalogo"]
        assert [
            (fila["numero"], fila["tipo_entidad"], fila["catalogo"])
            for fila in etiquetas
        ] == [
            (1, "PACIENTE", "[PACIENTE]"),
            (0, "ES_DNI", "[DNI]"),
        ]

        auditoria = connection.execute(
            sa.text(
                "SELECT accion, actor_tipo, actor_id, paciente_id, "
                "entidad_afectada, entidad_id, ip_origen, resultado "
                "FROM auditoria"
            )
        ).mappings().one()
        assert auditoria["accion"] == "documento_cargado"
        assert auditoria["actor_tipo"] == "paciente"
        assert auditoria["actor_id"] == paciente
        assert auditoria["paciente_id"] == paciente
        assert auditoria["entidad_afectada"] == "documento"
        assert auditoria["entidad_id"] == documento_id
        assert auditoria["ip_origen"] is None
        assert auditoria["resultado"] == "exito"


def test_menciones_repetidas_comparten_numero_y_etiquetas_coexisten(
    migrated: str, engine: Engine
) -> None:
    """AC-05: una fila por mención, numeración por tipo y sin numeral."""
    texto = (
        "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z. "
        "Dra. Ana. Familiar: Luis. Paciente: Rosario Albendea Quintanar."
    )
    segundo = texto.rindex(NAME)
    service, _ = service_with(
        texto,
        [
            ("PACIENTE", texto, NAME),
            ("ES_DNI", texto, DNI),
            ("PERSONAL_SANITARIO", texto, "Ana"),
            ("FAMILIAR", texto, "Luis"),
            ("PACIENTE", texto, NAME, 1.0, segundo),
        ],
    )
    paciente = uuid.uuid4()
    auth_as(paciente)
    install(FakeExtractor(ExtractionResult(text=texto)), service)

    response = post_bytes()
    assert response.status_code == 201
    documento_id = uuid.UUID(response.json()["documento_id"])

    canonical = (
        "Paciente: [PACIENTE]. DNI: [DNI]. Dra. [SANITARIO_1]. "
        "Familiar: [FAMILIAR_1]. Paciente: [PACIENTE]."
    )
    with engine.connect() as connection:
        documento = documento_de(connection, documento_id)
        assert documento["texto_anonimizado"] == canonical
        etiquetas = etiquetas_de(connection, documento_id)

    assert len(etiquetas) == 5
    esperadas = [
        (1, "PACIENTE", "[PACIENTE]"),
        (0, "ES_DNI", "[DNI]"),
        (1, "PERSONAL_SANITARIO", "[SANITARIO]"),
        (1, "FAMILIAR", "[FAMILIAR]"),
        (1, "PACIENTE", "[PACIENTE]"),
    ]
    assert [
        (fila["numero"], fila["tipo_entidad"], fila["catalogo"])
        for fila in etiquetas
    ] == esperadas
    visibles = [
        "[PACIENTE]",
        "[DNI]",
        "[SANITARIO_1]",
        "[FAMILIAR_1]",
        "[PACIENTE]",
    ]
    for fila, visible in zip(etiquetas, visibles):
        inicio, fin = fila["posicion_inicio"], fila["posicion_fin"]
        assert canonical[inicio:fin] == visible

    pacientes = [fila for fila in etiquetas if fila["tipo_entidad"] == "PACIENTE"]
    assert len({fila["numero"] for fila in pacientes}) == 1
    assert pacientes[0]["tipo_etiqueta_id"] == pacientes[1]["tipo_etiqueta_id"]
    assert pacientes[0]["posicion_inicio"] != pacientes[1]["posicion_inicio"]
    for fila in etiquetas:
        assert fila["fuente"] == "presidio"
        assert fila["confirmada"] is True


def test_grupo_mixto_guarda_tipo_person_y_catalogo_persona(
    migrated: str, engine: Engine
) -> None:
    """AC-05: un grupo mixto se etiqueta como `[PERSONA_n]`."""
    texto = "Paciente: Rosario. Familiar: Rosario."
    segundo = texto.rindex("Rosario")
    service, _ = service_with(
        texto,
        [
            ("PACIENTE", texto, "Rosario"),
            ("FAMILIAR", texto, "Rosario", 1.0, segundo),
        ],
    )
    auth_as(uuid.uuid4())
    install(FakeExtractor(ExtractionResult(text=texto)), service)

    response = post_bytes()
    assert response.status_code == 201
    documento_id = uuid.UUID(response.json()["documento_id"])

    canonical = "Paciente: [PERSONA_1]. Familiar: [PERSONA_1]."
    with engine.connect() as connection:
        documento = documento_de(connection, documento_id)
        assert documento["texto_anonimizado"] == canonical
        etiquetas = etiquetas_de(connection, documento_id)

    assert len(etiquetas) == 2
    for fila in etiquetas:
        assert fila["tipo_entidad"] == "PERSON"
        assert fila["catalogo"] == "[PERSONA]"
        assert fila["numero"] == 1
        inicio, fin = fila["posicion_inicio"], fila["posicion_fin"]
        assert canonical[inicio:fin] == "[PERSONA_1]"


def test_retenido_responde_el_contrato_y_no_guarda_nada(
    migrated: str, engine: Engine
) -> None:
    """AC-06: retenido no deja fila, etiqueta, evento ni paciente nuevo."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, analyzer = service_with(TEXT, [("ES_DNI", TEXT, DNI, 0.5)])
    extractor = FakeExtractor()
    install(extractor, service)

    response = post_bytes()

    assert response.status_code == 200
    body = response.json()
    assert set(body) == CONTRACT_FIELDS
    assert body["status"] == "retenido"
    assert body["reason"] == "baja_confianza"
    assert body["anonymized_text"] is None
    assert extractor.calls == 1
    assert analyzer.calls == 1
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0


def test_ilegible_de_extraccion_no_guarda_ni_anonimiza(
    migrated: str, engine: Engine
) -> None:
    """AC-06: ilegible de extracción no llega al anonimizador."""
    auth_as(uuid.uuid4())
    extractor = FakeExtractor(
        ExtractionResult(text="", reason=REASON_LOW_OCR_CONFIDENCE)
    )
    service, analyzer = standard_service()
    install(extractor, service)

    response = post_bytes()

    assert response.status_code == 200
    body = response.json()
    assert set(body) == CONTRACT_FIELDS
    assert body["status"] == "ilegible"
    assert body["reason"] == REASON_LOW_OCR_CONFIDENCE
    assert extractor.calls == 1
    assert analyzer.calls == 0
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0


def test_ilegible_de_anonimizacion_no_guarda_nada(
    migrated: str, engine: Engine
) -> None:
    """AC-06: texto vacío tras extraer se devuelve como ilegible."""
    auth_as(uuid.uuid4())
    extractor = FakeExtractor(ExtractionResult(text="   "))
    service, analyzer = standard_service()
    install(extractor, service)

    response = post_bytes()

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ilegible"
    assert body["reason"] == "texto_vacio"
    assert body["anonymized_text"] is None
    assert analyzer.calls == 0
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0


def test_paciente_inactivo_responde_403_sin_reactivar(
    migrated: str, engine: Engine
) -> None:
    """AC-07: `activo=false` no se reactiva ni deja restos."""
    paciente = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO paciente (paciente_id, creado_en, activo) "
                "VALUES (:id, :creado, false)"
            ),
            {"id": paciente, "creado": datetime(2026, 1, 1, 12, 0, 0)},
        )
    auth_as(paciente)
    extractor = FakeExtractor()
    service, _ = standard_service()
    install(extractor, service)

    response = post_bytes()

    assert response.status_code == 403
    assert response.json() == {"detail": "forbidden"}
    assert extractor.calls == 0
    with engine.connect() as connection:
        fila = connection.execute(
            sa.text(
                "SELECT activo FROM paciente WHERE paciente_id = :id"
            ),
            {"id": paciente},
        ).mappings().one()
        assert fila["activo"] is False
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0


def test_errores_de_proceso_no_dejan_restos(
    migrated: str, engine: Engine
) -> None:
    """§8.5: errores de extracción y configuración, sin fila ni paciente."""
    casos = [
        (FileTooLargeError("x"), 413, "file_too_large"),
        (UnsupportedFormatError("x"), 415, "unsupported_format"),
        (TextTooLongError("x"), 422, "text_too_long"),
        (
            ExtractionConfigurationError("x"),
            503,
            "extraction_not_configured",
        ),
    ]
    for error, status, detail in casos:
        paciente = uuid.uuid4()
        auth_as(paciente)
        install(FakeExtractor(error=error), standard_service()[0])

        response = post_bytes()

        assert response.status_code == status
        assert response.json() == {"detail": detail}
        with engine.connect() as connection:
            assert count(connection, "documento", paciente) == 0
            assert count(connection, "auditoria", paciente) == 0
            assert (
                connection.execute(
                    sa.text(
                        "SELECT count(*) FROM paciente "
                        "WHERE paciente_id = :id"
                    ),
                    {"id": paciente},
                ).scalar_one()
                == 0
            )

    paciente = uuid.uuid4()
    auth_as(paciente)

    def boom():
        raise AnonymizationConfigurationError("configuración")

    service, _ = service_with(TEXT, [("PACIENTE", TEXT, NAME)], boom)
    install(FakeExtractor(), service)

    response = post_bytes()

    assert response.status_code == 503
    assert response.json() == {"detail": "anonymization_not_configured"}
    with engine.connect() as connection:
        assert count(connection, "documento", paciente) == 0
        assert count(connection, "auditoria", paciente) == 0
        assert (
            connection.execute(
                sa.text(
                    "SELECT count(*) FROM paciente WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).scalar_one()
            == 0
        )


def test_limite_de_tres_y_duplicado_preceden_sin_reprocesar(
    migrated: str, engine: Engine
) -> None:
    """AC-08 y AC-10: límite de tres, duplicado prevalece y no se reprocesa."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    extractor = FakeExtractor()
    service, analyzer = standard_service()
    install(extractor, service)

    ficheros = [b"%PDF-1.7\n" + bytes([i]) * 512 for i in range(1, 5)]
    ids = []
    for data in ficheros[:3]:
        response = post_bytes(data)
        assert response.status_code == 201
        ids.append(response.json()["documento_id"])

    assert extractor.calls == 3
    assert analyzer.calls == 3

    # El duplicado de un documento ya subido precede al límite.
    cuarto = post_bytes(ficheros[0])
    assert cuarto.status_code == 409
    assert cuarto.json() == {"detail": "duplicate_document"}
    assert extractor.calls == 3

    nuevo = post_bytes(ficheros[3])
    assert nuevo.status_code == 409
    assert nuevo.json() == {"detail": "limit_exceeded"}
    assert extractor.calls == 3
    assert analyzer.calls == 3

    with engine.connect() as connection:
        assert count(connection, "documento", paciente) == 3
        assert count(connection, "auditoria", paciente) == 3
        hashes = {
            fila[0]
            for fila in connection.execute(
                sa.text(
                    "SELECT hash_fichero FROM documento "
                    "WHERE paciente_id = :id"
                ),
                {"id": paciente},
            ).all()
        }
        assert hashes == {sha256(data) for data in ficheros[:3]}

    # El tres es constante y no hay caducidad en el esquema.
    assert documents_service.MAX_DOCUMENTOS == 3
    import inspect

    fuente = inspect.getsource(documents_service)
    assert "environ" not in fuente
    columnas = {
        columna["name"]
        for columna in sa.inspect(engine).get_columns("documento")
    }
    assert not any(
        palabra in columna.casefold()
        for columna in columnas
        for palabra in ("venc", "caduc", "expir", "ttl")
    )


def test_duplicado_y_otro_paciente_puede_subir_el_mismo_fichero(
    migrated: str, engine: Engine
) -> None:
    """AC-10: duplicado sin reprocesar y aislamiento por paciente."""
    primero = uuid.uuid4()
    segundo = uuid.uuid4()
    auth_as(primero)
    extractor = FakeExtractor()
    service, analyzer = standard_service()
    install(extractor, service)

    inicial = post_bytes()
    assert inicial.status_code == 201
    assert extractor.calls == 1
    assert analyzer.calls == 1

    repetido = post_bytes()
    assert repetido.status_code == 409
    assert repetido.json() == {"detail": "duplicate_document"}
    assert extractor.calls == 1
    assert analyzer.calls == 1

    auth_as(segundo)
    otro = post_bytes()
    assert otro.status_code == 201
    assert otro.json()["documento_id"] != inicial.json()["documento_id"]
    assert extractor.calls == 2

    with engine.connect() as connection:
        assert count(connection, "documento") == 2
        assert count(connection, "documento", primero) == 1
        assert count(connection, "documento", segundo) == 1
        assert count(connection, "auditoria") == 2


def test_validado_sin_entidades_no_inserta_etiquetas(
    migrated: str, engine: Engine
) -> None:
    """§8.3: un documento validado sin entidades no tiene filas de etiqueta."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, _ = service_with("Texto clínico sin datos personales.", [])
    install(FakeExtractor(ExtractionResult(text="Texto clínico sin datos personales.")), service)

    response = post_bytes()

    assert response.status_code == 201
    documento_id = uuid.UUID(response.json()["documento_id"])
    with engine.connect() as connection:
        documento = documento_de(connection, documento_id)
        assert documento["texto_anonimizado"] == "Texto clínico sin datos personales."
        assert etiquetas_de(connection, documento_id) == []
        assert count(connection, "auditoria", paciente) == 1


def test_consultas_de_duplicado_y_limite_no_cargan_el_texto(
    migrated: str, engine: Engine
) -> None:
    """AC-11 y ADR-030 §8: las comprobaciones no leen `texto_anonimizado`."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    extractor = FakeExtractor()
    service, _ = standard_service()
    install(extractor, service)
    motor_app = get_engine()
    sentencias: list[str] = []

    def capturar(conn, cursor, statement, parameters, context, executemany):
        sentencias.append(statement)

    event.listen(motor_app, "before_cursor_execute", capturar)
    try:
        ficheros = [b"%PDF-1.7\n" + bytes([i]) * 512 for i in range(1, 5)]
        for data in ficheros[:3]:
            assert post_bytes(data).status_code == 201

        sentencias.clear()
        duplicado = post_bytes(ficheros[0])
        assert duplicado.status_code == 409
        assert duplicado.json() == {"detail": "duplicate_document"}
        assert not any(
            "texto_anonimizado" in sentencia for sentencia in sentencias
        )

        sentencias.clear()
        limite = post_bytes(ficheros[3])
        assert limite.status_code == 409
        assert limite.json() == {"detail": "limit_exceeded"}
        assert not any(
            "texto_anonimizado" in sentencia for sentencia in sentencias
        )
    finally:
        event.remove(motor_app, "before_cursor_execute", capturar)


def test_lectura_del_dueno_forma_orden_y_sin_regenerar(
    migrated: str, engine: Engine
) -> None:
    """AC-11: forma de ACO-036 §8.1, orden de etiquetas y texto almacenado."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    service, _ = standard_service()
    install(FakeExtractor(), service)
    subida = post_bytes()
    assert subida.status_code == 201
    documento_id = subida.json()["documento_id"]

    response = client.get(f"{URL}/{documento_id}")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "documento_id",
        "estado_anon",
        "posiciones_validas",
        "texto",
        "etiquetas",
    }
    assert body["documento_id"] == documento_id
    assert body["estado_anon"] == "pendiente"
    assert body["posiciones_validas"] is True
    assert body["texto"] == "Paciente: [PACIENTE]. DNI: [DNI]."
    etiquetas = body["etiquetas"]
    assert len(etiquetas) == 2
    for etiqueta in etiquetas:
        assert set(etiqueta) == LABEL_FIELDS
        assert etiqueta["fuente"] == "presidio"
        assert etiqueta["confirmada"] is True
        assert body["texto"][
            etiqueta["posicion_inicio"] : etiqueta["posicion_fin"]
        ] == etiqueta["etiqueta"]
    assert [(e["posicion_inicio"], e["numero"]) for e in etiquetas] == sorted(
        (e["posicion_inicio"], e["numero"]) for e in etiquetas
    )
    assert [e["etiqueta"] for e in etiquetas] == ["[PACIENTE]", "[DNI]"]

    # La lectura no regenera el texto: devuelve exactamente lo guardado.
    with engine.begin() as connection:
        connection.execute(
            sa.text(
                "UPDATE documento SET texto_anonimizado = :texto, "
                "estado_anon = 'validado', posiciones_validas = false "
                "WHERE documento_id = :id"
            ),
            {"texto": "Texto almacenado sin regenerar.", "id": documento_id},
        )
    segunda = client.get(f"{URL}/{documento_id}")
    assert segunda.status_code == 200
    assert segunda.json()["texto"] == "Texto almacenado sin regenerar."
    assert segunda.json()["estado_anon"] == "validado"
    assert segunda.json()["posiciones_validas"] is False


def test_lectura_de_otro_paciente_o_inexistente_es_404(
    migrated: str, engine: Engine
) -> None:
    """AC-11: 404 sin revelar si no existe o es de otro."""
    dueño = uuid.uuid4()
    auth_as(dueño)
    install(FakeExtractor(), standard_service()[0])
    documento_id = post_bytes().json()["documento_id"]

    auth_as(uuid.uuid4())
    ajeno = client.get(f"{URL}/{documento_id}")
    assert ajeno.status_code == 404
    assert ajeno.json() == {"detail": "document_not_found"}

    inexistente = client.get(f"{URL}/{uuid.uuid4()}")
    assert inexistente.status_code == 404
    assert inexistente.json() == {"detail": "document_not_found"}


def test_sin_token_responde_401(monkeypatch: pytest.MonkeyPatch) -> None:
    """§8.3 y AC-11: sin token, 401 en alta y lectura."""
    monkeypatch.setenv(ISSUER_ENV, "http://localhost:8080/realms/acompas")
    monkeypatch.setenv(
        JWKS_URL_ENV,
        "http://keycloak:8080/realms/acompas/protocol/openid-connect/certs",
    )
    app.dependency_overrides[get_jwks_client] = lambda: None
    try:
        subida = post_bytes()
        assert subida.status_code == 401
        assert subida.json() == {"detail": "unauthorized"}

        lectura = client.get(f"{URL}/{uuid.uuid4()}")
        assert lectura.status_code == 401
        assert lectura.json() == {"detail": "unauthorized"}
    finally:
        app.dependency_overrides.pop(get_jwks_client, None)


def test_validacion_saneada_sin_eco(migrated: str) -> None:
    """AC-13 y §8.5: `/api/documents` devuelve `invalid_request` sin eco."""
    auth_as(uuid.uuid4())

    sin_fichero = client.post(URL, files={"otro": ("informe_rosario.pdf", PDF_BYTES, "application/pdf")})
    assert sin_fichero.status_code == 422
    assert sin_fichero.json() == {"detail": "invalid_request"}
    assert "informe_rosario.pdf" not in sin_fichero.text

    json_plano = client.post(URL, json={"text": TEXT})
    assert json_plano.status_code == 422
    assert json_plano.json() == {"detail": "invalid_request"}
    assert "Rosario" not in json_plano.text

    uuid_invalido = client.get(f"{URL}/no-es-un-uuid")
    assert uuid_invalido.status_code == 422
    assert uuid_invalido.json() == {"detail": "invalid_request"}
    assert "no-es-un-uuid" not in uuid_invalido.text


def test_auditoria_escribe_la_ip_de_aco_039(
    migrated: str, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-12: `ip_origen` sale de `client_ip` con ACO-039 §8.7."""
    auth_as(uuid.uuid4())
    install(FakeExtractor(), standard_service()[0])

    monkeypatch.setenv("TRUSTED_PROXIES", "10.0.0.0/8")
    detras_proxy = TestClient(app, client=("10.0.0.5", 50000))
    response = post_bytes(
        target=detras_proxy,
        headers={"X-Forwarded-For": "203.0.113.77, 10.0.0.2"},
    )
    assert response.status_code == 201

    monkeypatch.delenv("TRUSTED_PROXIES", raising=False)
    auth_as(uuid.uuid4())
    directo = TestClient(app, client=("203.0.113.10", 50000))
    response = post_bytes(
        target=directo, headers={"X-Forwarded-For": "198.51.100.20"}
    )
    assert response.status_code == 201

    with engine.connect() as connection:
        ips = {
            fila[0]
            for fila in connection.execute(
                sa.text("SELECT ip_origen FROM auditoria")
            ).all()
        }
    assert ips == {"203.0.113.77", "203.0.113.10"}


def test_fallo_de_auditoria_deshace_todo(
    migrated: str, engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-12: si falla el evento, no queda documento, etiquetas ni paciente."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])

    def boom(*args, **kwargs):
        raise RuntimeError(TEXT)

    original = documents_service._registrar_auditoria
    documents_service._registrar_auditoria = boom
    caplog.set_level(logging.INFO)
    try:
        failing = TestClient(app, raise_server_exceptions=False)
        response = post_bytes(
            filename="informe_rosario.pdf", target=failing
        )
    finally:
        documents_service._registrar_auditoria = original

    assert response.status_code == 500
    assert TEXT not in response.text and NAME not in response.text
    assert "informe_rosario.pdf" not in response.text
    assert TEXT not in caplog.text and NAME not in caplog.text
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0


def test_fallo_de_etiquetas_deshace_documento_y_paciente(
    migrated: str, engine: Engine
) -> None:
    """AC-12: si falla la escritura de etiquetas, no queda ninguna escritura."""
    paciente = uuid.uuid4()
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])

    def boom(session):
        raise RuntimeError("catálogo")

    original = documents_service._catalogo
    documents_service._catalogo = boom
    try:
        failing = TestClient(app, raise_server_exceptions=False)
        response = post_bytes(target=failing)
    finally:
        documents_service._catalogo = original

    assert response.status_code == 500
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "etiqueta_anonimizacion") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0


def test_privacidad_en_logs_respuestas_y_residuo_temporal(
    migrated: str,
    engine: Engine,
    caplog: pytest.LogCaptureFixture,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-13: sin texto, valores ni nombre de fichero; sin temporales."""
    trabajo = tmp_path / "work"
    temporal = tmp_path / "tmp"
    trabajo.mkdir()
    temporal.mkdir()
    monkeypatch.chdir(trabajo)
    monkeypatch.setattr(tempfile, "tempdir", str(temporal))
    monkeypatch.setenv("TMPDIR", str(temporal))

    paciente = uuid.uuid4()
    auth_as(paciente)
    install(FakeExtractor(), standard_service()[0])
    caplog.set_level(logging.INFO)
    nombre_fichero = "informe_sintetico_rosario_albendea.pdf"
    # Más de 1 MB: Starlette escribe el temporal y cerrar la subida lo borra.
    grande = b"%PDF-1.7\n" + b"0" * (2 * 1024 * 1024)

    response = post_bytes(data=grande, filename=nombre_fichero)

    assert response.status_code == 201
    assert TEXT not in response.text
    assert NAME not in response.text and DNI not in response.text
    assert nombre_fichero not in response.text
    assert TEXT not in caplog.text and NAME not in caplog.text
    assert nombre_fichero not in caplog.text
    assert list(temporal.rglob("*")) == []

    with engine.connect() as connection:
        auditoria = connection.execute(
            sa.text("SELECT * FROM auditoria")
        ).mappings().one()
        assert TEXT not in str(dict(auditoria))
        assert NAME not in str(dict(auditoria))
        assert nombre_fichero not in str(dict(auditoria))


def test_error_inesperado_se_sanea(
    migrated: str, engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    """§8.5 y AC-13: un fallo inesperado no filtra el texto."""
    auth_as(uuid.uuid4())
    install(FakeExtractor(error=RuntimeError(TEXT)), standard_service()[0])
    caplog.set_level(logging.INFO)
    failing = TestClient(app, raise_server_exceptions=False)

    response = post_bytes(filename="informe_rosario.pdf", target=failing)

    assert response.status_code == 500
    assert TEXT not in response.text and NAME not in response.text
    assert "informe_rosario.pdf" not in response.text
    assert TEXT not in caplog.text and NAME not in caplog.text
    with engine.connect() as connection:
        assert count(connection, "documento") == 0
        assert count(connection, "auditoria") == 0
        assert count(connection, "paciente") == 0
