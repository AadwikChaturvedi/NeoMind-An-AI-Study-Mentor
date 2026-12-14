"""
Database initialization and SQLAlchemy session machinery.
"""
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

DB_PATH = Path(__file__).resolve().parent.parent / "neomind.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and closes it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create tables and add Phase 7 columns to existing SQLite databases."""
    from app.models import user, study_session  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # create_all does not add columns to an existing table. Add only missing
    # columns so existing study-session records remain intact.
    inspector = inspect(engine)
    if "study_sessions" not in inspector.get_table_names():
        return

    existing = {column["name"] for column in inspector.get_columns("study_sessions")}
    migrations = {
        "monitoring_enabled": "BOOLEAN NOT NULL DEFAULT 0",
        "monitoring_available": "BOOLEAN NOT NULL DEFAULT 0",
        "face_detected": "BOOLEAN",
        "emotion": "VARCHAR",
        "focus_state": "VARCHAR",
        "monitor_focus_score": "FLOAT",
        "monitor_distraction_count": "INTEGER",
        "total_distraction_time": "FLOAT",
        "total_monitored_time": "FLOAT",
    }

    with engine.begin() as connection:
        for column_name, column_type in migrations.items():
            if column_name not in existing:
                connection.execute(
                    text(f'ALTER TABLE study_sessions ADD COLUMN "{column_name}" {column_type}')
                )
