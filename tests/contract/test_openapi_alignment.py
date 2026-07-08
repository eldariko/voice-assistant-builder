from app.main import app


def test_runtime_openapi_contains_required_contract_statuses() -> None:
    spec = app.openapi()

    builder_responses = spec["paths"]["/api/builder/chat"]["post"]["responses"]
    assert "200" in builder_responses
    assert "400" in builder_responses
    assert "409" in builder_responses
    assert "503" in builder_responses

    web_token_responses = spec["paths"]["/api/voice/generate-web-token"]["post"]["responses"]
    assert "200" in web_token_responses
    assert "400" in web_token_responses
    assert "409" in web_token_responses
    assert "503" in web_token_responses

    webhook_responses = spec["paths"]["/api/webhook/vapi"]["post"]["responses"]
    assert "200" in webhook_responses
    assert "400" in webhook_responses
    assert "409" in webhook_responses


def test_builder_chat_schema_includes_base_revision_field() -> None:
    schema = app.openapi()["components"]["schemas"]["BuilderChatRequest"]["properties"]
    assert "base_revision_id" in schema
