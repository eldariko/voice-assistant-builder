from fastapi.testclient import TestClient


def test_webhook_accepts_valid_payload(client: TestClient) -> None:
    payload = {
        "message": {
            "type": "tool-calls",
            "call": {"id": "call-123", "customer": {"number": "+1234567890"}},
            "toolCalls": [{"name": "book_meeting", "args": {"lead_email": "a@b.com"}}],
        }
    }
    response = client.post("/api/webhook/vapi", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_webhook_rejects_duplicate_event(client: TestClient) -> None:
    payload = {"message": {"type": "end-of-call-report", "call": {"id": "call-dup", "customer": {"number": "+1234567890"}}}}
    first = client.post("/api/webhook/vapi", json=payload)
    second = client.post("/api/webhook/vapi", json=payload)
    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["status"] == "duplicate"


def test_webhook_duplicate_check_is_stable_after_multiple_replays(client: TestClient) -> None:
    payload = {"message": {"type": "end-of-call-report", "call": {"id": "call-dup-stable", "customer": {"number": "+1234567890"}}}}
    first = client.post("/api/webhook/vapi", json=payload)
    second = client.post("/api/webhook/vapi", json=payload)
    third = client.post("/api/webhook/vapi", json=payload)
    assert first.status_code == 200
    assert second.status_code == 409
    assert third.status_code == 409
