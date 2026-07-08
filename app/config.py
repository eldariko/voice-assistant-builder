from dataclasses import dataclass
import logging
import os


@dataclass(frozen=True)
class Settings:
    openai_api_key: str | None
    vapi_api_key: str | None
    vapi_public_key: str | None
    vapi_base_url: str
    vapi_model: str
    sqlite_url: str
    backend_base_url: str
    log_level: str


def get_settings() -> Settings:
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        vapi_api_key=os.getenv("VAPI_API_KEY"),
        vapi_public_key=os.getenv("VAPI_PUBLIC_KEY"),
        vapi_base_url=os.getenv("VAPI_BASE_URL", "https://api.vapi.ai"),
        vapi_model=os.getenv("VAPI_MODEL", "gpt-4o-mini"),
        sqlite_url=os.getenv("SQLITE_URL", "sqlite:///./voice_agent_builder.db"),
        backend_base_url=os.getenv("BACKEND_BASE_URL", "http://localhost:8000"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


def configure_logging() -> None:
    settings = get_settings()
    level_name = settings.log_level.upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
