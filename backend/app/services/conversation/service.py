"""Conversación sobre documento (ACO-030; ACO-044).

Sin estado: no guarda ni registra nada de la conversación (R-04). El registro
de metadatos de cada llamada lo hace el gateway. Los documentos los carga la
API de `DOCUMENTO` y llegan aquí ya validados.
"""

from app.services.llm_gateway import LLMErrorCode, LLMGateway, LLMGatewayError
from app.services.prompts import load_system_prompt

from .messages import build_llm_request
from .models import (
    MAX_ANSWER_CHARS,
    MAX_DOCUMENT_CHARS,
    MAX_DOCUMENTS,
    ConversationRequest,
    ConversationResponse,
    LoadedDocument,
)


class NoValidatedDocumentsError(Exception):
    """El paciente no tiene ningún documento validado (ACO-044, P2)."""

    def __init__(self) -> None:
        super().__init__("no validated documents")


class DocumentLimitError(Exception):
    """Lo cargado supera los límites de ACO-030. No lleva contenido."""

    def __init__(self) -> None:
        super().__init__("loaded documents exceed the limits")


class ConversationService:
    def __init__(self, gateway: LLMGateway) -> None:
        self._gateway = gateway

    def answer(
        self, request: ConversationRequest, documents: list[LoadedDocument]
    ) -> ConversationResponse:
        """Llama al gateway. Sus errores se propagan sin cambios.

        Sin documentos, o con más de los admitidos, falla antes de llamarlo.
        """
        if not documents:
            raise NoValidatedDocumentsError
        if len(documents) > MAX_DOCUMENTS or any(
            len(document.text) > MAX_DOCUMENT_CHARS for document in documents
        ):
            raise DocumentLimitError
        llm_request = build_llm_request(request, documents, load_system_prompt().text)
        response = self._gateway.complete(llm_request)
        # Tope duro (ficha ACO-030, P7): una respuesta devuelta siempre se puede reenviar.
        answer = response.text[:MAX_ANSWER_CHARS]
        if not answer.strip():
            # Una respuesta vacía no sirve al paciente: se trata como error del proveedor.
            raise LLMGatewayError(LLMErrorCode.PROVIDER_ERROR)
        return ConversationResponse(
            answer=answer,
            truncated=response.stop_reason == "max_tokens" or len(response.text) > MAX_ANSWER_CHARS,
        )
