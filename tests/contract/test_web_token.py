from fastapi.testclient import TestClient


def _build_spec() -> dict:
    return {
        "agent_id": "agent-xyz",
        "agent_name": "Maria",
        "company_name": "Alta HQ",
        "business_context": "Outbound qualification",
        "agent_goal": "Book meetings",
        "tone": "professional",
        "call_intro_message": "Hi, I'm Maria from Alta HQ.",
        "qualification_pipeline": [],
        "booking_config": None,
    }


def test_generate_web_token_ready(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("VAPI_API_KEY", "test-vapi-token")
    monkeypatch.setenv("VAPI_PUBLIC_KEY", "test-vapi-public")
    monkeypatch.setattr("app.voice.vapi.VapiProvider._create_assistant", lambda self, payload: "assistant-123")

    response = client.post(
        "/api/voice/generate-web-token",
        json={
            "agent_id": "agent-xyz",
            "revision_id": "rev-1",
            "spec": _build_spec(),
        },
    )
    assert response.status_code == 400

    first = client.post("/api/builder/chat", json={"session_id": "browser-token", "user_message": "Change name to Maria"})
    assert first.status_code == 200

    response = client.post(
        "/api/voice/generate-web-token",
        json={
            "agent_id": first.json()["updated_spec"]["agent_id"],
            "revision_id": first.json()["revision_id"],
            "spec": first.json()["updated_spec"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["provider"] == "vapi"
    assert data["token"] == "test-vapi-public"
    assert data["expires_in_seconds"] == 300
    assert data["browser_call_session_id"].startswith("browser-")
    assert data["assistant_id"] == "assistant-123"


def test_generate_web_token_rejects_stale_revision(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("VAPI_API_KEY", "test-vapi-token")
    monkeypatch.setenv("VAPI_PUBLIC_KEY", "test-vapi-public")
    monkeypatch.setattr("app.voice.vapi.VapiProvider._create_assistant", lambda self, payload: "assistant-123")

    first = client.post("/api/builder/chat", json={"session_id": "browser-stale", "user_message": "Change name to Tali"})
    assert first.status_code == 200

    second = client.post(
        "/api/builder/chat",
        json={
            "session_id": "browser-stale",
            "user_message": "Make tone energetic",
            "base_revision_id": first.json()["revision_id"],
            "current_spec": first.json()["updated_spec"],
        },
    )
    assert second.status_code == 200

    response = client.post(
        "/api/voice/generate-web-token",
        json={
            "agent_id": first.json()["updated_spec"]["agent_id"],
            "revision_id": first.json()["revision_id"],
            "spec": first.json()["updated_spec"],
        },
    )
    assert response.status_code == 409
    assert "stale" in response.json()["detail"].lower()


def test_generate_web_token_returns_failed_status_when_provider_unavailable(client: TestClient) -> None:
    first = client.post("/api/builder/chat", json={"session_id": "browser-fail", "user_message": "Change name to Maria"})
    assert first.status_code == 200

    response = client.post(
        "/api/voice/generate-web-token",
        json={
            "agent_id": first.json()["updated_spec"]["agent_id"],
            "revision_id": first.json()["revision_id"],
            "spec": first.json()["updated_spec"],
        },
    )
    assert response.status_code == 503
    assert response.json()["status"] == "failed"
