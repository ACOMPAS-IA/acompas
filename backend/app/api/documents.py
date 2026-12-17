"""Endpoints HTTP de documentos anonimizados (ACO-043).

`POST /api/documents` recibe un fichero, reutiliza la extracción de ACO-035 y
la anonimización de ACO-024, guarda el documento validado y responde 201 con
su UUID; un documento retenido o ilegible responde 200 con el mismo resultado
de anonimización y no se guarda. `GET /api/documents/{documento_id}` devuelve
al dueño el texto canónico y sus etiquetas. Ninguna respuesta incluye el
nombre del fichero, el texto original ni valores detectados.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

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
from app.services.anonymization.models import AnonymizationResult
from app.services.audit import client_ip, trusted_proxies_from_env
from app.services.auth import Principal
from app.services.documents import (
    DocumentoDuplicadoError,
    LimiteDocumentosError,
    PacienteInactivoError,
    guardar_documento,
    obtener_documento,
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
