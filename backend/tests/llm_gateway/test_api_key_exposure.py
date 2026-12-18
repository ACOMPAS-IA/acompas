"""Exposición de la API key en respuestas HTTP (ACO-028, T-39)."""

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from app.api.conversation import get_document_loader, get_llm_gateway
from app.main import app
from app.services.llm_gateway import LLMGateway
from app.services.llm_gateway.anthropic_provider import AnthropicProvider

from .conftest import FAKE_MODEL

pytestmark = pytest.mark.usefixtures("authenticated_user")

# Se construye por partes para no dejar un literal con forma de clave en el
# repositorio. En tiempo de ejecución tiene el prefijo de las claves de Anthropic.
SENTINEL_API_KEY = "sk-" + "ant-" + "centinela-de-pruebas-0123456789abcdef"

DOCUMENT = "Informe inventado de [PACIENTE]. Marcador tumoral en rango."
QUESTION = "¿Qué significa que el marcador esté en rango?"
ANSWER = "Respuesta inventada del proveedor."
URL = "/api/conversation"


def payload():
    # Desde ACO-044 el documento lo carga el servidor (fixture de abajo).
    return {"messages": [{"role": "user", "content": QUESTION}]}


@pytest.fixture(autouse=True)
def synthetic_document():
    app.dependency_overrides[get_document_loader] = lambda: lambda _: [
        ("Documento · 17 dic 2026", DOCUMENT)
    ]
    yield
    app.dependency_overrides.pop(get_document_loader, None)


def sdk_response(text=ANSWER):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "modelo-que-responde",
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
        "usage": {"input_tokens": 13, "output_tokens": 8},
    }


def mock_factory(handler):
    def factory(**kwargs):
        kwargs["http_client"] = anthropic.DefaultHttpxClient(
            trust_env=False, transport=httpx2.MockTransport(handler)
        )
        return anthropic.Anthropic(**kwargs)

    return factory


@pytest.fixture
def sentinel_env(no_llm_env):
    no_llm_env.setenv("ANTHROPIC_API_KEY", SENTINEL_API_KEY)
    no_llm_env.setenv("LLM_MODEL", FAKE_MODEL)
    return no_llm_env


@pytest.fixture
def install_gateway():
    def install(handler):
        app.dependency_overrides[get_llm_gateway] = lambda: LLMGateway(
            AnthropicProvider(mock_factory(handler))
        )

    yield install
    app.dependency_overrides.pop(get_llm_gateway, None)


def test_sentinel_key_not_in_success_response(sentinel_env, install_gateway):
    def handler(request):
        return httpx2.Response(200, json=sdk_response())

    install_gateway(handler)

    response = TestClient(app).post(URL, json=payload())

    assert response.status_code == 200
    assert response.json()["answer"] == ANSWER
    assert SENTINEL_API_KEY not in response.text


def test_sentinel_key_not_in_error_response(sentinel_env, install_gateway):
    def handler(request):
        return httpx2.Response(
            401,
            json={
                "type": "error",
                "error": {"type": "authentication_error", "message": "clave rechazada"},
            },
        )

    install_gateway(handler)

    response = TestClient(app).post(URL, json=payload())

    assert response.status_code == 503
    assert response.json() == {"detail": "llm_unavailable"}
    assert SENTINEL_API_KEY not in response.text


def test_unsupported_variable_returns_llm_not_configured(sentinel_env):
    sentinel_env.setenv("ANTHROPIC_BASE_URL", "https://proxy-inventado.example")

    response = TestClient(app).post(URL, json=payload())

    assert response.status_code == 503
    assert response.json() == {"detail": "llm_not_configured"}
    assert "proxy-inventado.example" not in response.text
