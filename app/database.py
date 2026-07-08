from __future__ import annotations

from datetime import datetime, timezone
import json
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

from app.config import get_settings
from app.schemas import VoiceAgentSpec


class Base(DeclarativeBase):
    pass


class BuilderSessionORM(Base):
    __tablename__ = "builder_sessions"

    session_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    current_spec_revision_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    revisions: Mapped[list[SpecRevisionORM]] = relationship(back_populates="session")


class SpecRevisionORM(Base):
    __tablename__ = "spec_revisions"

    revision_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("builder_sessions.session_id"), nullable=False)
    spec_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    delta_summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped[BuilderSessionORM] = relationship(back_populates="revisions")


class BrowserCallSessionORM(Base):
    __tablename__ = "browser_call_sessions"

    browser_call_session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(120), nullable=False)
    revision_id: Mapped[str] = mapped_column(String(64), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_session_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WebhookEventORM(Base):
    __tablename__ = "webhook_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_event_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False)
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


settings = get_settings()
engine = create_engine(settings.sqlite_url, future=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False, autoflush=False)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db_session() -> Session:
    return SessionLocal()


def get_or_create_session(db: Session, session_id: str) -> BuilderSessionORM:
    session = db.get(BuilderSessionORM, session_id)
    if session is None:
        now = utcnow()
        session = BuilderSessionORM(
            session_id=session_id,
            current_spec_revision_id=None,
            created_at=now,
            updated_at=now,
        )
        db.add(session)
        db.flush()
    return session


def create_revision(
    db: Session, session_id: str, spec: VoiceAgentSpec, delta_summary: dict[str, object]
) -> SpecRevisionORM:
    session = get_or_create_session(db, session_id)
    revision_id = f"rev-{uuid4().hex[:12]}"
    now = utcnow()
    revision = SpecRevisionORM(
        revision_id=revision_id,
        session_id=session_id,
        spec_snapshot=spec.model_dump_json(),
        delta_summary=json.dumps(delta_summary),
        created_at=now,
    )
    db.add(revision)
    session.current_spec_revision_id = revision_id
    session.updated_at = now
    db.flush()
    return revision


def get_latest_revision(db: Session, session_id: str) -> SpecRevisionORM | None:
    stmt = (
        select(SpecRevisionORM)
        .where(SpecRevisionORM.session_id == session_id)
        .order_by(SpecRevisionORM.created_at.desc())
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def get_revision(db: Session, revision_id: str) -> SpecRevisionORM | None:
    return db.get(SpecRevisionORM, revision_id)


def parse_revision_spec(revision: SpecRevisionORM) -> VoiceAgentSpec:
    return VoiceAgentSpec.model_validate_json(revision.spec_snapshot)


def record_browser_call_session(
    db: Session,
    *,
    browser_call_session_id: str | None = None,
    session_id: str,
    revision_id: str,
    provider: str,
    status: str,
    provider_session_id: str | None,
    error_message: str | None,
) -> BrowserCallSessionORM:
    browser_call_session = BrowserCallSessionORM(
        browser_call_session_id=browser_call_session_id or f"browser-{uuid4().hex[:12]}",
        session_id=session_id,
        revision_id=revision_id,
        provider=provider,
        status=status,
        provider_session_id=provider_session_id,
        error_message=error_message,
        created_at=utcnow(),
    )
    db.add(browser_call_session)
    db.flush()
    return browser_call_session


def is_duplicate_webhook_event(db: Session, provider: str, provider_event_key: str | None) -> bool:
    if provider_event_key is None:
        return False
    stmt = (
        select(WebhookEventORM.event_id)
        .where(
            WebhookEventORM.provider == provider,
            WebhookEventORM.provider_event_key == provider_event_key,
        )
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none() is not None


def record_webhook_event(
    db: Session,
    *,
    provider: str,
    provider_event_key: str | None,
    payload: dict[str, object],
    event_type: str,
    processing_status: str,
    result_summary: dict[str, object] | None = None,
) -> WebhookEventORM:
    event = WebhookEventORM(
        event_id=f"evt-{uuid4().hex[:12]}",
        provider=provider,
        provider_event_key=provider_event_key,
        payload=json.dumps(payload),
        event_type=event_type,
        processing_status=processing_status,
        result_summary=json.dumps(result_summary or {}),
        created_at=utcnow(),
    )
    db.add(event)
    db.flush()
    return event
