"""Siembra de la demo y alta sintética (ACO-044: P7, §8.6, AC-09).

Base propia migrada por test, como la fixture de ACO-038; se salta sin
`DATABASE_URL`. La anonimización se sustituye por un doble sin modelo: valida
salvo que se le diga lo contrario. Sin red ni modelos.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

from app.db.audit_roles import ensure_audit_roles
from app.db.session import dispose_engine
from app.services.anonymization.models import (
    REASON_LOW_CONFIDENCE,
    AnonymizationResult,
    AnonymizationStatus,
)
from app.services.anonymization.service import DetailedAnonymization
from tests.synthetic_data import load_document
from tests.synthetic_data.seed_demo import (
    SEED_DOCUMENTS,
    AltaSinteticaError,
    BaseNoLocalError,
    ValidacionSiembraError,
    alta_sintetica,
    comprobar_base_local,
    comprobar_ficheros,
    main,
    sembrar,
)

BACKEND = Path(__file__).resolve().parents[2]
ANONYMIZED = "Texto anonimizado de prueba de [PACIENTE]."


class FakeAnonymization:
    """Doble de `AnonymizationService` para el alta: no carga el modelo."""

    def __init__(self, retained: frozenset[str] = frozenset()):
        self.retained = retained
        self.calls = 0

    def anonymize_detailed(self, text: str) -> DetailedAnonymization:
        self.calls += 1
        if text in self.retained:
            return DetailedAnonymization(
                result=AnonymizationResult(
                    status=AnonymizationStatus.RETENIDO,
                    confidence=0.2951,
                    reason=REASON_LOW_CONFIDENCE,
                )
            )
        return DetailedAnonymization(
            result=AnonymizationResult(
                status=AnonymizationStatus.VALIDADO,
                confidence=0.99,
                anonymized_text=f"{ANONYMIZED} {self.calls}",
            )
        )


@pytest.fixture
def migrated(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    base_url = os.environ.get("DATABASE_URL", "").strip()
    if not base_url:
        pytest.skip("DATABASE_URL no está definida: la siembra necesita PostgreSQL")
    base = sa.engine.make_url(base_url)
    name = f"acompas_seed_{uuid.uuid4().hex[:12]}"
    admin = sa.create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(sa.text(f'CREATE DATABASE "{name}" TEMPLATE template0'))
        url = base.set(database=name).render_as_string(hide_password=False)
        monkeypatch.setenv("DATABASE_URL", url)
        engine = sa.create_engine(url)
        try:
            ensure_audit_roles(engine)
        finally:
            engine.dispose()
        command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
        dispose_engine()
        yield url
    finally:
        dispose_engine()
        with admin.connect() as connection:
            connection.execute(sa.text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


def documentos(url: str, paciente_id: uuid.UUID) -> list[dict]:
    engine = sa.create_engine(url)
    try:
        with engine.connect() as connection:
            filas = connection.execute(
                sa.text(
                    "SELECT documento_id, nombre, estado_anon, validado_en "
                    "FROM documento WHERE paciente_id = :id ORDER BY creado_en"
                ),
                {"id": paciente_id},
            ).mappings().all()
    finally:
        engine.dispose()
    return [dict(fila) for fila in filas]


def test_la_siembra_son_dos_documentos_sin_la_analitica() -> None:
    # P7: la anonimización retiene analitica_01.txt (ACO-023 P2 y §8.7).
    assert SEED_DOCUMENTS == ("informe_patologia_01.txt", "carta_oncologia_01.txt")


def test_siembra_deja_dos_validados_con_nombre_generico(migrated: str) -> None:
    paciente = uuid.uuid4()

    altas = sembrar(paciente, FakeAnonymization())

    assert [alta.fichero for alta in altas] == list(SEED_DOCUMENTS)
    assert all(alta.creado and alta.estado == "validado" for alta in altas)
    filas = documentos(migrated, paciente)
    assert len(filas) == 2
    for fila in filas:
        assert fila["estado_anon"] == "validado"
        assert fila["validado_en"] is not None
        assert fila["nombre"].startswith("Documento · ")
        # Nunca el nombre del fichero original (ADR-012).
        assert ".txt" not in fila["nombre"]


def test_siembra_es_idempotente(migrated: str) -> None:
    paciente = uuid.uuid4()
    servicio = FakeAnonymization()
    primera = sembrar(paciente, servicio)

    segunda = sembrar(paciente, servicio)

    assert servicio.calls == 2
    assert [alta.creado for alta in segunda] == [False, False]
    assert [alta.documento_id for alta in segunda] == [alta.documento_id for alta in primera]
    assert [alta.estado for alta in segunda] == ["validado", "validado"]
    assert len(documentos(migrated, paciente)) == 2


def test_documento_pendiente_existente_se_salta_sin_validarlo(migrated: str) -> None:
    """Uno pendiente puede venir de la interfaz: su revisión es de ACO-036."""
    from app.services.documents.service import guardar_texto_documento

    paciente = uuid.uuid4()
    fichero = SEED_DOCUMENTS[0]
    # Como lo dejaría la subida de un .txt desde la interfaz (#265), sin confirmar.
    pendiente = guardar_texto_documento(
        texto=load_document(fichero),
        paciente_id=paciente,
        servicio_anonimizacion=FakeAnonymization(),
        ip_origen=None,
    )

    altas = sembrar(paciente, FakeAnonymization())

    assert altas[0].documento_id == pendiente
    assert (altas[0].creado, altas[0].estado) == (False, "pendiente")
    assert (altas[1].creado, altas[1].estado) == (True, "validado")
    estados = {fila["documento_id"]: fila["estado_anon"] for fila in documentos(migrated, paciente)}
    assert estados[pendiente] == "pendiente"


def test_documento_retenido_falla_sin_dejar_nada(migrated: str) -> None:
    paciente = uuid.uuid4()
    texto = load_document("analitica_01.txt")

    with pytest.raises(AltaSinteticaError) as excinfo:
        alta_sintetica(paciente, "analitica_01.txt", texto, FakeAnonymization(frozenset({texto})))

    assert excinfo.value.resultado.status is AnonymizationStatus.RETENIDO
    assert texto not in str(excinfo.value)
    assert documentos(migrated, paciente) == []


@pytest.mark.parametrize(
    "fichero",
    [
        "analitica_01.txt",
        "otro.txt",
        "../synthetic_data/documents/carta_oncologia_01.txt",
        "documents/carta_oncologia_01.txt",
        "/etc/passwd",
        "",
    ],
)
def test_rechaza_rutas_y_ficheros_fuera_de_la_lista(fichero: str) -> None:
    with pytest.raises(ValueError):
        comprobar_ficheros([fichero])


def test_sembrar_rechaza_ficheros_antes_de_escribir(monkeypatch: pytest.MonkeyPatch) -> None:
    servicio = FakeAnonymization()
    # Sin base: si llegara a escribir, fallaría por otro motivo.
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/no_existe")

    with pytest.raises(ValueError):
        sembrar(uuid.uuid4(), servicio, ["analitica_01.txt"])

    assert servicio.calls == 0


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://acompas:x@postgres:5432/acompas",
        "postgresql+psycopg://acompas:x@localhost:5438/acompas",
        "postgresql+psycopg://acompas:x@127.0.0.1:5438/acompas",
    ],
)
def test_admite_la_base_local(url: str) -> None:
    comprobar_base_local(url)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://acompas:x@db.example.com:5432/acompas",
        "postgresql+psycopg://acompas:x@10.0.0.5:5432/acompas",
        "postgresql+psycopg://acompas:x@postgres.example.com:5432/acompas",
        "postgresql+psycopg://acompas:x@/acompas",
        "no es una url",
    ],
)
def test_rechaza_otra_base(url: str) -> None:
    with pytest.raises(BaseNoLocalError):
        comprobar_base_local(url)


def test_main_se_niega_con_otra_base_sin_cargar_el_modelo(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.example.com:5432/acompas")
    servicio = FakeAnonymization()

    codigo = main(["--paciente", str(uuid.uuid4())], servicio_anonimizacion=servicio)

    assert codigo == 2
    assert servicio.calls == 0
    assert "base local" in capsys.readouterr().err


def test_main_siembra_e_informa_sin_texto(
    migrated: str, capsys: pytest.CaptureFixture[str]
) -> None:
    paciente = uuid.uuid4()

    assert main(["--paciente", str(paciente)], servicio_anonimizacion=FakeAnonymization()) == 0
    assert main(["--paciente", str(paciente)], servicio_anonimizacion=FakeAnonymization()) == 0

    salida = capsys.readouterr().out
    assert salida.count("creado · estado validado") == 2
    assert salida.count("ya existía, se salta · estado validado") == 2
    for fichero in SEED_DOCUMENTS:
        for linea in load_document(fichero).splitlines():
            if len(linea.strip()) >= 20:
                assert linea.strip() not in salida
    assert ANONYMIZED not in salida


def test_marcar_validado_falla_si_el_documento_no_esta_pendiente(migrated: str) -> None:
    from tests.synthetic_data import seed_demo

    with pytest.raises(ValidacionSiembraError):
        seed_demo._marcar_validado(uuid.uuid4())
    assert issubclass(ValidacionSiembraError, RuntimeError)


def test_main_informa_si_no_puede_validar_sin_traza(
    migrated: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.synthetic_data import seed_demo

    def falla(documento_id):
        raise ValidacionSiembraError("el documento recién creado no está pendiente")

    monkeypatch.setattr(seed_demo, "_marcar_validado", falla)
    paciente = uuid.uuid4()

    codigo = main(["--paciente", str(paciente)], servicio_anonimizacion=FakeAnonymization())

    assert codigo == 1
    err = capsys.readouterr().err
    assert "no se ha podido dejar validado" in err
    assert "revisión del Nivel 3 (ACO-036)" in err
    assert "recrea el entorno local y vuelve a sembrar" in err
    assert "Traceback" not in err
    # El alta va en otra transacción: el documento queda pendiente.
    assert [fila["estado_anon"] for fila in documentos(migrated, paciente)] == ["pendiente"]


def test_main_explica_el_pendiente_que_se_salta(
    migrated: str, capsys: pytest.CaptureFixture[str]
) -> None:
    from app.services.documents.service import guardar_texto_documento

    paciente = uuid.uuid4()
    pendiente = guardar_texto_documento(
        texto=load_document(SEED_DOCUMENTS[0]),
        paciente_id=paciente,
        servicio_anonimizacion=FakeAnonymization(),
        ip_origen=None,
    )

    assert main(["--paciente", str(paciente)], servicio_anonimizacion=FakeAnonymization()) == 0

    salida = capsys.readouterr().out
    [linea] = [l for l in salida.splitlines() if l.startswith(SEED_DOCUMENTS[0])]
    assert "ya existía, se salta · estado pendiente" in linea
    assert "no se valida: confírmalo en la revisión del Nivel 3 (ACO-036)" in linea
    assert "recrea el entorno local y vuelve a sembrar" in linea
    estados = {fila["documento_id"]: fila["estado_anon"] for fila in documentos(migrated, paciente)}
    assert estados[pendiente] == "pendiente"
