"""Auditoría: forma, privilegios, purga, anonimización y registro (ACO-039).

Los tests comprueban lo que PostgreSQL tiene y hace, no lo que dicen los
modelos. Cada test recibe una base propia migrada (fixture de ACO-038), con los
cinco roles ya creados y la `0002` aplicada.

Los privilegios se aplican con `SET ROLE` sobre la conexión del usuario de las
migraciones, que es superusuario en local y en la CI (P6): así cada prueba se
ejecuta con el rol de verdad y sin credenciales en el repositorio. `PUBLIC` se
comprueba en el catálogo, porque no hay un rol al que hacer `SET ROLE`.

Datos sintéticos: UUID y fechas inventados (ADR-008).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, time, timezone
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from psycopg import errors as pg_errors
from sqlalchemy import Inspector, inspect
from sqlalchemy.engine import Connection, Engine

from app.db.audit_roles import ROLES, ensure_audit_roles

BACKEND = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND / "alembic.ini"

# Los cuatro eventos generales y las listas cerradas de ADR-024 §1 y §2.
EVENTO = {
    "accion": "documento_cargado",
    "actor_tipo": "paciente",
    "entidad_afectada": "documento",
    "resultado": "exito",
}

REGISTRAR = (
    "SELECT public.auditoria_registrar("
    ":accion, :actor_tipo, :actor_id, :paciente_id, :entidad_afectada, "
    ":entidad_id, :ip_origen, :resultado)"
)


@pytest.fixture
def inspector(engine: Engine) -> Inspector:
    return inspect(engine)


def columnas(inspector: Inspector, tabla: str) -> dict[str, dict]:
    return {columna["name"]: columna for columna in inspector.get_columns(tabla)}


def insertar(
    connection: Connection, ocurrido_en: str = "now()", **valores
) -> uuid.UUID:
    """Inserta un evento como superusuario y devuelve su identificador.

    `ocurrido_en` es una expresión SQL, para poder fijar fechas respecto de
    `now()` sin que el test dependa del reloj de Python.
    """
    fila = {**EVENTO, **valores}
    nombres = ", ".join(fila)
    marcadores = ", ".join(f":{nombre}" for nombre in fila)
    return connection.execute(
        sa.text(
            f"INSERT INTO auditoria (ocurrido_en, {nombres}) "
            f"VALUES ({ocurrido_en}, {marcadores}) RETURNING auditoria_id"
        ),
        fila,
    ).scalar_one()


def crear_paciente(connection: Connection, paciente_id: uuid.UUID) -> uuid.UUID:
    """Fila mínima de paciente, para la clave foránea de `paciente_id`.

    La anonimización no borra la fila del paciente (ADR-025 §3): por eso la
    clave foránea `RESTRICT` no se dispara al anular el vínculo.
    """
    connection.execute(
        sa.text(
            "INSERT INTO paciente (paciente_id, creado_en, activo) "
            "VALUES (:paciente, now(), true)"
        ),
        {"paciente": paciente_id},
    )
    return paciente_id


@contextmanager
def como(engine: Engine, rol: str) -> Iterator[Connection]:
    """Conexión con el rol aplicado y la transacción abierta y deshecha."""
    with engine.connect() as connection:
        transaccion = connection.begin()
        try:
            connection.execute(sa.text(f"SET LOCAL ROLE {rol}"))
            yield connection
        finally:
            transaccion.rollback()


def denegado(engine: Engine, rol: str, sentencia: str, **parametros) -> None:
    """La sentencia falla por privilegios con ese rol.

    Se comprueba la clase del error de PostgreSQL y no su texto: el mensaje
    depende del idioma del servidor.
    """
    with pytest.raises(sa.exc.DBAPIError) as fallo:
        with como(engine, rol) as connection:
            connection.execute(sa.text(sentencia), parametros)
    assert isinstance(fallo.value.orig, pg_errors.InsufficientPrivilege)


# --- AC-01: forma de las tablas -------------------------------------------


def test_columnas_de_auditoria(inspector: Inspector) -> None:
    """§8.1: columnas, tipos y nulabilidades exactas."""
    tabla = columnas(inspector, "auditoria")
    assert list(tabla) == [
        "auditoria_id",
        "accion",
        "actor_tipo",
        "actor_id",
        "paciente_id",
        "entidad_afectada",
        "entidad_id",
        "ip_origen",
        "resultado",
        "ocurrido_en",
    ]
    assert inspector.get_pk_constraint("auditoria")["constrained_columns"] == [
        "auditoria_id"
    ]
    for nombre in ("accion", "actor_tipo", "entidad_afectada", "resultado"):
        assert tabla[nombre]["nullable"] is False, nombre

    # Los cuatro que la anonimización deja a nulo (ADR-024 §6).
    for nombre in ("actor_id", "paciente_id", "entidad_id", "ip_origen"):
        assert tabla[nombre]["nullable"] is True, nombre

    ip = tabla["ip_origen"]["type"]
    assert isinstance(ip, sa.VARCHAR) and ip.length == 45
    ocurrido = tabla["ocurrido_en"]
    assert isinstance(ocurrido["type"], sa.DateTime)
    assert ocurrido["type"].timezone is True
    assert ocurrido["nullable"] is False

    # La clave foránea al paciente es `RESTRICT`, como el resto (ACO-038 P4).
    claves = inspector.get_foreign_keys("auditoria")
    assert [clave["referred_table"] for clave in claves] == ["paciente"]
    assert claves[0]["options"].get("ondelete") == "RESTRICT"


def test_columnas_de_auditoria_retencion(inspector: Inspector) -> None:
    """§8.2: fecha sin hora, tipo con valor por defecto y motivo cerrado."""
    tabla = columnas(inspector, "auditoria_retencion")
    assert list(tabla) == ["id", "ocurrido_en", "tipo_documento", "motivo"]
    assert inspector.get_pk_constraint("auditoria_retencion")[
        "constrained_columns"
    ] == ["id"]

    ocurrido = tabla["ocurrido_en"]["type"]
    assert isinstance(ocurrido, sa.Date)
    assert not isinstance(ocurrido, sa.DateTime), "la retención no lleva hora"
    for nombre in ("ocurrido_en", "tipo_documento", "motivo"):
        assert tabla[nombre]["nullable"] is False

    # Ni paciente, ni actor, ni entidad, ni IP: solo fecha, tipo y motivo.
    assert not {"paciente_id", "actor_id", "entidad_id", "ip_origen"} & set(tabla)


def test_sin_campos_de_texto_libre(inspector: Inspector) -> None:
    """ADR-024 §3: ninguna de las dos tablas tiene `TEXT` (AC-01)."""
    for tabla in ("auditoria", "auditoria_retencion"):
        textos = [
            nombre
            for nombre, columna in columnas(inspector, tabla).items()
            if isinstance(columna["type"], sa.Text)
        ]
        assert textos == [], f"{tabla}: {textos}"


def test_indices_de_auditoria(inspector: Inspector) -> None:
    """Los tres índices de ADR-024 §3."""
    indices = {
        indice["name"]: indice["column_names"]
        for indice in inspector.get_indexes("auditoria")
    }
    assert indices["ix_auditoria_paciente_id_ocurrido_en"] == [
        "paciente_id",
        "ocurrido_en",
    ]
    assert indices["ix_auditoria_ocurrido_en"] == ["ocurrido_en"]

    retencion = [
        indice["name"] for indice in inspector.get_indexes("auditoria_retencion")
    ]
    assert retencion == ["ix_auditoria_retencion_ocurrido_en"]


@pytest.mark.parametrize(
    ("columna", "valor"),
    [
        ("accion", "documento_firmado"),
        ("actor_tipo", "robot"),
        ("entidad_afectada", "sistema"),
        ("resultado", "parcial"),
    ],
)
def test_check_rechaza_valores_fuera_de_la_lista(
    engine: Engine, columna: str, valor: str
) -> None:
    """Las listas cerradas las valida el `CHECK` (AC-01)."""
    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as connection:
            insertar(connection, **{columna: valor})


def test_check_del_motivo_de_retencion(engine: Engine) -> None:
    """`motivo` solo admite `baja_confianza` (AC-01)."""
    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "INSERT INTO auditoria_retencion (motivo) VALUES ('otro')"
                )
            )


# --- AC-03: privilegios por rol -------------------------------------------


def test_acompas_app_inserta_y_no_lee(engine: Engine) -> None:
    """Solo `INSERT` en las dos tablas y `EXECUTE` del registro (AC-03)."""
    with como(engine, "acompas_app") as connection:
        connection.execute(
            sa.text(
                "INSERT INTO auditoria (accion, actor_tipo, entidad_afectada, "
                "resultado) VALUES (:accion, :actor_tipo, :entidad_afectada, "
                ":resultado)"
            ),
            EVENTO,
        )
        connection.execute(
            sa.text(
                "INSERT INTO auditoria_retencion (motivo) VALUES ('baja_confianza')"
            )
        )
        connection.execute(
            sa.text(REGISTRAR),
            {
                **EVENTO,
                "actor_id": None,
                "paciente_id": None,
                "entidad_id": None,
                "ip_origen": None,
            },
        )

    for sentencia in (
        "SELECT count(*) FROM auditoria",
        "SELECT count(*) FROM auditoria_retencion",
        "UPDATE auditoria SET resultado = 'error'",
        "UPDATE auditoria_retencion SET motivo = 'baja_confianza'",
        "DELETE FROM auditoria",
        "DELETE FROM auditoria_retencion",
        "TRUNCATE auditoria",
    ):
        denegado(engine, "acompas_app", sentencia)
    denegado(engine, "acompas_app", "SELECT public.auditoria_purgar()")
    denegado(
        engine,
        "acompas_app",
        "SELECT public.auditoria_anonimizar(:paciente)",
        paciente=str(uuid.uuid4()),
    )


def test_audit_reader_lee_y_no_inserta(engine: Engine) -> None:
    """Solo `SELECT` en las dos tablas, sin funciones (AC-03)."""
    with como(engine, "audit_reader") as connection:
        assert (
            connection.execute(
                sa.text("SELECT count(*) FROM auditoria")
            ).scalar_one()
            == 0
        )
        assert (
            connection.execute(
                sa.text("SELECT count(*) FROM auditoria_retencion")
            ).scalar_one()
            == 0
        )

    denegado(
        engine,
        "audit_reader",
        "INSERT INTO auditoria (accion, actor_tipo, entidad_afectada, resultado) "
        "VALUES ('documento_cargado', 'paciente', 'documento', 'exito')",
    )
    denegado(engine, "audit_reader", "SELECT public.auditoria_purgar()")
    denegado(
        engine,
        "audit_reader",
        "SELECT public.auditoria_anonimizar(:paciente)",
        paciente=str(uuid.uuid4()),
    )


@pytest.mark.parametrize(
    "rol", ["audit_reader", "audit_retention", "audit_erasure"]
)
def test_solo_acompas_app_registra(engine: Engine, rol: str) -> None:
    """`EXECUTE` de `auditoria_registrar` solo para `acompas_app` (AC-06)."""
    denegado(
        engine,
        rol,
        REGISTRAR,
        **EVENTO,
        actor_id=None,
        paciente_id=None,
        entidad_id=None,
        ip_origen=None,
    )


def test_audit_retention_purga_y_no_lee(engine: Engine) -> None:
    """Solo `EXECUTE` de la purga (AC-03)."""
    with como(engine, "audit_retention") as connection:
        assert (
            connection.execute(
                sa.text("SELECT public.auditoria_purgar()")
            ).scalar_one()
            == 0
        )

    denegado(engine, "audit_retention", "SELECT count(*) FROM auditoria")
    denegado(engine, "audit_retention", "DELETE FROM auditoria")
    denegado(engine, "audit_retention", "DELETE FROM auditoria_retencion")
    denegado(
        engine,
        "audit_retention",
        "SELECT public.auditoria_anonimizar(:paciente)",
        paciente=str(uuid.uuid4()),
    )


def test_audit_erasure_anonimiza_y_no_lee(engine: Engine) -> None:
    """Solo `EXECUTE` de la anonimización (AC-03)."""
    with como(engine, "audit_erasure") as connection:
        assert (
            connection.execute(
                sa.text("SELECT public.auditoria_anonimizar(:paciente)"),
                {"paciente": str(uuid.uuid4())},
            ).scalar_one()
            == 0
        )

    denegado(engine, "audit_erasure", "SELECT count(*) FROM auditoria")
    denegado(engine, "audit_erasure", "UPDATE auditoria SET paciente_id = NULL")
    denegado(engine, "audit_erasure", "SELECT public.auditoria_purgar()")


def test_public_no_tiene_privilegios(engine: Engine) -> None:
    """Ni en las tablas ni en las funciones, comprobado en el catálogo."""
    with engine.connect() as connection:
        tablas = dict(
            connection.execute(
                sa.text(
                    "SELECT relname, relacl FROM pg_class "
                    "WHERE relnamespace = 'public'::regnamespace "
                    "AND relname IN ('auditoria', 'auditoria_retencion')"
                )
            ).all()
        )
        funciones = dict(
            connection.execute(
                sa.text(
                    "SELECT proname, proacl FROM pg_proc "
                    "WHERE pronamespace = 'public'::regnamespace "
                    "AND proname LIKE 'auditoria_%'"
                )
            ).all()
        )

    assert set(tablas) == {"auditoria", "auditoria_retencion"}
    assert set(funciones) == {
        "auditoria_registrar",
        "auditoria_purgar",
        "auditoria_anonimizar",
        "auditoria_vencimiento",
    }
    for nombre, acl in {**tablas, **funciones}.items():
        assert acl, f"{nombre} sin ACL: el `REVOKE` no se aplicó"
        publicos = [entrada for entrada in acl if entrada.startswith("=")]
        assert publicos == [], f"PUBLIC conserva privilegios en {nombre}"


def test_funciones_seguras_y_con_dueno_dedicado(engine: Engine) -> None:
    """`SECURITY DEFINER` donde toca, `search_path` fijo y `audit_owner` (P3)."""
    with engine.connect() as connection:
        filas = {
            fila[0]: fila[1:]
            for fila in connection.execute(
                sa.text(
                    "SELECT proname, prosecdef, proowner::regrole::text, proconfig "
                    "FROM pg_proc "
                    "WHERE pronamespace = 'public'::regnamespace "
                    "AND proname LIKE 'auditoria_%'"
                )
            )
        }

    definer = {"auditoria_purgar", "auditoria_anonimizar"}
    for nombre, (prosecdef, propietario, proconfig) in filas.items():
        assert propietario == "audit_owner", nombre
        assert prosecdef is (nombre in definer), nombre
        assert any(
            config.startswith("search_path=") for config in (proconfig or [])
        ), f"{nombre} no fija search_path"


def test_solo_los_roles_previstos_tienen_privilegios(engine: Engine) -> None:
    """Cada tabla concede solo lo de §8.3, ni un privilegio de más (AC-03)."""
    with engine.connect() as connection:
        tablas = dict(
            connection.execute(
                sa.text(
                    "SELECT relname, relacl FROM pg_class "
                    "WHERE relnamespace = 'public'::regnamespace "
                    "AND relname IN ('auditoria', 'auditoria_retencion')"
                )
            ).all()
        )
        funciones = connection.execute(
            sa.text(
                "SELECT proname, proacl FROM pg_proc "
                "WHERE pronamespace = 'public'::regnamespace "
                "AND proname LIKE 'auditoria_%'"
            )
        ).all()

    for acl in tablas.values():
        concesiones = {
            entrada.split("=")[0]: entrada.split("=")[1].split("/")[0]
            for entrada in acl
        }
        assert concesiones.get("acompas_app") == "a", concesiones
        assert concesiones.get("audit_reader") == "r", concesiones
        assert "audit_retention" not in concesiones, concesiones
        assert "audit_erasure" not in concesiones, concesiones
        # El dueño conserva todo, que es lo que necesita la purga.
        assert "audit_owner" in concesiones, concesiones

    permisos = {
        nombre: {
            entrada.split("=")[0]: entrada.split("=")[1].split("/")[0]
            for entrada in acl
        }
        for nombre, acl in funciones
    }
    assert permisos["auditoria_registrar"] == {
        "audit_owner": "X",
        "acompas_app": "X",
    }
    assert permisos["auditoria_purgar"] == {
        "audit_owner": "X",
        "audit_retention": "X",
    }
    assert permisos["auditoria_anonimizar"] == {
        "audit_owner": "X",
        "audit_erasure": "X",
    }
    # La auxiliar de P7 no se concede a nadie: la llaman la purga y los tests.
    assert permisos["auditoria_vencimiento"] == {"audit_owner": "X"}


# --- AC-04: purga ----------------------------------------------------------


def test_purga_borra_vencidas_y_conserva_vigentes(engine: Engine) -> None:
    """Borra lo vencido, conserva lo vigente y el día de vencimiento (AC-04)."""
    with engine.begin() as connection:
        vencida = insertar(connection, "now() - interval '7 months'")
        vigente = insertar(connection, "now() - interval '5 months'")
        frontera = insertar(
            connection,
            "((now() AT TIME ZONE 'UTC')::date - interval '6 months') "
            "AT TIME ZONE 'UTC'",
        )
        # La retención vence por su propia columna `DATE`.
        connection.execute(
            sa.text(
                "INSERT INTO auditoria_retencion (ocurrido_en, motivo) VALUES "
                "((now() AT TIME ZONE 'UTC')::date - interval '7 months', "
                "'baja_confianza')"
            )
        )
        retenida = connection.execute(
            sa.text(
                "INSERT INTO auditoria_retencion (ocurrido_en, motivo) VALUES "
                "((now() AT TIME ZONE 'UTC')::date - interval '2 months', "
                "'baja_confianza') RETURNING id"
            )
        ).scalar_one()
        hoy = connection.execute(
            sa.text("SELECT (now() AT TIME ZONE 'UTC')::date")
        ).scalar_one()
        vence_frontera = connection.execute(
            sa.text(
                "SELECT public.auditoria_vencimiento(ocurrido_en) "
                "FROM auditoria WHERE auditoria_id = :id"
            ),
            {"id": frontera},
        ).scalar_one()

        borradas = connection.execute(
            sa.text("SELECT public.auditoria_purgar()")
        ).scalar_one()

        # La frontera se conserva mientras su vencimiento no sea anterior a hoy.
        esperadas = 2 + (1 if vence_frontera < hoy else 0)
        assert borradas == esperadas

        quedan = set(
            connection.execute(
                sa.text("SELECT auditoria_id FROM auditoria")
            ).scalars()
        )
        assert quedan == {vigente, frontera} - (
            set() if vence_frontera >= hoy else {frontera}
        )
        assert vencida not in quedan

        retenidas = set(
            connection.execute(
                sa.text("SELECT id FROM auditoria_retencion")
            ).scalars()
        )
        assert retenidas == {retenida}


def test_vencimiento_sin_parametros_de_fecha(engine: Engine) -> None:
    """`auditoria_purgar` no acepta argumentos (AC-04)."""
    with pytest.raises(sa.exc.DBAPIError) as fallo:
        with engine.begin() as connection:
            connection.execute(
                sa.text("SELECT public.auditoria_purgar(:fecha)"),
                {"fecha": datetime.now()},
            )
    assert isinstance(fallo.value.orig, pg_errors.UndefinedFunction)


def test_vencimiento_ajuste_de_fin_de_mes(engine: Engine) -> None:
    """31 de agosto → 28 o 29 de febrero (AC-04; ADR-024 §8)."""
    casos = {
        date(2023, 8, 31): date(2024, 2, 29),
        date(2024, 8, 31): date(2025, 2, 28),
        date(2025, 8, 31): date(2026, 2, 28),
        date(2026, 1, 14): date(2026, 7, 14),
    }
    with engine.connect() as connection:
        for ocurrido, vencimiento in casos.items():
            calculado = connection.execute(
                sa.text(
                    "SELECT public.auditoria_vencimiento("
                    "CAST(:ocurrido AS timestamptz))"
                ),
                {"ocurrido": datetime.combine(ocurrido, time(12), timezone.utc)},
            ).scalar_one()
            assert calculado == vencimiento, ocurrido


def test_el_28_de_febrero_esta_vencido_el_31_de_agosto(engine: Engine) -> None:
    """La resta directa de seis meses a hoy dejaría viva esta fila (AC-04)."""
    with engine.connect() as connection:
        vencimiento = connection.execute(
            sa.text(
                "SELECT public.auditoria_vencimiento("
                "CAST('2025-02-28T12:00:00Z' AS timestamptz))"
            )
        ).scalar_one()
    assert vencimiento == date(2025, 8, 28)
    assert vencimiento < date(2025, 8, 31)


# --- AC-05: anonimización --------------------------------------------------


def test_anonimizacion_anula_las_tres_columnas_y_la_ip(engine: Engine) -> None:
    """Anula el UUID donde aparezca y no toca a los demás (AC-05)."""
    paciente = uuid.uuid4()
    ajeno = uuid.uuid4()
    with engine.begin() as connection:
        crear_paciente(connection, paciente)
        crear_paciente(connection, ajeno)
        insertar(
            connection,
            paciente_id=paciente,
            actor_id=paciente,
            ip_origen="203.0.113.7",
        )
        insertar(
            connection,
            actor_id=paciente,
            entidad_id=paciente,
            ip_origen="203.0.113.8",
        )
        insertar(connection, entidad_id=paciente, ip_origen="203.0.113.9")
        insertar(
            connection,
            paciente_id=ajeno,
            actor_id=ajeno,
            entidad_id=ajeno,
            ip_origen="198.51.100.4",
        )
        antes = connection.execute(
            sa.text("SELECT count(*) FROM auditoria")
        ).scalar_one()

        actualizadas = connection.execute(
            sa.text("SELECT public.auditoria_anonimizar(:paciente)"),
            {"paciente": paciente},
        ).scalar_one()

        despues = connection.execute(
            sa.text("SELECT count(*) FROM auditoria")
        ).scalar_one()
        anuladas = connection.execute(
            sa.text(
                "SELECT paciente_id, actor_id, entidad_id, ip_origen "
                "FROM auditoria WHERE paciente_id = :ajeno"
            ),
            {"ajeno": ajeno},
        ).all()
        restos = connection.execute(
            sa.text(
                "SELECT count(*) FROM auditoria "
                "WHERE paciente_id = :paciente OR actor_id = :paciente "
                "OR entidad_id = :paciente OR ip_origen IN "
                "('203.0.113.7', '203.0.113.8', '203.0.113.9')"
            ),
            {"paciente": paciente},
        ).scalar_one()

    assert actualizadas == 3
    assert despues == antes, "la anonimización no borra filas"
    assert restos == 0
    assert anuladas == [(ajeno, ajeno, ajeno, "198.51.100.4")]


def test_anonimizacion_incluye_el_evento_final(engine: Engine) -> None:
    """También la fila del evento final, que lleva `paciente_id`."""
    paciente = uuid.uuid4()
    with engine.begin() as connection:
        crear_paciente(connection, paciente)
        final = insertar(
            connection,
            accion="cuenta_borrada",
            paciente_id=paciente,
            ip_origen="203.0.113.10",
        )
        connection.execute(
            sa.text("SELECT public.auditoria_anonimizar(:paciente)"),
            {"paciente": paciente},
        )
        fila = connection.execute(
            sa.text(
                "SELECT accion, paciente_id, actor_id, entidad_id, ip_origen "
                "FROM auditoria WHERE auditoria_id = :id"
            ),
            {"id": final},
        ).one()
    assert fila == ("cuenta_borrada", None, None, None, None)


# --- AC-06: registro -------------------------------------------------------


def test_registrar_escribe_y_devuelve_el_identificador(engine: Engine) -> None:
    """El evento queda con `ocurrido_en` por defecto (AC-06)."""
    paciente = uuid.uuid4()
    with engine.begin() as connection:
        crear_paciente(connection, paciente)
        auditoria_id = connection.execute(
            sa.text(REGISTRAR),
            {
                **EVENTO,
                "actor_id": paciente,
                "paciente_id": paciente,
                "entidad_id": uuid.uuid4(),
                "ip_origen": "203.0.113.11",
            },
        ).scalar_one()
        fila = connection.execute(
            sa.text(
                "SELECT accion, actor_tipo, actor_id, paciente_id, "
                "entidad_afectada, resultado, ocurrido_en "
                "FROM auditoria WHERE auditoria_id = :id"
            ),
            {"id": auditoria_id},
        ).one()

    assert isinstance(auditoria_id, uuid.UUID)
    assert fila.accion == "documento_cargado"
    assert fila.actor_tipo == "paciente"
    assert fila.actor_id == paciente
    assert fila.paciente_id == paciente
    assert fila.entidad_afectada == "documento"
    assert fila.resultado == "exito"
    assert fila.ocurrido_en is not None


def test_registrar_exige_el_resultado(engine: Engine) -> None:
    """Sin `p_resultado` la llamada no resuelve: nadie registra un éxito (P4)."""
    with pytest.raises(sa.exc.DBAPIError) as fallo:
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "SELECT public.auditoria_registrar("
                    "'documento_cargado', 'paciente', NULL, NULL, "
                    "'documento', NULL, NULL)"
                )
            )
    assert isinstance(fallo.value.orig, pg_errors.UndefinedFunction)


def test_registrar_rechaza_valores_fuera_de_la_lista(engine: Engine) -> None:
    """La función valida la lista cerrada además del `CHECK` (AC-06)."""
    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                sa.text(REGISTRAR),
                {
                    **EVENTO,
                    "accion": "documento_firmado",
                    "actor_id": None,
                    "paciente_id": None,
                    "entidad_id": None,
                    "ip_origen": None,
                },
            )


def test_sin_transaccion_no_queda_evento(engine: Engine) -> None:
    """El evento vive en la transacción de la operación (AC-06; ADR-024 §5)."""
    with engine.connect() as connection:
        transaccion = connection.begin()
        connection.execute(
            sa.text(REGISTRAR),
            {
                **EVENTO,
                "actor_id": None,
                "paciente_id": None,
                "entidad_id": None,
                "ip_origen": None,
            },
        )
        transaccion.rollback()

    with engine.connect() as connection:
        assert (
            connection.execute(
                sa.text("SELECT count(*) FROM auditoria")
            ).scalar_one()
            == 0
        )


# --- AC-09: roles fuera de la migración -----------------------------------


def test_los_roles_son_idempotentes_y_el_dueno_no_entra(
    engine: Engine,
) -> None:
    """El script se puede ejecutar dos veces y `audit_owner` no tiene `LOGIN`."""
    ensure_audit_roles(engine)
    ensure_audit_roles(engine)

    with engine.connect() as connection:
        filas = dict(
            connection.execute(
                sa.text(
                    "SELECT rolname, rolcanlogin FROM pg_roles "
                    "WHERE rolname = ANY(:roles)"
                ),
                {"roles": list(ROLES)},
            ).all()
        )
    assert set(filas) == set(ROLES)
    assert filas["audit_owner"] is False


def test_la_migracion_no_crea_roles(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`pg_roles` no cambia al migrar (AC-09)."""
    engine = sa.create_engine(database_url)
    try:
        ensure_audit_roles(engine)
        with engine.connect() as connection:
            antes = set(
                connection.execute(sa.text("SELECT rolname FROM pg_roles")).scalars()
            )
        monkeypatch.setenv("DATABASE_URL", database_url)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")
        with engine.connect() as connection:
            despues = set(
                connection.execute(sa.text("SELECT rolname FROM pg_roles")).scalars()
            )
    finally:
        engine.dispose()

    assert despues == antes
