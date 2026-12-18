"""Marca del paciente, traslado de posiciones y confirmación (ACO-036).

La marca sustituye el tramo en `DOCUMENTO.texto_anonimizado` y ancla su fila en
`ETIQUETA_ANONIMIZACION`; nunca guarda el texto sustituido (ADR-027 §1 y §10).
Todo ocurre en una transacción con la fila `DOCUMENTO` bloqueada.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.db.models.documents import Documento, EtiquetaAnonimizacion, TipoEtiqueta
from app.db.session import session_scope

from .service import (
    ETIQUETA_MARCA,
    TIPO_ENTIDAD_MARCA,
    comprobar_y_leer,
    hash_texto,
    respuesta_documento,
)

LONGITUD_MARCA = len(ETIQUETA_MARCA)


class DocumentoNoEncontradoError(Exception):
    """No existe o no pertenece al paciente."""


class DocumentoNoPendienteError(Exception):
    """El documento ya está `validado`."""


class DocumentoInvalidoError(Exception):
    """Las posiciones no son válidas o el hash del texto no coincide."""


class RangoInvalidoError(Exception):
    """El tramo está vacío, fuera del texto o solapa una etiqueta."""


def _resolver_estado(estado: str) -> dict | None:
    if estado == "not_found":
        raise DocumentoNoEncontradoError
    if estado == "not_pending":
        raise DocumentoNoPendienteError
    if estado == "invalid":
        raise DocumentoInvalidoError
    return None


def marcar_documento(
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
    inicio: int,
    fin: int,
) -> dict:
    """Sustituye el tramo por `[MARCA_USUARIO]` y traslada las etiquetas."""
    estado, respuesta = _marcar(documento_id, paciente_id, inicio, fin)
    _resolver_estado(estado)
    return respuesta


def _marcar(
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
    inicio: int,
    fin: int,
) -> tuple[str, dict | None]:
    with session_scope() as session:
        documento = comprobar_y_leer(
            session, documento_id, paciente_id, bloquear=True
        )
        if documento is None:
            return "not_found", None
        if documento.estado_anon != "pendiente":
            return "not_pending", None
        if not documento.posiciones_validas:
            return "invalid", None

        texto = documento.texto_anonimizado
        if inicio < 0 or fin > len(texto) or inicio >= fin:
            raise RangoInvalidoError

        etiquetas = session.execute(
            select(EtiquetaAnonimizacion).where(
                EtiquetaAnonimizacion.documento_id == documento.documento_id
            )
        ).scalars().all()
        for etiqueta in etiquetas:
            if (
                inicio < etiqueta.posicion_fin
                and etiqueta.posicion_inicio < fin
            ):
                raise RangoInvalidoError

        nuevo_texto = texto[:inicio] + ETIQUETA_MARCA + texto[fin:]
        delta = LONGITUD_MARCA - (fin - inicio)

        for etiqueta in etiquetas:
            if etiqueta.posicion_inicio >= fin:
                etiqueta.posicion_inicio += delta
                etiqueta.posicion_fin += delta

        tipo = session.execute(
            select(TipoEtiqueta).where(TipoEtiqueta.etiqueta == ETIQUETA_MARCA)
        ).scalar_one_or_none()
        if tipo is None:
            raise RuntimeError("catálogo de etiquetas incompleto")

        maximo = session.scalar(
            select(func.max(EtiquetaAnonimizacion.numero)).where(
                EtiquetaAnonimizacion.documento_id == documento.documento_id,
                EtiquetaAnonimizacion.tipo_etiqueta_id
                == tipo.tipo_etiqueta_id,
            )
        )
        numero = (maximo or 0) + 1

        session.add(
            EtiquetaAnonimizacion(
                etiqueta_id=uuid.uuid4(),
                documento_id=documento.documento_id,
                tipo_etiqueta_id=tipo.tipo_etiqueta_id,
                numero=numero,
                tipo_entidad=TIPO_ENTIDAD_MARCA,
                fuente="paciente",
                confirmada=False,
                posicion_inicio=inicio,
                posicion_fin=inicio + LONGITUD_MARCA,
            )
        )
        documento.texto_anonimizado = nuevo_texto
        documento.hash_texto_anonimizado = hash_texto(nuevo_texto)
        session.flush()
        return "ok", respuesta_documento(session, documento)


def validar_documento(
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
) -> dict:
    """Pasa el documento de `pendiente` a `validado` con `validado_en`."""
    estado, respuesta = _validar(documento_id, paciente_id)
    _resolver_estado(estado)
    return respuesta


def _validar(
    documento_id: uuid.UUID,
    paciente_id: uuid.UUID,
) -> tuple[str, dict | None]:
    with session_scope() as session:
        documento = comprobar_y_leer(
            session, documento_id, paciente_id, bloquear=True
        )
        if documento is None:
            return "not_found", None
        if documento.estado_anon != "pendiente":
            return "not_pending", None
        if not documento.posiciones_validas:
            return "invalid", None

        documento.estado_anon = "validado"
        documento.validado_en = datetime.now(UTC).replace(tzinfo=None)
        session.flush()
        return "ok", respuesta_documento(session, documento)
