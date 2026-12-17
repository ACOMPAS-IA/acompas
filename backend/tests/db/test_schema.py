"""Forma del esquema migrado (ACO-038: AC-02, AC-03 y AC-04; ACO-039).

Todo se comprueba contra la base migrada, no contra los modelos: lo que
importa es lo que PostgreSQL tiene.
"""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy import Inspector, inspect
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Engine

TABLAS = {
    "administrador",
    "paciente",
    "email_autorizado",
    "tipo_documento",
    "documento",
    "tipo_etiqueta",
    "etiqueta_anonimizacion",
    "sesion",
    "mensaje",
    "publicacion",
    "fragmento_rag",
    "preferencia_resumen",
    "consumo_llm",
    "credito_paciente",
    "solicitud_desbloqueo_credito",
    "entrada_glosario",
    "motivo_solicitud",
    "motivo_resolucion",
    # ACO-039: las dos de auditoría de ADR-024 §3, en la migración `0002`.
    "auditoria",
    "auditoria_retencion",
}

# La tabla de otro ACO que puede existir sin ser de este modelo.
TABLAS_DE_OTRO_ACO = {"mensaje_fragmento"}


@pytest.fixture
def inspector(engine: Engine) -> Inspector:
    return inspect(engine)


def columnas(inspector: Inspector, tabla: str) -> dict[str, dict]:
    return {columna["name"]: columna for columna in inspector.get_columns(tabla)}


def test_tablas_del_modelo(inspector: Inspector) -> None:
    """20 tablas del modelo más la de Alembic; ninguna de otro ACO."""
    tablas = set(inspector.get_table_names())
    assert tablas - {"alembic_version"} == TABLAS
    assert len(TABLAS) == 20
    assert not tablas & TABLAS_DE_OTRO_ACO


def test_claves_primarias_uuid(inspector: Inspector) -> None:
    """Todas las claves primarias son UUID (ADR-022 §1)."""
    for tabla in TABLAS:
        pk = inspector.get_pk_constraint(tabla)["constrained_columns"]
        assert pk, f"{tabla} no tiene clave primaria"
        tipos = columnas(inspector, tabla)
        for nombre in pk:
            assert isinstance(
                tipos[nombre]["type"], postgresql.UUID
            ), f"{tabla}.{nombre} no es UUID"


def test_columnas_de_la_ficha(inspector: Inspector) -> None:
    """Posiciones, hash, invalidez, embedding y array (ADR-022; ficha §8)."""
    documento = columnas(inspector, "documento")
    assert documento["hash_texto_anonimizado"]["nullable"] is False
    # `VARCHAR(64)` y no `CHAR(64)`: el tipo tiene que ser de longitud variable.
    for nombre in ("hash_texto_anonimizado", "hash_fichero"):
        tipo = documento[nombre]["type"]
        assert isinstance(tipo, sa.VARCHAR), f"{nombre} no es VARCHAR"
        assert not isinstance(tipo, sa.CHAR), f"{nombre} es CHAR"
        assert tipo.length == 64
    assert documento["posiciones_validas"]["nullable"] is False
    # ACO-043: el texto canónico sustituye a `ruta_almacen` (ADR-030).
    assert isinstance(documento["texto_anonimizado"]["type"], sa.Text)
    assert documento["texto_anonimizado"]["nullable"] is False
    assert "ruta_almacen" not in documento

    etiqueta = columnas(inspector, "etiqueta_anonimizacion")
    assert etiqueta["posicion_inicio"]["nullable"] is False
    assert etiqueta["posicion_fin"]["nullable"] is False
    assert isinstance(etiqueta["posicion_inicio"]["type"], sa.Integer)

    fragmento = columnas(inspector, "fragmento_rag")
    assert isinstance(fragmento["embedding"]["type"], Vector)
    assert fragmento["embedding"]["type"].dim == 768
    assert fragmento["embedding"]["nullable"] is False

    mensaje = columnas(inspector, "mensaje")
    assert isinstance(mensaje["fragmentos_rag"]["type"], postgresql.ARRAY)
    assert isinstance(
        mensaje["fragmentos_rag"]["type"].item_type, postgresql.UUID
    )


def test_claves_de_pertenencia_no_nulas(inspector: Inspector) -> None:
    """Cada fila tiene dueño (ficha P14; ADR-025 §3 y §5).

    Sin `NOT NULL`, una fila sin paciente no la encuentra el borrado por UUID
    —y la verificación de ADR-025 §5 daría el borrado por bueno— y la unicidad
    de `documento` y de `etiqueta_anonimizacion` no cubre el duplicado, porque
    los nulos no se comparan entre sí.
    """
    esperadas = {
        "documento": ["paciente_id"],
        "etiqueta_anonimizacion": ["documento_id", "tipo_etiqueta_id"],
        "sesion": ["paciente_id"],
        "mensaje": ["sesion_id"],
        "preferencia_resumen": ["paciente_id"],
        "consumo_llm": ["paciente_id"],
        "solicitud_desbloqueo_credito": ["paciente_id"],
        "fragmento_rag": ["publicacion_id"],
    }
    for tabla, nombres in esperadas.items():
        columnas_tabla = columnas(inspector, tabla)
        for nombre in nombres:
            assert (
                columnas_tabla[nombre]["nullable"] is False
            ), f"{tabla}.{nombre} admite nulo"

    # Las dos que sí pueden faltar, cada una con su motivo (P14).
    assert columnas(inspector, "solicitud_desbloqueo_credito")[
        "administrador_id"
    ]["nullable"] is True
    assert columnas(inspector, "documento")["tipo_doc_id"]["nullable"] is True


def test_nombres_en_ascii(inspector: Inspector, engine: Engine) -> None:
    """Ningún identificador lleva caracteres no ASCII (ficha P10).

    El atributo que el E/R escribe con eñe se llama `anio`.
    """
    assert "anio" in columnas(inspector, "publicacion")

    nombres = _nombres(inspector, engine)
    raros = sorted(nombre for nombre in nombres if not nombre.isascii())
    assert raros == []


def test_nombres_caben_en_sesenta_y_tres(inspector: Inspector, engine: Engine) -> None:
    """Ningún identificador se trunca en PostgreSQL.

    El límite son 63 bytes; un nombre más largo se recorta en silencio y puede
    chocar con otro. La clave foránea de `motivo_resolucion` es el caso que
    obligó a quitar la tabla referida de la convención.
    """
    largos = sorted(
        (nombre for nombre in _nombres(inspector, engine) if len(nombre) > 63),
        key=len,
    )
    assert largos == []


def _nombres(inspector: Inspector, engine: Engine) -> set[str]:
    """Tablas, columnas, restricciones e índices del esquema público."""
    nombres = set(TABLAS)
    for tabla in TABLAS:
        nombres.update(columnas(inspector, tabla))
        for restriccion in (
            inspector.get_unique_constraints(tabla)
            + inspector.get_foreign_keys(tabla)
            + inspector.get_indexes(tabla)
        ):
            if restriccion.get("name"):
                nombres.add(restriccion["name"])
    with engine.connect() as connection:
        nombres.update(
            fila[0]
            for fila in connection.execute(
                sa.text(
                    "SELECT indexname FROM pg_indexes WHERE schemaname = 'public'"
                )
            )
        )
        nombres.update(
            fila[0]
            for fila in connection.execute(
                sa.text(
                    "SELECT conname FROM pg_constraint "
                    "JOIN pg_class ON pg_class.oid = pg_constraint.conrelid "
                    "JOIN pg_namespace ON pg_namespace.oid = pg_class.relnamespace "
                    "WHERE pg_namespace.nspname = 'public'"
                )
            )
        )
    return nombres


def test_catalogos_de_motivo(inspector: Inspector) -> None:
    """Los dos catálogos de ADR-021, con su PK y su marca de activo."""
    for tabla, pk in (
        ("motivo_solicitud", "motivo_solicitud_id"),
        ("motivo_resolucion", "motivo_resolucion_id"),
    ):
        assert inspector.get_pk_constraint(tabla)["constrained_columns"] == [pk]
        columnas_tabla = columnas(inspector, tabla)
        assert columnas_tabla["etiqueta"]["nullable"] is False
        assert columnas_tabla["activo"]["nullable"] is False


def test_los_motivos_son_claves_foraneas_y_no_texto(inspector: Inspector) -> None:
    """AC-03: los dos motivos son FK a su catálogo, sin texto libre (ADR-021 §2)."""
    columnas_tabla = columnas(inspector, "solicitud_desbloqueo_credito")
    for nombre in ("motivo", "motivo_resolucion"):
        assert isinstance(
            columnas_tabla[nombre]["type"], postgresql.UUID
        ), f"{nombre} no es UUID"

    destinos = {
        tuple(clave["constrained_columns"]): clave["referred_table"]
        for clave in inspector.get_foreign_keys("solicitud_desbloqueo_credito")
    }
    assert destinos[("motivo",)] == "motivo_solicitud"
    assert destinos[("motivo_resolucion",)] == "motivo_resolucion"

    textos = [
        nombre
        for nombre, columna in columnas_tabla.items()
        if isinstance(columna["type"], sa.Text)
    ]
    assert textos == [], f"columnas de texto libre: {textos}"


def test_restricciones_unicas(inspector: Inspector) -> None:
    """ADR-022 §5, ADR-012 y la numeración de la ficha P3 (ACO-043)."""
    esperadas = {
        "administrador": [["keycloak_id"]],
        "email_autorizado": [["email"]],
        "documento": [["paciente_id", "hash_fichero"]],
        "etiqueta_anonimizacion": [
            ["documento_id", "tipo_etiqueta_id", "numero", "posicion_inicio"]
        ],
    }
    for tabla, columnas_unicas in esperadas.items():
        presentes = [
            restriccion["column_names"]
            for restriccion in inspector.get_unique_constraints(tabla)
        ]
        for columnas_esperadas in columnas_unicas:
            assert columnas_esperadas in presentes, f"falta el único en {tabla}"
    antiguas = [
        restriccion["column_names"]
        for restriccion in inspector.get_unique_constraints("etiqueta_anonimizacion")
    ]
    assert ["documento_id", "tipo_etiqueta_id", "numero"] not in antiguas


def test_fechas_sin_zona(inspector: Inspector) -> None:
    """`TIMESTAMP` como el Modelo E/R, sin zona horaria (ficha P13).

    La única excepción es `auditoria.ocurrido_en`, que ADR-024 §3 quiere
    `TIMESTAMPTZ` en UTC (ACO-039).
    """
    con_zona = set()
    for tabla in TABLAS:
        for nombre, columna in columnas(inspector, tabla).items():
            if isinstance(columna["type"], sa.DateTime) and columna["type"].timezone:
                con_zona.add((tabla, nombre))
    assert con_zona == {("auditoria", "ocurrido_en")}


def test_indices(engine: Engine) -> None:
    """Los cinco índices del E/R §4 con su forma (AC-04)."""
    with engine.connect() as connection:
        definiciones = dict(
            connection.execute(
                sa.text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE schemaname = 'public'"
                )
            ).all()
        )

    hnsw = definiciones["ix_fragmento_rag_embedding"]
    assert "USING hnsw" in hnsw
    assert "vector_cosine_ops" in hnsw

    assert "WHERE activa" in definiciones["ix_publicacion_activa"]
    assert "(sesion_id, creado_en)" in definiciones["ix_mensaje_sesion_id_creado_en"]

    # Los dos únicos del E/R §4 existen como índice.
    assert "uq_email_autorizado_email" in definiciones
    assert "uq_documento_paciente_id" in definiciones


def test_claves_foraneas_sin_cascada(inspector: Inspector) -> None:
    """Todas las claves foráneas son `RESTRICT` (AC-06; ficha P4)."""
    for tabla in TABLAS:
        for clave in inspector.get_foreign_keys(tabla):
            assert (
                clave["options"].get("ondelete") == "RESTRICT"
            ), f"{tabla}.{clave['constrained_columns']} no es RESTRICT"
