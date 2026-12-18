import pytest

from app.services.conversation import (
    ConversationRequest,
    ConversationResponse,
    ConversationService,
    DocumentLimitError,
    LoadedDocument,
    NoValidatedDocumentsError,
)
from app.services.conversation.models import MAX_DOCUMENT_CHARS, MAX_DOCUMENTS
from app.services.llm_gateway import LLMErrorCode, LLMGateway, LLMGatewayError
from app.services.prompts import load_system_prompt

from .conftest import ANSWER, DOCUMENT_NAME, DOCUMENT_TEXT, QUESTION, FakeProvider


def make_request(question=QUESTION):
    return ConversationRequest.model_validate({"messages": [{"role": "user", "content": question}]})


def documents(text=DOCUMENT_TEXT):
    return [LoadedDocument(name=DOCUMENT_NAME, text=text)]


def answer(service, document=DOCUMENT_TEXT, question=QUESTION):
    return service.answer(make_request(question), documents(document))


def test_answer_returns_text_and_not_truncated(llm_env):
    response = answer(ConversationService(LLMGateway(FakeProvider())))

    assert response == ConversationResponse(answer=ANSWER, truncated=False)


def test_max_tokens_marks_answer_as_truncated(llm_env):
    provider = FakeProvider(stop_reason="max_tokens")

    response = answer(ConversationService(LLMGateway(provider)))

    assert response == ConversationResponse(answer=ANSWER, truncated=True)


@pytest.mark.parametrize(
    "text, stop_reason, expected_answer, expected_truncated",
    [
        pytest.param("r" * 8_001, "end_turn", "r" * 8_000, True, id="over-limit-is-cut"),
        pytest.param("r" * 8_000, "end_turn", "r" * 8_000, False, id="at-limit-unchanged"),
        pytest.param(ANSWER, "end_turn", ANSWER, False, id="normal"),
        pytest.param("r" * 100, "max_tokens", "r" * 100, True, id="max-tokens"),
    ],
)
def test_answer_is_capped_at_max_answer_chars(llm_env, text, stop_reason, expected_answer, expected_truncated):
    provider = FakeProvider(text=text, stop_reason=stop_reason)

    response = answer(ConversationService(LLMGateway(provider)))

    assert response == ConversationResponse(answer=expected_answer, truncated=expected_truncated)


def test_gateway_receives_system_prompt_and_documents(llm_env):
    provider = FakeProvider()

    answer(ConversationService(LLMGateway(provider)))

    [llm_request] = provider.calls
    assert llm_request.system == load_system_prompt().text
    assert llm_request.messages[0].content.startswith(
        f'<documento_clinico nombre="{DOCUMENT_NAME}">\n{DOCUMENT_TEXT}\n'
    )
    assert llm_request.max_output_tokens is None


@pytest.mark.parametrize("code", list(LLMErrorCode))
def test_gateway_errors_propagate_unchanged(llm_env, code):
    error = LLMGatewayError(code, status_code=500, request_id="req-test-1")

    with pytest.raises(LLMGatewayError) as excinfo:
        answer(ConversationService(LLMGateway(FakeProvider(error=error))))

    assert excinfo.value is error


def test_not_configured_gateway_propagates(no_llm_env):
    provider = FakeProvider()

    with pytest.raises(LLMGatewayError) as excinfo:
        answer(ConversationService(LLMGateway(provider)))

    assert excinfo.value.code == LLMErrorCode.NOT_CONFIGURED
    assert provider.calls == []


@pytest.mark.parametrize("text", ["", "  \n "])
def test_empty_answer_is_a_provider_error(llm_env, text):
    with pytest.raises(LLMGatewayError) as excinfo:
        answer(ConversationService(LLMGateway(FakeProvider(text=text))))

    assert excinfo.value.code == LLMErrorCode.PROVIDER_ERROR


def test_no_state_is_kept_between_requests(llm_env):
    provider = FakeProvider()
    service = ConversationService(LLMGateway(provider))

    answer(service, "Primer informe inventado de [PACIENTE].", "Primera pregunta")
    answer(service, "Segundo informe inventado.", "Segunda pregunta")

    _, second = provider.calls
    assert len(second.messages) == 1
    assert "Primer informe" not in second.messages[0].content
    assert "Primera pregunta" not in second.messages[0].content
    assert set(vars(service)) == {"_gateway"}


# --- Documentos cargados (ACO-044, P2 y §8.1) --------------------------------


def test_no_documents_fails_without_calling_the_gateway(llm_env):
    provider = FakeProvider()

    with pytest.raises(NoValidatedDocumentsError):
        ConversationService(LLMGateway(provider)).answer(make_request(), [])

    assert provider.calls == []


@pytest.mark.parametrize(
    "loaded",
    [
        pytest.param(documents("d" * (MAX_DOCUMENT_CHARS + 1)), id="long-document"),
        pytest.param(documents() * (MAX_DOCUMENTS + 1), id="too-many-documents"),
    ],
)
def test_loaded_documents_over_the_limits_fail_without_calling_the_gateway(llm_env, loaded):
    provider = FakeProvider()

    with pytest.raises(DocumentLimitError) as excinfo:
        ConversationService(LLMGateway(provider)).answer(make_request(), loaded)

    assert provider.calls == []
    assert DOCUMENT_TEXT not in str(excinfo.value)


def test_documents_at_the_limits_are_sent(llm_env):
    provider = FakeProvider()
    loaded = [LoadedDocument(name=f"D{n}", text="d" * MAX_DOCUMENT_CHARS) for n in range(MAX_DOCUMENTS)]

    ConversationService(LLMGateway(provider)).answer(make_request(), loaded)

    assert len(provider.calls) == 1
