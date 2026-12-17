"""Alta, límite, duplicado y lectura del documento anonimizado (ACO-043)."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select, text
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

CONSTRAINT_DUPLICADO = "uq_documento_paciente_id"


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
    """Alta transaccional: devuelve el UUID o el resultado no guardado.

    El duplicado y el límite se comprueban con la fila `PACIENTE` bloqueada
    (ACO-043 P5 y §8.3). Cualquier rechazo deshace la transacción entera.
    """
    hash_fichero = hash_ficha(data)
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

            extraido = extractor.extract(data)
            if extraido.reason is not None:
                raise _NoGuardar(
                    AnonymizationResult(
                        status=AnonymizationStatus.ILEGIBLE,
                        reason=extraido.reason,
                    )
                )

            detallado = servicio_anonimizacion.anonymize_detailed(extraido.text)
            resultado = detallado.result
            if resultado.status is not AnonymizationStatus.VALIDADO:
                raise _NoGuardar(resultado)

            texto_canonico = resultado.anonymized_text or ""
            documento_id = uuid.uuid4()
            documento = Documento(
                documento_id=documento_id,
                paciente_id=paciente_id,
                tipo_doc_id=None,
                nombre=f"Documento - {ahora.date().isoformat()}",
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


def obtener_documento(
    documento_id: uuid.UUID, paciente_id: uuid.UUID
) -> dict | None:
    """Lee el documento del paciente dueño con sus etiquetas ordenadas.

    El texto se pide explícitamente solo en esta consulta; las de duplicado y
    límite no lo cargan (ADR-030 §8; ACO-043 §8.4).
    """
    with session_scope() as session:
        fila = session.execute(
            select(
                Documento.documento_id,
                Documento.estado_anon,
                Documento.posiciones_validas,
                Documento.texto_anonimizado,
            ).where(
                Documento.documento_id == documento_id,
                Documento.paciente_id == paciente_id,
            )
        ).first()
        if fila is None:
            return None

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
            .where(EtiquetaAnonimizacion.documento_id == documento_id)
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
            "documento_id": fila.documento_id,
            "estado_anon": fila.estado_anon,
            "posiciones_validas": fila.posiciones_validas,
            "texto": fila.texto_anonimizado,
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
