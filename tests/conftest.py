from __future__ import annotations

import os
from pathlib import Path
import json
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient


TEST_DB_PATH = Path("test_voice_agent_builder.db")
os.environ["SQLITE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ.pop("VAPI_API_KEY", None)
os.environ.pop("VAPI_PUBLIC_KEY", None)

from app.main import app  # noqa: E402
from app.database import engine, init_db  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> None:
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    init_db()
    yield
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def mock_openai_builder_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")

    class FakeCompletions:
        def parse(self, *, messages, response_format, **_: object) -> object:
            payload = json.loads(messages[-1]["content"])
            updated_spec = dict(payload["current_spec"])
            message = payload["user_message"]
            lowered = message.lower()

            name_match = re.search(r"name\s+to\s+([A-Za-z][A-Za-z0-9 _-]{1,40})", message, flags=re.IGNORECASE)
            if name_match:
                updated_spec["agent_name"] = name_match.group(1).strip().rstrip(".")

            company_match = re.search(
                r"company\s+(?:to|is)\s+([A-Za-z0-9][A-Za-z0-9 ._-]{1,60})",
                message,
                flags=re.IGNORECASE,
            )
            if company_match:
                updated_spec["company_name"] = company_match.group(1).strip().rstrip(".")

            for tone in ("professional", "friendly", "energetic", "empathetic"):
                if tone in lowered:
                    updated_spec["tone"] = tone
                    break

            budget_match = re.search(r"\$?\s*([0-9][0-9,]{2,})", message)
            if budget_match:
                budget = int(budget_match.group(1).replace(",", ""))
                updated_spec["qualification_pipeline"] = [
                    {
                        "question": "What is your monthly budget?",
                        "expected_criteria": f"Budget must be at least ${budget:,}.",
                    }
                ]

            parsed = response_format(
                chat_reply="Applied requested update.",
                updated_spec=updated_spec,
                suggested_prompts=[
                    "Add a qualification question.",
                    "Set a booking link.",
                    "Adjust the tone.",
                ],
            )
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))])

    class FakeOpenAI:
        def __init__(self, api_key: str | None = None) -> None:
            self.api_key = api_key
            self.beta = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))

    monkeypatch.setattr("app.builder.OpenAI", FakeOpenAI)
