"""Alta, límite, duplicado y lectura del documento anonimizado (ACO-043)."""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from app.db.models.documents import (
    Documento,
    EtiquetaAnonimizacion,
    TipoEtiqueta,
)
from app.db.session import session_scope
from app.services.anonymization.models import (
    AnonymizationResult,
    AnonymizationStatus,
)

from .catalog import ETIQUETA_POR_ENTIDAD, PERSON_ENTIDADES

# Valor fijo de ADR-033 §10: no se lee de ninguna variable de entorno.
MAX_DOCUMENTOS = 3
ETIQUETA_MARCA = "[MARCA_USUARIO]"
TIPO_ENTIDAD_MARCA = "MARCA_USUARIO"

CONSTRAINT_DUPLICADO = "uq_documento_paciente_id"

logger = logging.getLogger("app.services.documents")

# Nombre legible del documento (ACO-044 P3 y §8.4).
TIPO_POR_DEFECTO = "Documento"
ZONA_NOMBRE = ZoneInfo("Europe/Madrid")
MESES = (
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
)


class DocumentoDuplicadoError(Exception):
    """El paciente ya tiene un documento con el mismo `hash_fichero`."""


class LimiteDocumentosError(Exception):
    """El paciente ya ocupa las tres plazas de documento."""


class PacienteInactivoError(Exception):
    """La fila `PACIENTE` existe con `activo = false`."""


class _NoGuardar(Exception):
    """Señal interna para deshacer la transacción y devolver el resultado."""

    def __init__(self, resultado: AnonymizationResult):
        super().__init__("documento no guardado")
        self.resultado = resultado


def hash_ficha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def nombre_generico(tipo: str | None, creado_en_utc: datetime) -> str:
    """«<tipo> · <d> <mes> <aaaa>» con la fecha de carga en hora de Madrid.

    Una fecha sin zona se toma como UTC, que es como la guarda el alta.
    """
    if creado_en_utc.tzinfo is None:
        creado_en_utc = creado_en_utc.replace(tzinfo=UTC)
    local = creado_en_utc.astimezone(ZONA_NOMBRE)
    return f"{tipo or TIPO_POR_DEFECTO} · {local.day} {MESES[local.month - 1]} {local.year}"


def _uuid(valor: uuid.UUID) -> str:
    return str(valor)


def _constraint_name(error: IntegrityError) -> str | None:
    diag = getattr(error.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def _asegurar_paciente_bloqueado(
    session, paciente_id: uuid.UUID, ahora: datetime
) -> None:
    """Crea la fila si falta y la bloquea; rechaza si está inactiva."""
    session.execute(
        text(
            "INSERT INTO paciente (paciente_id, creado_en, activo) "
            "VALUES (CAST(:paciente_id AS uuid), :creado_en, true) "
            "ON CONFLICT (paciente_id) DO NOTHING"
        ),
        {"paciente_id": _uuid(paciente_id), "creado_en": ahora},
    )
    activo = session.execute(
        text(
            "SELECT activo FROM paciente "
            "WHERE paciente_id = CAST(:paciente_id AS uuid) FOR UPDATE"
        ),
        {"paciente_id": _uuid(paciente_id)},
    ).scalar_one()
    if not activo:
        raise PacienteInactivoError


def _catalogo(session) -> dict[str, uuid.UUID]:
    return {
        etiqueta: tipo_etiqueta_id
        for etiqueta, tipo_etiqueta_id in session.execute(
            select(TipoEtiqueta.etiqueta, TipoEtiqueta.tipo_etiqueta_id)
        ).all()
    }


def _registrar_auditoria(
    session,
    *,
    paciente_id: uuid.UUID,
    documento_id: uuid.UUID,
    ip_origen: str | None,
) -> None:
    session.execute(
        text(
            "SELECT public.auditoria_registrar("
            "CAST(:accion AS text), CAST(:actor_tipo AS text), "
            "CAST(:actor_id AS uuid), CAST(:paciente_id AS uuid), "
            "CAST(:entidad_afectada AS text), CAST(:entidad_id AS uuid), "
            "CAST(:ip_origen AS varchar), CAST(:resultado AS text))"
        ),
        {
            "accion": "documento_cargado",
            "actor_tipo": "paciente",
            "actor_id": _uuid(paciente_id),
            "paciente_id": _uuid(paciente_id),
            "entidad_afectada": "documento",
            "entidad_id": _uuid(documento_id),
            "ip_origen": ip_origen,
            "resultado": "exito",
        },
    ).scalar_one()


def guardar_documento(
    *,
    data: bytes,
    paciente_id: uuid.UUID,
    extractor,
    servicio_anonimizacion,
    ip_origen: str | None,
) -> uuid.UUID | AnonymizationResult:
    """Alta transaccional de un fichero: UUID o resultado no guardado."""
    return _guardar(
        hash_fichero=hash_ficha(data),
        data=data,
        texto_previo=None,
        paciente_id=paciente_id,
        extractor=extractor,
        servicio_anonimizacion=servicio_anonimizacion,
        ip_origen=ip_origen,
    )


def guardar_texto_documento(
    *,
    texto: str,
    paciente_id: uuid.UUID,
    servicio_anonimizacion,
    ip_origen: str | None,
) -> uuid.UUID | AnonymizationResult:
    """Alta transaccional de un `.txt` ya leído y validado en el cliente."""
    return _guardar(
        hash_fichero=hash_ficha(texto.encode("utf-8")),
        data=None,
        texto_previo=texto,
        paciente_id=paciente_id,
        extractor=None,
        servicio_anonimizacion=servicio_anonimizacion,
        ip_origen=ip_origen,
    )


def _guardar(
    *,
    hash_fichero: str,
    data: bytes | None,
    texto_previo: str | None,
    paciente_id: uuid.UUID,
    extractor,
    servicio_anonimizacion,
    ip_origen: str | None,
) -> uuid.UUID | AnonymizationResult:
    """Alta transaccional: devuelve el UUID o el resultado no guardado.

    El duplicado y el límite se comprueban con la fila `PACIENTE` bloqueada
    (ACO-043 P5 y §8.3). Cualquier rechazo deshace la transacción entera.
    """
    ahora = datetime.now(UTC).replace(tzinfo=None)

    try:
        with session_scope() as session:
            _asegurar_paciente_bloqueado(session, paciente_id, ahora)

            duplicado = session.scalar(
                select(Documento.documento_id)
                .where(
                    Documento.paciente_id == paciente_id,
                    Documento.hash_fichero == hash_fichero,
                )
                .limit(1)
            )
            if duplicado is not None:
                raise DocumentoDuplicadoError

            total = session.scalar(
                select(func.count())
                .select_from(Documento)
                .where(Documento.paciente_id == paciente_id)
            )
            if total >= MAX_DOCUMENTOS:
                raise LimiteDocumentosError

            if texto_previo is None:
                extraido = extractor.extract(data)
                if extraido.reason is not None:
                    raise _NoGuardar(
                        AnonymizationResult(
                            status=AnonymizationStatus.ILEGIBLE,
                            reason=extraido.reason,
                        )
                    )
                texto_extraido = extraido.text
            else:
                texto_extraido = texto_previo

            detallado = servicio_anonimizacion.anonymize_detailed(texto_extraido)
            resultado = detallado.result
            if resultado.status is not AnonymizationStatus.VALIDADO:
                raise _NoGuardar(resultado)

            texto_canonico = resultado.anonymized_text or ""
            documento_id = uuid.uuid4()
            documento = Documento(
                documento_id=documento_id,
                paciente_id=paciente_id,
                tipo_doc_id=None,
                nombre=nombre_generico(None, ahora),
                texto_anonimizado=texto_canonico,
                hash_fichero=hash_fichero,
                estado_anon="pendiente",
                confianza_automatica=(
                    Decimal(str(resultado.confidence))
                    if resultado.confidence is not None
                    else None
                ),
                validado_en=None,
                creado_en=ahora,
                hash_texto_anonimizado=hash_texto(texto_canonico),
                posiciones_validas=True,
            )
            try:
                session.add(documento)
                session.flush()
            except IntegrityError as error:
                if _constraint_name(error) == CONSTRAINT_DUPLICADO:
                    raise DocumentoDuplicadoError from None
                raise

            catalogo = _catalogo(session)
            etiquetas = []
            for mencion in detallado.etiquetas:
                etiqueta_catalogo = ETIQUETA_POR_ENTIDAD[mencion.tipo_entidad]
                tipo_etiqueta_id = catalogo.get(etiqueta_catalogo)
                if tipo_etiqueta_id is None:
                    raise RuntimeError("catálogo de etiquetas incompleto")
                etiquetas.append(
                    EtiquetaAnonimizacion(
                        etiqueta_id=uuid.uuid4(),
                        documento_id=documento_id,
                        tipo_etiqueta_id=tipo_etiqueta_id,
                        numero=mencion.numero,
                        tipo_entidad=mencion.tipo_entidad,
                        fuente="presidio",
                        confirmada=True,
                        posicion_inicio=mencion.posicion_inicio,
                        posicion_fin=mencion.posicion_fin,
                    )
                )
            if etiquetas:
                session.add_all(etiquetas)
                session.flush()

            _registrar_auditoria(
                session,
                paciente_id=paciente_id,
                documento_id=documento_id,
                ip_origen=ip_origen,
            )
            return documento_id
    except _NoGuardar as sin_guardar:
        return sin_guardar.resultado


def cargar_documentos_validados(paciente_id: uuid.UUID) -> list[tuple[str, str]]:
    """Pares (nombre, texto) de los documentos `validado` del paciente.

    Como máximo tres, en orden de `creado_en` y después `documento_id`. El
    filtro por paciente, estado y `posiciones_validas` va en SQL, y solo se
    piden las columnas que usa la conversación (ACO-044 §8.2).

    Un documento cuyo hash no coincide (ACO-036) se deja fuera sin invalidarlo:
    la conversación es de solo lectura. El aviso no lleva datos del paciente ni
    del documento, solo cuántos se han excluido.
    """
    with session_scope() as session:
        filas = session.execute(
            select(
                Documento.nombre,
                Documento.texto_anonimizado,
                Documento.hash_texto_anonimizado,
            )
            .where(
                Documento.paciente_id == paciente_id,
                Documento.estado_anon == "validado",
                Documento.posiciones_validas.is_(True),
            )
            .order_by(Documento.creado_en, Documento.documento_id)
            .limit(MAX_DOCUMENTOS)
        ).all()
    utilizables = [fila for fila in filas if hash_coincide(fila)]
    excluidos = len(filas) - len(utilizables)
    if excluidos:
        logger.warning(
            "Conversación: %d documento(s) excluido(s) por hash no coincidente",
            excluidos,
        )
    return [(fila.nombre, fila.texto_anonimizado) for fila in utilizables]


def _iso_utc(valor: datetime) -> str:
    """Fecha UTC en ISO 8601 sin sufijo de zona (ACO-046 §8.2)."""
    if valor.tzinfo is not None:
        valor = valor.astimezone(UTC).replace(tzinfo=None)
    return valor.isoformat(timespec="seconds")


def listar_documentos(paciente_id: uuid.UUID) -> list[dict]:
    """Metadatos de los documentos del paciente, en orden de `creado_en`.

    Solo las filas del paciente y solo los campos del listado (ACO-046 §8.2):
    sin texto, etiquetas, hashes ni nombre de fichero. El orden desempata por
    `documento_id` como la carga de la conversación (ACO-044 §8.2).
    """
    with session_scope() as session:
        filas = session.execute(
            select(
                Documento.documento_id,
                Documento.nombre,
                Documento.estado_anon,
                Documento.posiciones_validas,
                Documento.creado_en,
            )
            .where(Documento.paciente_id == paciente_id)
            .order_by(Documento.creado_en, Documento.documento_id)
        ).all()
    return [
        {
            "documento_id": fila.documento_id,
            "nombre": fila.nombre,
            "estado_anon": fila.estado_anon,
            "posiciones_validas": fila.posiciones_validas,
            "creado_en": _iso_utc(fila.creado_en),
        }
        for fila in filas
    ]


def _etiqueta_visible(
    etiqueta_catalogo: str,
    tipo_entidad: str,
    numero: int,
    varios_pacientes: bool,
) -> str:
    if tipo_entidad == "PACIENTE":
        if numero == 1 and not varios_pacientes:
            return etiqueta_catalogo
        return f"{etiqueta_catalogo[:-1]}_{numero}]"
    if tipo_entidad in PERSON_ENTIDADES:
        return f"{etiqueta_catalogo[:-1]}_{numero}]"
    return etiqueta_catalogo


def buscar_documento(
    session,
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
    *,
    bloquear: bool = False,
) -> Documento | None:
    """Busca el documento del paciente, opcionalmente bloqueando la fila."""
    consulta = select(Documento).where(
        Documento.documento_id == documento_id,
        Documento.paciente_id == paciente_id,
    )
    if bloquear:
        consulta = consulta.with_for_update()
    return session.execute(consulta).scalar_one_or_none()


def hash_coincide(documento: Documento) -> bool:
    return documento.hash_texto_anonimizado == hash_texto(
        documento.texto_anonimizado
    )


def invalidar_documento(session, documento: Documento) -> None:
    """Marca el documento inválido y descarta las marcas del paciente (P5).

    El incidente se registra sin contenido (ADR-022 §4): solo el UUID del
    documento, que no es el texto ni el tramo.
    """
    documento.posiciones_validas = False
    session.execute(
        delete(EtiquetaAnonimizacion).where(
            EtiquetaAnonimizacion.documento_id == documento.documento_id,
            EtiquetaAnonimizacion.fuente == "paciente",
        )
    )
    session.flush()
    logger.warning(
        "Documento inválido: el hash del texto no coincide (documento_id=%s)",
        documento.documento_id,
    )


def comprobar_y_leer(
    session,
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
    *,
    bloquear: bool = False,
) -> Documento | None:
    """Busca el documento y, si el hash no coincide, lo invalida."""
    documento = buscar_documento(
        session, documento_id, paciente_id, bloquear=bloquear
    )
    if documento is None:
        return None
    if documento.posiciones_validas and not hash_coincide(documento):
        invalidar_documento(session, documento)
    return documento


def respuesta_documento(session, documento: Documento) -> dict:
    """Construye la respuesta de §8.1 a partir de un `Documento` cargado."""
    etiquetas = session.execute(
        select(
            EtiquetaAnonimizacion.numero,
            EtiquetaAnonimizacion.tipo_entidad,
            EtiquetaAnonimizacion.fuente,
            EtiquetaAnonimizacion.confirmada,
            EtiquetaAnonimizacion.posicion_inicio,
            EtiquetaAnonimizacion.posicion_fin,
            TipoEtiqueta.etiqueta.label("etiqueta_catalogo"),
        )
        .join(
            TipoEtiqueta,
            EtiquetaAnonimizacion.tipo_etiqueta_id
            == TipoEtiqueta.tipo_etiqueta_id,
        )
        .where(EtiquetaAnonimizacion.documento_id == documento.documento_id)
        .order_by(
            EtiquetaAnonimizacion.posicion_inicio,
            EtiquetaAnonimizacion.numero,
        )
    ).all()

    numeros_paciente = {
        etiqueta.numero
        for etiqueta in etiquetas
        if etiqueta.tipo_entidad == "PACIENTE"
    }
    varios_pacientes = len(numeros_paciente) > 1

    return {
        "documento_id": documento.documento_id,
        "estado_anon": documento.estado_anon,
        "posiciones_validas": documento.posiciones_validas,
        "texto": documento.texto_anonimizado,
        "etiquetas": [
            {
                "numero": etiqueta.numero,
                "etiqueta": _etiqueta_visible(
                    etiqueta.etiqueta_catalogo,
                    etiqueta.tipo_entidad,
                    etiqueta.numero,
                    varios_pacientes,
                ),
                "tipo_entidad": etiqueta.tipo_entidad,
                "fuente": etiqueta.fuente,
                "confirmada": etiqueta.confirmada,
                "posicion_inicio": etiqueta.posicion_inicio,
                "posicion_fin": etiqueta.posicion_fin,
            }
            for etiqueta in etiquetas
        ],
    }


def obtener_documento(
    documento_id: uuid.UUID, paciente_id: uuid.UUID
) -> dict | None:
    """Lee el documento del paciente dueño con sus etiquetas ordenadas.

    El texto se pide explícitamente solo en esta consulta; las de duplicado y
    límite no lo cargan (ADR-030 §8; ACO-043 §8.4). Si el hash no coincide,
    el documento se invalida y se descartan las marcas del paciente.
    """
    with session_scope() as session:
        documento = comprobar_y_leer(session, documento_id, paciente_id)
        if documento is None:
            return None
        return respuesta_documento(session, documento)
