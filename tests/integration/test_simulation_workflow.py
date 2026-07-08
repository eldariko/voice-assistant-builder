from fastapi.testclient import TestClient


def test_simulation_end_to_end(client: TestClient) -> None:
    chat = client.post("/api/builder/chat", json={"session_id": "it-sim", "user_message": "Change name to Eli"})
    assert chat.status_code == 200
    spec = chat.json()["updated_spec"]

    web_token = client.post(
        "/api/voice/generate-web-token",
        json={
            "agent_id": spec["agent_id"],
            "revision_id": chat.json()["revision_id"],
            "spec": spec,
        },
    )
    assert web_token.status_code == 503
    assert web_token.json()["status"] == "failed"

    webhook = client.post(
        "/api/webhook/vapi",
        json={"message": {"type": "end-of-call-report", "call": {"id": "it-sim-call", "customer": {"number": "+1234567890"}}}},
    )
    assert webhook.status_code == 200
    assert webhook.json()["status"] == "accepted"
