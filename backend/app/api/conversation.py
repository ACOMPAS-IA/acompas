"""Endpoint de conversación sobre documento (ACO-030; ACO-044).

El router está protegido por la validación del JWT de ACO-014. Los documentos
no llegan en la petición: el servidor carga los `validado` del paciente del
token (ACO-044, P1 y P2).
"""

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.auth import get_current_user
from app.services.auth import Principal
from app.services.conversation import (
    ConversationRequest,
    ConversationResponse,
    ConversationService,
    DocumentLimitError,
    LoadedDocument,
    NoValidatedDocumentsError,
)
from app.services.documents import cargar_documentos_validados
from app.services.llm_gateway import LLMErrorCode, LLMGateway, LLMGatewayError

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])

# Código propio por error del gateway (ficha ACO-030, sección 8.3). Nunca se
# devuelve el mensaje del gateway, el código HTTP del proveedor ni el
# identificador de petición.
_HTTP_ERRORS = {
    LLMErrorCode.NOT_CONFIGURED: (503, "llm_not_configured"),
    LLMErrorCode.RATE_LIMIT: (503, "llm_busy"),
    LLMErrorCode.UNAVAILABLE: (503, "llm_unavailable"),
    LLMErrorCode.AUTH: (503, "llm_unavailable"),
    LLMErrorCode.TIMEOUT: (504, "llm_timeout"),
    LLMErrorCode.INVALID_REQUEST: (502, "llm_error"),
    LLMErrorCode.PROVIDER_ERROR: (502, "llm_error"),
}

# Recibe el UUID del paciente y devuelve pares (nombre, texto) (ACO-044 §8.2).
DocumentLoader = Callable[[uuid.UUID], list[tuple[str, str]]]


def get_llm_gateway() -> LLMGateway:
    """Dependencia sustituible en los tests por un gateway con proveedor simulado."""
    return LLMGateway()


def get_document_loader() -> DocumentLoader:
    """Dependencia sustituible en los tests por un cargador sin base de datos."""
    return cargar_documentos_validados


@router.post("/conversation", response_model=ConversationResponse)
def create_answer(
    request: ConversationRequest,
    gateway: Annotated[LLMGateway, Depends(get_llm_gateway)],
    user: Annotated[Principal, Depends(get_current_user)],
    load_documents: Annotated[DocumentLoader, Depends(get_document_loader)],
) -> ConversationResponse:
    documents = [
        LoadedDocument(name=name, text=text) for name, text in load_documents(user.user_id)
    ]
    try:
        return ConversationService(gateway).answer(request, documents)
    except NoValidatedDocumentsError:
        raise HTTPException(status_code=409, detail="no_validated_documents") from None
    except DocumentLimitError:
        # No debería ocurrir (ACO-044 §8.1). Sin detalle ni contenido.
        raise HTTPException(status_code=500) from None
    except LLMGatewayError as error:
        status_code, detail = _HTTP_ERRORS[error.code]
        # Sin encadenar el error del gateway.
        raise HTTPException(status_code=status_code, detail=detail) from None
