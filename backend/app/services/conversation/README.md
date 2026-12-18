# Conversación sobre documento

Flujo conversacional mínimo de ACOMPAS (ACO-030): recibe la conversación, carga los documentos validados del paciente, construye los mensajes con el system prompt de ACO-029 y llama a Claude a través del LLM gateway de ACO-027 (ADR-006). El contrato está en las fichas `docs/aco/ACO-030.md` (secciones 7 y 8) y `docs/aco/ACO-044.md` (sección 8), que cambia la petición.

El endpoint `POST /api/conversation` vive en `backend/app/api/conversation.py`.

## Documentos del turno (ACO-044)

El cliente no envía documentos. En cada turno el endpoint carga, con `get_document_loader` (por defecto `cargar_documentos_validados` de `app.services.documents`), los documentos `validado` del paciente del token, como máximo tres y en orden de `creado_en`. Un documento `pendiente` o de otro paciente no llega nunca al modelo. Sin documentos validados, el endpoint responde 409 `no_validated_documents` sin llamar al gateway.

## Uso

```python
from app.services.conversation import ChatMessage, ConversationRequest, ConversationService, LoadedDocument
from app.services.llm_gateway import LLMGateway

response = ConversationService(LLMGateway()).answer(
    ConversationRequest(messages=[ChatMessage(role="user", content="...")]),
    [LoadedDocument(name="Documento · 17 dic 2026", text="...")],
)
response.answer, response.truncated
```

`answer()` lanza `LLMGatewayError` sin cambiarlo. Una respuesta vacía del modelo se trata como `provider_error`. Sin documentos lanza `NoValidatedDocumentsError`, y con más de tres o uno de más de 30.000 caracteres, `DocumentLimitError`; en los dos casos, sin llamar al gateway.

## Sin estado

El backend no guarda nada de la conversación. En cada petición el cliente envía la conversación completa hasta la nueva pregunta, y el servidor carga los documentos. Ni el servicio ni el endpoint registran el contenido de documentos, preguntas o respuestas (R-04): el registro de metadatos de cada llamada lo hace el gateway.

## Límites

Constantes de `models.py`. Una petición fuera de ellos se rechaza al validarla, sin llamar al gateway (en HTTP, con 422), también si lleva el campo `documents`. Los límites de documentos se aplican a lo cargado: si se superan, el turno responde 500 sin llamar al gateway (ACO-044 §8.1).

| Constante | Valor |
| --- | --- |
| `MAX_DOCUMENTS` | 3 |
| `MAX_DOCUMENT_CHARS` | 30.000 por documento |
| `MAX_MESSAGES` | 21 (alternando `user` y `assistant`, empezando y terminando en `user`) |
| `MAX_QUESTION_CHARS` | 2.000 por mensaje `user` |
| `MAX_ANSWER_CHARS` | 8.000 por mensaje `assistant` |

## Mensajes al gateway

- `system` es `load_system_prompt().text`.
- El primer mensaje `user` contiene cada documento entre `<documento_clinico nombre="…">` y `</documento_clinico>`, separados por una línea en blanco, y después la primera pregunta. El nombre es el legible de `DOCUMENTO.nombre`, escapado con `html.escape(nombre, quote=True)`; si dos documentos del turno se llaman igual, se les añade « (1)», « (2)»… por orden (ACO-044, P4). El ordinal no se guarda.
- El resto de mensajes pasa en el mismo orden.
- `max_output_tokens` no se envía: se usa el de la configuración del gateway.

## Neutralización de delimitadores

`neutralize_delimiters()` se aplica a cada documento y a cada mensaje `user`, para que ningún texto pueda cerrar o abrir un documento (ACO-029 P3; R-26). Neutraliza el arranque de la etiqueta, no la etiqueta entera: sustituye por `(documento_clinico)` todo lo que cumpla este patrón, sin distinguir mayúsculas:

```text
[<＜﹤] \s* ([/／] \s*)? documento [\s_-]* cl(i|í|i + tilde combinada)nico (\s* [>＞﹥])?
```

- Corchetes angulares normales, de ancho completo (U+FF1C, U+FF1E) y de forma pequeña (U+FE64, U+FE65).
- Barra normal o de ancho completo (U+FF0F).
- «documento» y «clinico» juntos o separados por guion bajo, guion o espacios; «clinico» con `i`, con `í` precompuesta o con `i` + tilde combinada (U+0301).
- Solo si tras el nombre no hay más que espacios en blanco (de cualquier longitud, también saltos de línea) y un corchete de cierre, se sustituyen también. Cualquier otra cosa tras el nombre (atributos, `/>`, texto clínico) se queda como texto: sin corchete delante ya no abre ni cierra una etiqueta. No hay límite de longitud.
- Un nombre más largo que empieza igual, como `<documento_clinicos_previos`, también se neutraliza (`(documento_clinico)s_previos`): neutralizar de más es la dirección segura.
- La barra y sus espacios forman un único grupo opcional, para que el patrón no retroceda en tiempo cuadrático con secuencias largas de espacios.

No normaliza el texto (ni NFKC ni otra forma) y no cambia nada que no sea la etiqueta: un texto como «PSA < 4» o «CA 19-9 > 37» llega intacto, y «<documento_clinico PSA > 4» queda «(documento_clinico) PSA > 4».

## Tope de la respuesta

Si el modelo devuelve más de `MAX_ANSWER_CHARS` (8.000) caracteres, `answer()` recorta la respuesta a ese tope, para que una respuesta devuelta siempre se pueda reenviar como mensaje `assistant`. `truncated` es `true` si `stop_reason = "max_tokens"` o si la respuesta se ha recortado.

## Errores HTTP

| Código del gateway | HTTP | `detail` |
| --- | --- | --- |
| `not_configured` | 503 | `llm_not_configured` |
| `rate_limit` | 503 | `llm_busy` |
| `unavailable`, `auth` | 503 | `llm_unavailable` |
| `timeout` | 504 | `llm_timeout` |
| `invalid_request`, `provider_error` | 502 | `llm_error` |
| (respuesta vacía del modelo) | 502 | `llm_error` |
| (sin documentos validados) | 409 | `no_validated_documents` |
| (documento cargado fuera de los límites) | 500 | — |

El cuerpo es `{"detail": "<código>"}`, sin el mensaje del gateway, el código HTTP del proveedor ni el identificador de petición.

## Tests

`get_llm_gateway` y `get_document_loader` son dependencias de FastAPI: los tests las sustituyen con `app.dependency_overrides` por `LLMGateway(provider=...)` con un proveedor simulado, sin red ni clave, y por un cargador sin base de datos. `tests/conversation/test_live.py` hace una llamada real y se omite salvo con `ACOMPAS_LLM_LIVE=1`, `ANTHROPIC_API_KEY` y `LLM_MODEL`.
