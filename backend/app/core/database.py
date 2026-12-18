from pathlib import Path
from typing import Generator, Tuple

from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for SQLAlchemy ORM models."""


def build_engine_and_session(database_url: str) -> Tuple[Engine, sessionmaker[Session]]:
    """Build a SQLAlchemy engine and session factory for the given database URL."""
    if database_url.startswith("sqlite:///"):
        db_path = database_url.replace("sqlite:///", "", 1)
        if db_path and db_path != ":memory:":
            Path(db_path).resolve().parent.mkdir(parents=True, exist_ok=True)

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    db_engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    return db_engine, session_factory


_default_settings = get_settings()
engine, SessionLocal = build_engine_and_session(_default_settings.DATABASE_URL)


def init_db(target_engine: Engine | None = None) -> None:
    """Create database tables if they do not exist and apply lightweight column migrations."""
    from app.models import analysis  # noqa: F401

    active_engine = target_engine or engine
    Base.metadata.create_all(bind=active_engine)

    # Lightweight migration for existing SQLite databases created before bidirectional reasons
    if active_engine.dialect.name == "sqlite":
        with active_engine.begin() as conn:
            cols = {row[1] for row in conn.execute(text("PRAGMA table_info(analysis_records)"))}
            if "scam_reasons" not in cols:
                conn.execute(text("ALTER TABLE analysis_records ADD COLUMN scam_reasons JSON NOT NULL DEFAULT '[]'"))
            if "safe_reasons" not in cols:
                conn.execute(text("ALTER TABLE analysis_records ADD COLUMN safe_reasons JSON NOT NULL DEFAULT '[]'"))


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy database session bound to the app's session factory."""
    session_factory = getattr(request.app.state, "SessionLocal", SessionLocal)
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
