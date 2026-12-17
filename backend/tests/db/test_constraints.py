"""Restricciones del esquema (ACO-038: AC-03, AC-06 y P14).

Se insertan filas sintéticas y se comprueba qué rechaza PostgreSQL. El orden de
borrado de ADR-025 §3 se apoya en que las claves foráneas sean `RESTRICT`:
aquí se verifica que un padre con hijos no se puede borrar. Y en que cada fila
tenga dueño (P14): sin `NOT NULL`, el borrado por UUID no la encontraría.
"""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest
import sqlalchemy as sa
from sqlalchemy.engine import Engine

import app.db.models  # noqa: F401  (registra las tablas en Base.metadata)
from app.db.base import Base

AHORA = datetime(2026, 11, 28, 12, 0, 0)


def tabla(nombre: str) -> sa.Table:
    return Base.metadata.tables[nombre]


def ejecutar(engine: Engine, sentencia) -> None:
    with engine.begin() as connection:
        connection.execute(sentencia)


@pytest.fixture
def paciente(engine: Engine) -> uuid.UUID:
    paciente_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("paciente")
        .insert()
        .values(paciente_id=paciente_id, creado_en=AHORA, activo=True),
    )
    return paciente_id


@pytest.fixture
def documento(engine: Engine, paciente: uuid.UUID) -> uuid.UUID:
    tipo_doc_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("tipo_documento")
        .insert()
        .values(tipo_doc_id=tipo_doc_id, nombre="Informe de patología"),
    )
    documento_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("documento")
        .insert()
        .values(
            documento_id=documento_id,
            paciente_id=paciente,
            tipo_doc_id=tipo_doc_id,
            nombre="Informe de patología 2026-11-28",
            texto_anonimizado="Texto sintético anonimizado.",
            hash_fichero="0" * 64,
            estado_anon="validado",
            creado_en=AHORA,
            hash_texto_anonimizado="1" * 64,
        ),
    )
    return documento_id


def test_posicion_nula_se_rechaza(engine: Engine, documento: uuid.UUID) -> None:
    """Las columnas de posición son `NOT NULL` (ADR-022 §3)."""
    tipo_etiqueta_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("tipo_etiqueta")
        .insert()
        .values(tipo_etiqueta_id=tipo_etiqueta_id, etiqueta="SANITARIO"),
    )
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("etiqueta_anonimizacion")
            .insert()
            .values(
                etiqueta_id=uuid.uuid4(),
                documento_id=documento,
                tipo_etiqueta_id=tipo_etiqueta_id,
                numero=1,
                tipo_entidad="PERSONAL_SANITARIO",
                fuente="presidio",
                confirmada=True,
                posicion_inicio=None,
                posicion_fin=10,
            ),
        )


def test_keycloak_id_duplicado_se_rechaza(engine: Engine) -> None:
    """`ADMINISTRADOR.keycloak_id` es único (ADR-022 §5)."""
    valores = dict(
        keycloak_id="sintetico-admin",
        nombre="Admin",
        email="admin@example.com",
        activo=True,
        creado_en=AHORA,
    )
    ejecutar(
        engine,
        tabla("administrador")
        .insert()
        .values(administrador_id=uuid.uuid4(), **valores),
    )
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("administrador").insert().values(
                administrador_id=uuid.uuid4(), **valores
            ),
        )


def test_hash_repetido_por_paciente_se_rechaza(
    engine: Engine, paciente: uuid.UUID, documento: uuid.UUID
) -> None:
    """Un mismo fichero no se sube dos veces por el mismo paciente (ADR-012)."""
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("documento")
            .insert()
            .values(
                documento_id=uuid.uuid4(),
                paciente_id=paciente,
                nombre="Repetido",
                texto_anonimizado="Texto sintético repetido.",
                hash_fichero="0" * 64,
                estado_anon="validado",
                creado_en=AHORA,
                hash_texto_anonimizado="2" * 64,
            ),
        )


def test_hash_repetido_en_otro_paciente_se_acepta(
    engine: Engine, documento: uuid.UUID
) -> None:
    """El único es por paciente: otro paciente puede subir el mismo fichero."""
    otro = uuid.uuid4()
    ejecutar(
        engine,
        tabla("paciente")
        .insert()
        .values(paciente_id=otro, creado_en=AHORA, activo=True),
    )
    ejecutar(
        engine,
        tabla("documento")
        .insert()
        .values(
            documento_id=uuid.uuid4(),
            paciente_id=otro,
            nombre="Mismo fichero",
            texto_anonimizado="Texto sintético de otro paciente.",
            hash_fichero="0" * 64,
            estado_anon="validado",
            creado_en=AHORA,
            hash_texto_anonimizado="3" * 64,
        ),
    )


def test_motivo_que_no_esta_en_el_catalogo_se_rechaza(
    engine: Engine, paciente: uuid.UUID
) -> None:
    """Las dos columnas de motivo son claves foráneas (ADR-021 §2)."""
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("solicitud_desbloqueo_credito")
            .insert()
            .values(
                solicitud_id=uuid.uuid4(),
                paciente_id=paciente,
                fecha_solicitud=AHORA,
                motivo=uuid.uuid4(),
                estado="pendiente",
            ),
        )


@pytest.mark.parametrize(
    ("columna", "catalogo", "pk"),
    [
        ("motivo_resolucion", "motivo_solicitud", "motivo_solicitud_id"),
        ("motivo", "motivo_resolucion", "motivo_resolucion_id"),
    ],
)
def test_un_motivo_del_catalogo_equivocado_se_rechaza(
    engine: Engine,
    paciente: uuid.UUID,
    columna: str,
    catalogo: str,
    pk: str,
) -> None:
    """Cada columna apunta a su catálogo, no al otro (AC-03; ADR-021 §2)."""
    identificador = uuid.uuid4()
    ejecutar(
        engine,
        tabla(catalogo)
        .insert()
        .values(etiqueta="Motivo sintético", activo=True, **{pk: identificador}),
    )
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("solicitud_desbloqueo_credito")
            .insert()
            .values(
                solicitud_id=uuid.uuid4(),
                paciente_id=paciente,
                fecha_solicitud=AHORA,
                estado="pendiente",
                **{columna: identificador},
            ),
        )


def test_solicitud_pendiente_sin_motivo_se_acepta(
    engine: Engine, paciente: uuid.UUID
) -> None:
    """`motivo` es opcional y `motivo_resolucion` también (ADR-021 §1)."""
    ejecutar(
        engine,
        tabla("solicitud_desbloqueo_credito")
        .insert()
        .values(
            solicitud_id=uuid.uuid4(),
            paciente_id=paciente,
            fecha_solicitud=AHORA,
            estado="pendiente",
        ),
    )


def test_numero_de_etiqueta_repetido_se_rechaza(
    engine: Engine, documento: uuid.UUID
) -> None:
    """La numeración se reinicia por documento (ADR-012; ficha P3)."""
    tipo_etiqueta_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("tipo_etiqueta")
        .insert()
        .values(tipo_etiqueta_id=tipo_etiqueta_id, etiqueta="SANITARIO"),
    )
    valores = dict(
        documento_id=documento,
        tipo_etiqueta_id=tipo_etiqueta_id,
        numero=1,
        tipo_entidad="PERSONAL_SANITARIO",
        fuente="presidio",
        confirmada=True,
        posicion_inicio=0,
        posicion_fin=10,
    )
    ejecutar(
        engine,
        tabla("etiqueta_anonimizacion").insert().values(
            etiqueta_id=uuid.uuid4(), **valores
        ),
    )
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("etiqueta_anonimizacion").insert().values(
                etiqueta_id=uuid.uuid4(), **valores
            ),
        )


@pytest.fixture
def tipo_etiqueta(engine: Engine) -> uuid.UUID:
    tipo_etiqueta_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("tipo_etiqueta")
        .insert()
        .values(tipo_etiqueta_id=tipo_etiqueta_id, etiqueta="SANITARIO"),
    )
    return tipo_etiqueta_id


@pytest.fixture
def publicacion(engine: Engine) -> uuid.UUID:
    publicacion_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("publicacion")
        .insert()
        .values(
            publicacion_id=publicacion_id,
            pmcid="PMC1111111",
            titulo="Artículo sintético",
            curada=True,
            activa=True,
            indexada_en=AHORA,
        ),
    )
    return publicacion_id


@pytest.mark.parametrize(
    "caso",
    [
        "documento",
        "etiqueta_sin_documento",
        "etiqueta_sin_tipo",
        "sesion",
        "mensaje",
        "preferencia_resumen",
        "consumo_llm",
        "solicitud_desbloqueo_credito",
        "fragmento_rag",
    ],
)
def test_una_fila_sin_su_dueno_se_rechaza(
    engine: Engine,
    documento: uuid.UUID,
    tipo_etiqueta: uuid.UUID,
    publicacion: uuid.UUID,
    caso: str,
) -> None:
    """Cada tabla exige su dueño (ficha P14; ADR-025 §3 y §5).

    Se omite solo la columna de pertenencia: el resto de la fila es válido, así
    que lo que rechaza es el `NOT NULL` y no otra restricción.
    """
    filas = {
        # Sin `paciente_id`; `tipo_doc_id` puede faltar y no es el dueño.
        "documento": (
            "documento",
            dict(
                documento_id=uuid.uuid4(),
                nombre="Sin paciente",
                texto_anonimizado="Texto sintético sin paciente.",
                hash_fichero="4" * 64,
                estado_anon="validado",
                creado_en=AHORA,
                hash_texto_anonimizado="5" * 64,
            ),
        ),
        # Sin `documento_id`, con el tipo de etiqueta ya creado.
        "etiqueta_sin_documento": (
            "etiqueta_anonimizacion",
            dict(
                etiqueta_id=uuid.uuid4(),
                tipo_etiqueta_id=tipo_etiqueta,
                numero=1,
                tipo_entidad="PERSONAL_SANITARIO",
                fuente="presidio",
                confirmada=True,
                posicion_inicio=0,
                posicion_fin=10,
            ),
        ),
        # Sin `tipo_etiqueta_id`, con el documento ya creado.
        "etiqueta_sin_tipo": (
            "etiqueta_anonimizacion",
            dict(
                etiqueta_id=uuid.uuid4(),
                documento_id=documento,
                numero=1,
                tipo_entidad="PERSONAL_SANITARIO",
                fuente="presidio",
                confirmada=True,
                posicion_inicio=0,
                posicion_fin=10,
            ),
        ),
        "sesion": (
            "sesion",
            dict(
                sesion_id=uuid.uuid4(),
                iniciada_en=AHORA,
                ultima_actividad=AHORA,
                activa=True,
            ),
        ),
        "mensaje": (
            "mensaje",
            dict(
                mensaje_id=uuid.uuid4(),
                rol="usuario",
                contenido="Texto sintético",
                creado_en=AHORA,
            ),
        ),
        "preferencia_resumen": (
            "preferencia_resumen",
            dict(
                preferencia_id=uuid.uuid4(),
                tipo="ocultar",
                campo_o_seccion="diagnostico",
                creado_en=AHORA,
            ),
        ),
        "consumo_llm": (
            "consumo_llm",
            dict(
                consumo_id=uuid.uuid4(),
                tokens_consumidos=10,
                creado_en=AHORA,
            ),
        ),
        "solicitud_desbloqueo_credito": (
            "solicitud_desbloqueo_credito",
            dict(
                solicitud_id=uuid.uuid4(),
                fecha_solicitud=AHORA,
                estado="pendiente",
            ),
        ),
        "fragmento_rag": (
            "fragmento_rag",
            dict(
                fragmento_id=uuid.uuid4(),
                contenido="Fragmento sintético",
                embedding=[0.0] * 768,
                posicion=0,
                creado_en=AHORA,
            ),
        ),
    }
    nombre, valores = filas[caso]
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(engine, tabla(nombre).insert().values(**valores))


def test_borrar_un_paciente_con_documentos_falla(
    engine: Engine, paciente: uuid.UUID, documento: uuid.UUID
) -> None:
    """`RESTRICT`: el orden de borrado lo lleva la aplicación (ADR-025 §3)."""
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("paciente")
            .delete()
            .where(tabla("paciente").c.paciente_id == paciente),
        )


def test_borrar_una_publicacion_con_fragmentos_falla(engine: Engine) -> None:
    """El corpus no se borra por detrás de sus fragmentos."""
    publicacion_id = uuid.uuid4()
    ejecutar(
        engine,
        tabla("publicacion")
        .insert()
        .values(
            publicacion_id=publicacion_id,
            pmcid="PMC0000000",
            titulo="Artículo sintético",
            curada=True,
            activa=True,
            indexada_en=AHORA,
        ),
    )
    ejecutar(
        engine,
        tabla("fragmento_rag")
        .insert()
        .values(
            fragmento_id=uuid.uuid4(),
            publicacion_id=publicacion_id,
            contenido="Fragmento sintético",
            embedding=[0.0] * 768,
            posicion=0,
            creado_en=AHORA,
        ),
    )
    with pytest.raises(sa.exc.IntegrityError):
        ejecutar(
            engine,
            tabla("publicacion")
            .delete()
            .where(tabla("publicacion").c.publicacion_id == publicacion_id),
        )
