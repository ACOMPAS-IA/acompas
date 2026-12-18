"""Construcción de los mensajes para el gateway (ACO-030 §8.4; ACO-044 §8.3)."""

import html
import re
from collections import Counter

from app.services.llm_gateway import LLMMessage, LLMRequest
from app.services.prompts import DOCUMENT_CLOSE_TAG, DOCUMENT_OPEN_TAG

from .models import ConversationRequest, LoadedDocument

_NEUTRALIZED_TAG = "(documento_clinico)"

# Corchetes angulares normales, de ancho completo y de forma pequeña.
_OPENING = "<＜﹤"
_CLOSING = ">＞﹥"

# Arranque de toda etiqueta de documento (ficha ACO-030, P6): corchete de
# apertura, barra opcional (normal o de ancho completo) y el nombre, con
# «documento» y «clinico» juntos o separados por guion bajo, guion o espacios,
# «clinico» con o sin tilde (también con la tilde combinada) y sin distinguir
# mayúsculas. Solo si tras el nombre no hay más que espacios y un corchete de
# cierre, se incluyen también; cualquier otra cosa queda como texto, que sin
# corchete delante ya no abre ni cierra una etiqueta. La barra y sus espacios
# forman un único grupo opcional para que el patrón no retroceda en cuadrático.
_DOCUMENT_TAG = re.compile(
    rf"[{_OPENING}]\s*(?:[/／]\s*)?"
    r"documento[\s_-]*cl(?:í?|í)nico"
    rf"(?:\s*[{_CLOSING}])?",
    re.IGNORECASE,
)


def neutralize_delimiters(text: str) -> str:
    """Sustituye el arranque de las etiquetas de documento por un texto que no las cierra ni las abre."""
    return _DOCUMENT_TAG.sub(_NEUTRALIZED_TAG, text)


def document_open_tag(name: str) -> str:
    """`<documento_clinico nombre="…">` con el nombre escapado para atributo."""
    return f'{DOCUMENT_OPEN_TAG[:-1]} nombre="{html.escape(name, quote=True)}">'


def turn_labels(documents: list[LoadedDocument]) -> list[str]:
    """Nombre de cada documento en la etiqueta del turno (ACO-044, P4).

    Los nombres repetidos llevan « (1)», « (2)»… en el orden recibido, que es
    el de `creado_en`. El ordinal no se guarda: solo existe en este turno.
    """
    repeated = {name for name, count in Counter(d.name for d in documents).items() if count > 1}
    seen: Counter[str] = Counter()
    labels = []
    for document in documents:
        if document.name in repeated:
            seen[document.name] += 1
            labels.append(f"{document.name} ({seen[document.name]})")
        else:
            labels.append(document.name)
    return labels


def _first_user_content(request: ConversationRequest, documents: list[LoadedDocument]) -> str:
    blocks = "\n\n".join(
        f"{document_open_tag(label)}\n{neutralize_delimiters(document.text)}\n{DOCUMENT_CLOSE_TAG}"
        for label, document in zip(turn_labels(documents), documents, strict=True)
    )
    question = neutralize_delimiters(request.messages[0].content)
    return f"{blocks}\n\n{question}"


def build_llm_request(
    request: ConversationRequest, documents: list[LoadedDocument], system: str
) -> LLMRequest:
    """Coloca los documentos en el primer mensaje y pasa el resto en orden.

    max_output_tokens no se envía: se usa el de la configuración del gateway.
    """
    messages = [LLMMessage(role="user", content=_first_user_content(request, documents))]
    for message in request.messages[1:]:
        content = message.content
        if message.role == "user":
            content = neutralize_delimiters(content)
        messages.append(LLMMessage(role=message.role, content=content))
    return LLMRequest(system=system, messages=messages)
