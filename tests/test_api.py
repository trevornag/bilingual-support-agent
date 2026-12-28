"""API tests. The real SDK runs against a fake transport, so nothing is sent."""

import json

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from app.llm import DEFAULT_MODEL
from app.main import app, get_anthropic


@pytest.fixture(autouse=True)
def default_model(monkeypatch):
    # Set to empty rather than unset, so a developer's .env can't override it.
    monkeypatch.setenv("ANTHROPIC_MODEL", "")


@pytest.fixture
def api():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def fake_claude(handler, api_key="test-key"):
    client = anthropic.AsyncAnthropic(
        api_key=api_key,
        max_retries=0,
        http_client=anthropic.DefaultAsyncHttpxClient(
            transport=httpx2.MockTransport(handler)
        ),
    )
    if api_key is None:
        client.api_key = None  # ignore any key in the developer's environment
    app.dependency_overrides[get_anthropic] = lambda: client


def message(text="Bonjour!", stop_reason="end_turn"):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": DEFAULT_MODEL,
        "content": [
            {"type": "thinking", "thinking": "", "signature": "x"},
            {"type": "text", "text": text},
        ],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    }


def test_health_reports_loaded_documents(api):
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "documents": {"en": 10, "fr": 10}}


def test_chat_sends_message_and_returns_text_only(api):
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx2.Response(200, json=message("Bonjour, ça va?"))

    fake_claude(handler)
    response = api.post("/chat", json={"message": "  Bonjour  "})

    assert response.status_code == 200
    assert response.json() == {"reply": "Bonjour, ça va?"}
    assert len(sent) == 1
    assert sent[0]["model"] == DEFAULT_MODEL
    assert sent[0]["messages"] == [{"role": "user", "content": "Bonjour"}]


@pytest.mark.parametrize("text", ["", "   ", "x" * 4001])
def test_chat_rejects_invalid_message(api, text):
    fake_claude(lambda request: pytest.fail("should not call the API"))
    assert api.post("/chat", json={"message": text}).status_code == 422


def test_chat_without_api_key(api):
    fake_claude(lambda request: pytest.fail("should not call the API"), api_key=None)
    assert api.post("/chat", json={"message": "Hi"}).status_code == 503


@pytest.mark.parametrize(
    ("api_status", "expected"), [(401, 503), (403, 503), (400, 502), (429, 502), (529, 502)]
)
def test_chat_maps_api_errors_without_leaking_details(api, api_status, expected):
    error = {"type": "error", "error": {"type": "some_error", "message": "secret detail"}}
    fake_claude(lambda request: httpx2.Response(api_status, json=error))
    response = api.post("/chat", json={"message": "Hi"})
    assert response.status_code == expected
    assert "secret detail" not in response.text


def test_chat_when_api_is_unreachable(api):
    def handler(request):
        raise httpx2.ConnectError("no network")

    fake_claude(handler)
    assert api.post("/chat", json={"message": "Hi"}).status_code == 502


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_chat_rejects_incomplete_answer(api, stop_reason):
    fake_claude(lambda request: httpx2.Response(200, json=message("Part", stop_reason)))
    response = api.post("/chat", json={"message": "Hi"})
    assert response.status_code == 502
    assert "Part" not in response.text
