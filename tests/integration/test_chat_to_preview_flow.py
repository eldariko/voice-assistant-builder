from fastapi.testclient import TestClient


def test_multi_turn_chat_keeps_existing_fields(client: TestClient) -> None:
    first = client.post("/api/builder/chat", json={"session_id": "it-s1", "user_message": "Change name to Dana"})
    assert first.status_code == 200
    first_spec = first.json()["updated_spec"]

    second = client.post(
        "/api/builder/chat",
        json={
            "session_id": "it-s1",
            "user_message": "Make the tone friendly",
            "current_spec": first_spec,
        },
    )
    assert second.status_code == 200
    second_spec = second.json()["updated_spec"]
    assert second_spec["agent_name"] == "Dana"
    assert second_spec["tone"] == "friendly"

