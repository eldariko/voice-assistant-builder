from fastapi.testclient import TestClient

from app.builder import MutationUnavailableError


def test_builder_chat_returns_updated_spec_and_revision(client: TestClient) -> None:
    response = client.post(
        "/api/builder/chat",
        json={"session_id": "s1", "user_message": "Change name to Maria"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["updated_spec"]["agent_name"] == "Maria"
    assert data["revision_id"].startswith("rev-")
    assert "chat_reply" in data


def test_builder_chat_includes_suggested_prompts_on_success(client: TestClient) -> None:
    response = client.post(
        "/api/builder/chat",
        json={"session_id": "s1-suggested", "user_message": "Change name to Maria"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "suggested_prompts" in data
    assert isinstance(data["suggested_prompts"], list)
    assert len(data["suggested_prompts"]) <= 3
    assert len(data["suggested_prompts"]) > 0


def test_builder_chat_defaults_suggested_prompts_to_empty_list_when_missing(
    client: TestClient, monkeypatch
) -> None:
    from app.builder import create_default_spec

    def fake_mutation(current_spec, user_message):
        return (
            "ok",
            create_default_spec(),
            {"changed_fields": {}},
            [],
        )

    monkeypatch.setattr("app.main.mutate_spec_from_message", fake_mutation)

    response = client.post(
        "/api/builder/chat",
        json={"session_id": "s1-fallback", "user_message": "Change name to Maria"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["suggested_prompts"] == []


def test_builder_chat_returns_503_when_openai_unavailable(
    client: TestClient, monkeypatch
) -> None:
    def fail_openai(*args, **kwargs):
        raise MutationUnavailableError("Builder mutation unavailable: OpenAI request failed. Please retry.")

    monkeypatch.setattr("app.builder._request_openai_mutation", fail_openai)

    response = client.post(
        "/api/builder/chat",
        json={"session_id": "s1-unavailable", "user_message": "Change name to Maria"},
    )
    assert response.status_code == 503
    assert "unavailable" in response.json()["message"].lower()
