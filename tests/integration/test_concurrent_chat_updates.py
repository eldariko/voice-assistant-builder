from fastapi.testclient import TestClient


def test_concurrent_chat_updates_reject_stale_base_revision(client: TestClient) -> None:
    initial = client.post("/api/builder/chat", json={"session_id": "it-concurrent", "user_message": "Change name to Maya"})
    assert initial.status_code == 200
    base_revision_id = initial.json()["revision_id"]
    base_spec = initial.json()["updated_spec"]

    first_update = client.post(
        "/api/builder/chat",
        json={
            "session_id": "it-concurrent",
            "user_message": "Make tone friendly",
            "base_revision_id": base_revision_id,
            "current_spec": base_spec,
        },
    )
    assert first_update.status_code == 200

    stale_update = client.post(
        "/api/builder/chat",
        json={
            "session_id": "it-concurrent",
            "user_message": "Set company to Contoso",
            "base_revision_id": base_revision_id,
            "current_spec": base_spec,
        },
    )
    assert stale_update.status_code == 409
    assert "stale" in stale_update.json()["detail"].lower()
