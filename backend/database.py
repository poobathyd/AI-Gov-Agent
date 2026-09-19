import os
import pathlib

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

# Load backend/.env into the environment (if present) before reading any settings.
# This module is imported first by main.py and seed.py, so it covers the whole app.
try:
    from dotenv import load_dotenv
    load_dotenv(pathlib.Path(__file__).parent / ".env")
except ImportError:
    pass

# Defaults to SQLite so you can run with zero setup.
# For Postgres: set DATABASE_URL=postgresql://postgres:devpass@localhost:5432/aigov
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./aigov.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema():
    """Add new columns/indexes on an existing SQLite DB (create_all will not ALTER)."""
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    if "responses" not in tables:
        return
    cols = {c["name"] for c in insp.get_columns("responses")}
    alters = []
    if "comment" not in cols:
        alters.append("ALTER TABLE responses ADD COLUMN comment TEXT")
    if "evidence_path" not in cols:
        alters.append("ALTER TABLE responses ADD COLUMN evidence_path VARCHAR(300)")
    if "evidence_name" not in cols:
        alters.append("ALTER TABLE responses ADD COLUMN evidence_name VARCHAR(200)")
    if "answered_at" not in cols:
        alters.append("ALTER TABLE responses ADD COLUMN answered_at DATETIME")
    dialect = engine.dialect.name
    with engine.begin() as conn:
        for sql in alters:
            conn.execute(text(sql))
        if dialect == "sqlite":
            conn.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_responses_assessment_qid "
                "ON responses (assessment_id, qid)"
            ))
