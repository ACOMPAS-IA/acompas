"""Endpoints HTTP de documentos anonimizados (ACO-043 y ACO-046).

`POST /api/documents` recibe un fichero, reutiliza la extracción de ACO-035 y
la anonimización de ACO-024, guarda el documento validado y responde 201 con
su UUID; un documento retenido o ilegible responde 200 con el mismo resultado
de anonimización y no se guarda. `GET /api/documents` lista los metadatos de
los documentos del paciente (ACO-046 §8.2). `GET /api/documents/{documento_id}`
devuelve al dueño el texto canónico y sus etiquetas. Ninguna respuesta incluye
el nombre del fichero, el texto original ni valores detectados.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.anonymization import (
    get_anonymization_service,
    get_document_extractor,
)
from app.api.auth import get_current_user
from app.services.anonymization import AnonymizationService
from app.services.anonymization.config import AnonymizationConfigurationError
from app.services.anonymization.models import AnonymizationResult, MAX_TEXT_CHARS
from app.services.audit import client_ip, trusted_proxies_from_env
from app.services.auth import Principal
from app.services.documents import (
    DocumentoDuplicadoError,
    LimiteDocumentosError,
    PacienteInactivoError,
    guardar_documento,
    obtener_documento,
)
from app.services.documents.marking import (
    DocumentoInvalidoError,
    DocumentoNoEncontradoError,
    DocumentoNoPendienteError,
    RangoInvalidoError,
    marcar_documento,
    validar_documento,
)
from app.services.documents.service import (
    guardar_texto_documento,
    listar_documentos,
)
from app.services.extraction import (
    DocumentExtractor,
    ExtractionConfigurationError,
    FileTooLargeError,
    TextTooLongError,
    UnsupportedFormatError,
)
from app.services.extraction.service import MAX_UPLOAD_BYTES

INTERNAL_ERROR = "document_failed"

logger = logging.getLogger("app.api.documents")

router = APIRouter(prefix="/api")


class EtiquetaDocumento(BaseModel):
    numero: int
    etiqueta: str
    tipo_entidad: str
    fuente: str
    confirmada: bool
    posicion_inicio: int
    posicion_fin: int


class DocumentoResponse(BaseModel):
    documento_id: uuid.UUID
    estado_anon: str
    posiciones_validas: bool
    texto: str
    etiquetas: list[EtiquetaDocumento]


class DocumentoListado(BaseModel):
    documento_id: uuid.UUID
    nombre: str
    estado_anon: Literal["pendiente", "validado"]
    posiciones_validas: bool
    creado_en: str


class DocumentosListado(BaseModel):
    documentos: list[DocumentoListado]


class MarcaRequest(BaseModel):
    inicio: int
    fin: int


class TextoRequest(BaseModel):
    text: str


def _read_upload(file: UploadFile) -> bytes:
    """Lee el fichero en memoria y cierra su temporal pase lo que pase."""
    try:
        return file.file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        file.file.close()


def _request_ip(request: Request) -> str | None:
    peer = request.client.host if request.client else None
    return client_ip(
        peer,
        request.headers.get("x-forwarded-for"),
        trusted_proxies_from_env(),
    )


def _guardar(
    *,
    data: bytes,
    paciente_id: uuid.UUID,
    extractor: DocumentExtractor,
    service: AnonymizationService,
    ip_origen: str | None,
) -> uuid.UUID | AnonymizationResult:
    try:
        return guardar_documento(
            data=data,
            paciente_id=paciente_id,
            extractor=extractor,
            servicio_anonimizacion=service,
            ip_origen=ip_origen,
        )
    except FileTooLargeError:
        raise HTTPException(status_code=413, detail="file_too_large") from None
    except UnsupportedFormatError:
        raise HTTPException(
            status_code=415, detail="unsupported_format"
        ) from None
    except TextTooLongError:
        raise HTTPException(status_code=422, detail="text_too_long") from None
    except ExtractionConfigurationError:
        raise HTTPException(
            status_code=503, detail="extraction_not_configured"
        ) from None
    except AnonymizationConfigurationError:
        raise HTTPException(
            status_code=503, detail="anonymization_not_configured"
        ) from None
    except PacienteInactivoError:
        raise HTTPException(status_code=403, detail="forbidden") from None
    except DocumentoDuplicadoError:
        raise HTTPException(
            status_code=409, detail="duplicate_document"
        ) from None
    except LimiteDocumentosError:
        raise HTTPException(status_code=409, detail="limit_exceeded") from None
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Document upload failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None


@router.post("/documents", response_model=None)
def upload_document(
    request: Request,
    file: Annotated[UploadFile, File()],
    principal: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[
        AnonymizationService, Depends(get_anonymization_service)
    ],
    extractor: Annotated[DocumentExtractor, Depends(get_document_extractor)],
):
    """Guarda un documento anonimizado validado (ACO-043 §8.3)."""
    try:
        data = _read_upload(file)
        ip_origen = _request_ip(request)
    except Exception as error:
        logger.error("Document upload read failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None

    outcome = _guardar(
        data=data,
        paciente_id=principal.user_id,
        extractor=extractor,
        service=service,
        ip_origen=ip_origen,
    )
    if isinstance(outcome, AnonymizationResult):
        return outcome
    return JSONResponse(
        status_code=201, content={"documento_id": str(outcome)}
    )


@router.post("/documents/text", response_model=None)
def upload_text_document(
    request: Request,
    payload: TextoRequest,
    principal: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[
        AnonymizationService, Depends(get_anonymization_service)
    ],
):
    """Guarda un documento anonimizado recibido como texto UTF-8 (`.txt`)."""
    if len(payload.text) > MAX_TEXT_CHARS:
        raise HTTPException(status_code=422, detail="text_too_long")
    try:
        ip_origen = _request_ip(request)
        outcome = guardar_texto_documento(
            texto=payload.text,
            paciente_id=principal.user_id,
            servicio_anonimizacion=service,
            ip_origen=ip_origen,
        )
    except AnonymizationConfigurationError:
        raise HTTPException(
            status_code=503, detail="anonymization_not_configured"
        ) from None
    except PacienteInactivoError:
        raise HTTPException(status_code=403, detail="forbidden") from None
    except DocumentoDuplicadoError:
        raise HTTPException(
            status_code=409, detail="duplicate_document"
        ) from None
    except LimiteDocumentosError:
        raise HTTPException(status_code=409, detail="limit_exceeded") from None
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Document text upload failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None
    if isinstance(outcome, AnonymizationResult):
        return outcome
    return JSONResponse(
        status_code=201, content={"documento_id": str(outcome)}
    )


@router.get("/documents", response_model=DocumentosListado)
def list_documents(
    principal: Annotated[Principal, Depends(get_current_user)],
) -> DocumentosListado:
    """Lista los documentos del paciente (ACO-046 §8.2)."""
    try:
        documentos = listar_documentos(principal.user_id)
    except Exception as error:
        logger.error("Document list failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None
    return DocumentosListado(
        documentos=[DocumentoListado(**documento) for documento in documentos]
    )


@router.get("/documents/{documento_id}", response_model=DocumentoResponse)
def read_document(
    documento_id: uuid.UUID,
    principal: Annotated[Principal, Depends(get_current_user)],
) -> DocumentoResponse:
    """Devuelve al dueño el documento guardado (ACO-043 §8.4)."""
    try:
        documento = obtener_documento(documento_id, principal.user_id)
    except Exception as error:
        logger.error("Document read failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None
    if documento is None:
        raise HTTPException(status_code=404, detail="document_not_found")
    return DocumentoResponse(**documento)


@router.post("/documents/{documento_id}/marks", response_model=DocumentoResponse)
def mark_document(
    documento_id: uuid.UUID,
    payload: MarcaRequest,
    principal: Annotated[Principal, Depends(get_current_user)],
) -> DocumentoResponse:
    """Sustituye un tramo por `[MARCA_USUARIO]` (ACO-036 §8.2)."""
    try:
        documento = marcar_documento(
            documento_id,
            principal.user_id,
            payload.inicio,
            payload.fin,
        )
    except DocumentoNoEncontradoError:
        raise HTTPException(
            status_code=404, detail="document_not_found"
        ) from None
    except DocumentoNoPendienteError:
        raise HTTPException(
            status_code=409, detail="document_not_pending"
        ) from None
    except DocumentoInvalidoError:
        raise HTTPException(
            status_code=409, detail="document_invalid"
        ) from None
    except RangoInvalidoError:
        raise HTTPException(status_code=422, detail="invalid_range") from None
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Document mark failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None
    return DocumentoResponse(**documento)


@router.post(
    "/documents/{documento_id}/validate", response_model=DocumentoResponse
)
def validate_document(
    documento_id: uuid.UUID,
    principal: Annotated[Principal, Depends(get_current_user)],
) -> DocumentoResponse:
    """Pasa el documento a `validado` (ACO-036 §8.4)."""
    try:
        documento = validar_documento(documento_id, principal.user_id)
    except DocumentoNoEncontradoError:
        raise HTTPException(
            status_code=404, detail="document_not_found"
        ) from None
    except DocumentoNoPendienteError:
        raise HTTPException(
            status_code=409, detail="document_not_pending"
        ) from None
    except DocumentoInvalidoError:
        raise HTTPException(
            status_code=409, detail="document_invalid"
        ) from None
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Document validate failed: %s", type(error).__name__)
        raise RuntimeError(INTERNAL_ERROR) from None
    return DocumentoResponse(**documento)
