"""Alta sintética y siembra de la demo (ACO-044: P6, P7 y §8.6).

`alta_sintetica()` da de alta un documento sintético con el alta de texto de
ACO-036 (`guardar_texto_documento`, la de `POST /api/documents/text`, #265) y
marca `validado` el documento que acaba de crear, como hace en la interfaz la
confirmación del Nivel 3. La usan el ejecutor de ACO-052 y la siembra.

La siembra es un atajo de la demo: deja, para el paciente indicado, dos
documentos de ACO-051 validados en la base local de Docker Compose, sin pasar
por la subida ni por la revisión del Nivel 3:

    docker compose exec backend python -m tests.synthetic_data.seed_demo --paciente <uuid>

`analitica_01.txt` queda fuera: la anonimización la retiene (confianza 0,2951;
ACO-023 P2 y §8.7; ACO-052 P4) y la siembra no valida nada que la
anonimización no haya validado. Si un documento ya existe para el paciente, en
cualquier estado, se salta y se informa de su estado: la siembra no valida un
documento que no ha creado ella, porque uno `pendiente` puede venir de la
interfaz y su revisión es de ACO-036.

Nunca imprime ni registra el texto de los documentos (ADR-008; R-04).
"""

from __future__ import annotations

import argparse
import sys
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy import select

from app.db.config import database_url
from app.db.models.documents import Documento
from app.db.session import session_scope
from app.services.anonymization.models import AnonymizationResult
from app.services.documents import (
    DocumentoDuplicadoError,
    LimiteDocumentosError,
    PacienteInactivoError,
)
from app.services.documents.service import guardar_texto_documento, hash_ficha
from tests.synthetic_data import load_document

# Los dos documentos de ACO-051 que la anonimización valida (P7).
SEED_DOCUMENTS = ("informe_patologia_01.txt", "carta_oncologia_01.txt")

# Hosts de la base local: el servicio de Docker Compose y el puerto publicado.
LOCAL_HOSTS = frozenset({"postgres", "localhost", "127.0.0.1"})


class AltaSinteticaError(Exception):
    """La anonimización no ha validado el documento. Solo lleva el estado."""

    def __init__(self, fichero: str, resultado: AnonymizationResult):
        super().__init__(f"{fichero}: {resultado.status.value}")
        self.fichero = fichero
        self.resultado = resultado


class ValidacionSiembraError(RuntimeError):
    """El documento recién creado no se ha podido dejar `validado`.

    El alta y la validación van en transacciones distintas: el documento queda
    guardado en `pendiente`.
    """


# Qué hacer con un documento sembrado que se ha quedado en `pendiente`.
SALIDA_PENDIENTE = (
    "confírmalo en la revisión del Nivel 3 (ACO-036) "
    "o recrea el entorno local y vuelve a sembrar"
)


class BaseNoLocalError(Exception):
    """`DATABASE_URL` no apunta a la base local de Docker Compose."""


@dataclass(frozen=True)
class AltaSintetica:
    fichero: str
    documento_id: uuid.UUID
    estado: str
    # True si lo ha creado esta llamada; False si ya existía y se ha saltado.
    creado: bool


def _existente(paciente_id: uuid.UUID, hash_fichero: str) -> tuple[uuid.UUID, str] | None:
    with session_scope() as session:
        fila = session.execute(
            select(Documento.documento_id, Documento.estado_anon).where(
                Documento.paciente_id == paciente_id,
                Documento.hash_fichero == hash_fichero,
            )
        ).first()
    return None if fila is None else (fila.documento_id, fila.estado_anon)


def _marcar_validado(documento_id: uuid.UUID) -> None:
    """Hace lo que hará la confirmación de ACO-036, solo sobre lo recién creado."""
    with session_scope() as session:
        filas = session.execute(
            sa.update(Documento)
            .where(
                Documento.documento_id == documento_id,
                Documento.estado_anon == "pendiente",
            )
            .values(
                estado_anon="validado",
                validado_en=datetime.now(UTC).replace(tzinfo=None),
            )
        ).rowcount
    if filas != 1:
        raise ValidacionSiembraError("el documento recién creado no está pendiente")


def alta_sintetica(
    paciente_id: uuid.UUID, fichero: str, texto: str, servicio_anonimizacion
) -> AltaSintetica:
    """Da de alta un documento sintético y lo deja `validado` (§8.6).

    Si el paciente ya tiene ese documento (mismo `hash_fichero`), no lo toca y
    devuelve su estado. Si la anonimización no lo valida, lanza
    `AltaSinteticaError` y no queda nada guardado.
    """
    # El mismo hash que calcula el alta de texto (#265).
    existente = _existente(paciente_id, hash_ficha(texto.encode("utf-8")))
    if existente is not None:
        documento_id, estado = existente
        return AltaSintetica(fichero, documento_id, estado, creado=False)

    resultado = guardar_texto_documento(
        texto=texto,
        paciente_id=paciente_id,
        servicio_anonimizacion=servicio_anonimizacion,
        ip_origen=None,
    )
    if not isinstance(resultado, uuid.UUID):
        raise AltaSinteticaError(fichero, resultado)
    _marcar_validado(resultado)
    return AltaSintetica(fichero, resultado, "validado", creado=True)


def comprobar_base_local(url: str) -> None:
    """Se niega a escribir si el host no es el de la base local (P7)."""
    try:
        host = sa.engine.make_url(url).host
    except Exception:
        raise BaseNoLocalError("DATABASE_URL no es una URL válida") from None
    if host not in LOCAL_HOSTS:
        raise BaseNoLocalError(
            "DATABASE_URL no apunta a la base local de Docker Compose "
            f"(host admitido: {', '.join(sorted(LOCAL_HOSTS))})"
        )


def comprobar_ficheros(ficheros: tuple[str, ...] | list[str]) -> None:
    """Solo los documentos de la siembra, por nombre y sin rutas (P7)."""
    for fichero in ficheros:
        if not fichero or Path(fichero).name != fichero:
            raise ValueError(f"no se admiten rutas: {fichero!r}")
        if fichero not in SEED_DOCUMENTS:
            raise ValueError(f"documento no admitido en la siembra: {fichero!r}")


def sembrar(
    paciente_id: uuid.UUID,
    servicio_anonimizacion,
    ficheros: tuple[str, ...] | list[str] = SEED_DOCUMENTS,
) -> list[AltaSintetica]:
    """Comprueba las guardas antes de escribir y da de alta cada documento."""
    comprobar_ficheros(ficheros)
    comprobar_base_local(database_url())
    return [
        alta_sintetica(paciente_id, fichero, load_document(fichero), servicio_anonimizacion)
        for fichero in ficheros
    ]


def main(argv: list[str] | None = None, servicio_anonimizacion=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tests.synthetic_data.seed_demo",
        description="Deja validados, en la base local, los documentos sintéticos de la demo.",
    )
    parser.add_argument(
        "--paciente",
        required=True,
        type=uuid.UUID,
        help="UUID de Keycloak del usuario de la demo",
    )
    args = parser.parse_args(argv)

    try:
        # Las guardas van antes de cargar el modelo de anonimización.
        comprobar_ficheros(SEED_DOCUMENTS)
        comprobar_base_local(database_url())
    except (BaseNoLocalError, ValueError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if servicio_anonimizacion is None:
        from app.services.anonymization import AnonymizationService

        servicio_anonimizacion = AnonymizationService()

    try:
        altas = sembrar(args.paciente, servicio_anonimizacion)
    except AltaSinteticaError as error:
        print(f"error: la anonimización no valida {error}", file=sys.stderr)
        return 1
    except LimiteDocumentosError:
        print("error: el paciente ya tiene tres documentos", file=sys.stderr)
        return 1
    except PacienteInactivoError:
        print("error: el paciente está inactivo", file=sys.stderr)
        return 1
    except DocumentoDuplicadoError:
        print("error: alta simultánea del mismo documento; repite la siembra", file=sys.stderr)
        return 1
    except ValidacionSiembraError:
        print(
            "error: un documento se ha dado de alta pero no se ha podido dejar "
            f"validado; queda en pendiente: {SALIDA_PENDIENTE}",
            file=sys.stderr,
        )
        return 1

    for alta in altas:
        accion = "creado" if alta.creado else "ya existía, se salta"
        linea = f"{alta.fichero}: {accion} · estado {alta.estado} · documento {alta.documento_id}"
        if not alta.creado and alta.estado == "pendiente":
            # Puede venir de la interfaz o de un intento anterior cuya
            # validación falló: la siembra no valida lo que no ha creado.
            linea += f" · no se valida: {SALIDA_PENDIENTE}"
        print(linea)
    return 0


if __name__ == "__main__":
    sys.exit(main())
