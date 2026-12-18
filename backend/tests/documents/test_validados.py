"""Consulta de los documentos validados de un paciente (ACO-044: §8.2, AC-01, AC-02).

Base propia migrada por test, como la fixture de ACO-038; se salta sin
`DATABASE_URL`. Datos inventados, sin red ni modelos.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timedelta

import pytest
import sqlalchemy as sa
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.db.session import get_engine
from app.services.documents import cargar_documentos_validados
from app.services.documents.service import hash_texto

BASE = datetime(2026, 12, 17, 10, 0)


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
    hash_correcto: bool = True,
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
            # El hash del texto es el de ACO-043 salvo que se pida uno roto.
            "hash_t": hash_texto(texto) if hash_correcto else "0" * 64,
            "posiciones": posiciones_validas,
        },
    )
    return documento_id


def test_solo_validados_del_paciente_en_orden(engine: Engine) -> None:
    """AC-01 y AC-02: ni pendientes ni de otro paciente; orden de `creado_en`."""
    mio, otro = uuid.uuid4(), uuid.uuid4()
    with engine.begin() as connection:
        documento(connection, mio, nombre="Segundo", texto="Texto B.", creado_en=BASE + timedelta(minutes=2))
        documento(connection, mio, nombre="Pendiente", texto="Texto P.", estado="pendiente", creado_en=BASE)
        documento(connection, mio, nombre="Primero", texto="Texto A.", creado_en=BASE + timedelta(minutes=1))
        documento(connection, otro, nombre="Ajeno", texto="Texto ajeno.")

    assert cargar_documentos_validados(mio) == [
        ("Primero", "Texto A."),
        ("Segundo", "Texto B."),
    ]
    assert cargar_documentos_validados(otro) == [("Ajeno", "Texto ajeno.")]


def test_sin_validados_devuelve_lista_vacia(engine: Engine) -> None:
    mio = uuid.uuid4()
    with engine.begin() as connection:
        documento(connection, mio, nombre="Pendiente", texto="Texto P.", estado="pendiente")

    assert cargar_documentos_validados(mio) == []
    assert cargar_documentos_validados(uuid.uuid4()) == []


def test_empate_de_creado_en_se_ordena_por_documento_id(engine: Engine) -> None:
    mio = uuid.uuid4()
    primero = uuid.UUID("00000000-0000-4000-8000-000000000001")
    segundo = uuid.UUID("00000000-0000-4000-8000-000000000002")
    with engine.begin() as connection:
        documento(connection, mio, nombre="B", texto="Texto B.", documento_id=segundo)
        documento(connection, mio, nombre="A", texto="Texto A.", documento_id=primero)

    assert [nombre for nombre, _ in cargar_documentos_validados(mio)] == ["A", "B"]


def test_como_maximo_tres(engine: Engine) -> None:
    """El alta no deja más de tres, pero la consulta acota igual (§8.2)."""
    mio = uuid.uuid4()
    with engine.begin() as connection:
        for minuto in range(4):
            documento(
                connection,
                mio,
                nombre=f"D{minuto}",
                texto=f"Texto {minuto}.",
                creado_en=BASE + timedelta(minutes=minuto),
            )

    assert [nombre for nombre, _ in cargar_documentos_validados(mio)] == ["D0", "D1", "D2"]


def test_filtra_en_sql_y_solo_pide_nombre_y_texto(engine: Engine) -> None:
    """§7 y §8.2: el filtro va en el WHERE y no se cargan columnas de más."""
    mio = uuid.uuid4()
    with engine.begin() as connection:
        documento(connection, mio, nombre="A", texto="Texto A.")

    sentencias: list[str] = []

    def capturar(conn, cursor, statement, parameters, context, executemany):
        sentencias.append(statement)

    app_engine = get_engine()
    event.listen(app_engine, "before_cursor_execute", capturar)
    try:
        cargar_documentos_validados(mio)
    finally:
        event.remove(app_engine, "before_cursor_execute", capturar)

    [select] = [s for s in sentencias if s.lstrip().upper().startswith("SELECT")]
    columnas, resto = re.split(r"\sFROM\s", select, maxsplit=1)
    assert "documento.nombre" in columnas
    assert "documento.texto_anonimizado" in columnas
    assert "documento.hash_texto_anonimizado" in columnas
    for columna in ("hash_fichero", "estado_anon", "documento_id", "paciente_id", "confianza", "posiciones_validas"):
        assert columna not in columnas
    assert "documento.paciente_id = " in resto
    assert "documento.estado_anon = " in resto
    assert "documento.posiciones_validas IS true" in resto
    assert "LIMIT" in resto.upper()


def test_posiciones_invalidas_no_se_cargan(engine: Engine) -> None:
    """AC-02: un documento invalidado por ACO-036 no entra en el turno."""
    mio = uuid.uuid4()
    with engine.begin() as connection:
        documento(connection, mio, nombre="Valido", texto="Texto bueno.")
        documento(connection, mio, nombre="Invalido", texto="Texto malo.", posiciones_validas=False)

    assert cargar_documentos_validados(mio) == [("Valido", "Texto bueno.")]


def estado_de(engine: Engine, documento_id: uuid.UUID) -> tuple:
    with engine.connect() as connection:
        return tuple(
            connection.execute(
                sa.text(
                    "SELECT estado_anon, posiciones_validas FROM documento WHERE documento_id = :id"
                ),
                {"id": documento_id},
            ).one()
        )


def test_hash_no_coincidente_se_excluye_sin_invalidar(
    engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    """§8.2 y AC-02: solo lectura; el aviso no lleva datos del paciente ni del documento."""
    caplog.set_level(logging.DEBUG)
    mio = uuid.uuid4()
    with engine.begin() as connection:
        documento(connection, mio, nombre="Bueno", texto="Texto bueno.")
        roto = documento(
            connection,
            mio,
            nombre="Roto",
            texto="Texto alterado.",
            hash_correcto=False,
            creado_en=BASE + timedelta(minutes=1),
        )
        tipo = connection.execute(
            sa.text("SELECT tipo_etiqueta_id FROM tipo_etiqueta WHERE etiqueta = '[PACIENTE]'")
        ).scalar_one()
        connection.execute(
            sa.text(
                "INSERT INTO etiqueta_anonimizacion (etiqueta_id, documento_id, tipo_etiqueta_id, "
                "numero, tipo_entidad, fuente, confirmada, posicion_inicio, posicion_fin) "
                "VALUES (:id, :doc, :tipo, 1, 'PACIENTE', 'paciente', true, 0, 5)"
            ),
            {"id": uuid.uuid4(), "doc": roto, "tipo": tipo},
        )

    assert cargar_documentos_validados(mio) == [("Bueno", "Texto bueno.")]

    # No se invalida ni se borran sus marcas: la conversación no escribe.
    assert estado_de(engine, roto) == ("validado", True)
    with engine.connect() as connection:
        etiquetas = connection.execute(
            sa.text("SELECT count(*) FROM etiqueta_anonimizacion WHERE documento_id = :id"),
            {"id": roto},
        ).scalar_one()
    assert etiquetas == 1
    avisos = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert [r.getMessage() for r in avisos] == [
        "Conversación: 1 documento(s) excluido(s) por hash no coincidente"
    ]
    for dato in (str(mio), str(roto), "Roto", "Bueno", "Texto alterado.", "Texto bueno."):
        assert dato not in caplog.text
