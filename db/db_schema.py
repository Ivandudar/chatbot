# db_schema.py
import os
from datetime import datetime
from contextlib import contextmanager

from sqlalchemy import (
    create_engine, MetaData, Table, Column, Integer, String, Text,
    ForeignKey, UniqueConstraint, DateTime
)
from sqlalchemy.engine import Engine

PG_USER = os.getenv("PG_USER", "postgres")
PG_PASSWORD = os.getenv("PG_PASSWORD", "postgres")
PG_PORT = os.getenv("PG_PORT", "5432")
PG_DB = os.getenv("PG_DB", "pharmesol")

CONNECTION_STRING = f"postgresql://{PG_USER}:{PG_PASSWORD}@localhost:{PG_PORT}/{PG_DB}"

metadata = MetaData()

pharmacies = Table(
    "pharmacies",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("external_id", Integer, nullable=False, unique=True, index=True),  # id від API
    Column("name", String(255), nullable=False),
    Column("phone", String(64)),
    Column("email", String(255)),
    Column("city", String(128)),
    Column("state", String(8)),
    Column("last_seen", DateTime, default=datetime.utcnow, nullable=False),
)

prescriptions = Table(
    "prescriptions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("pharmacy_id", Integer, ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False),
    Column("drug", String(255), nullable=False),
    Column("count", Integer, nullable=False, default=0),
    UniqueConstraint("pharmacy_id", "drug", name="uix_pharmacy_drug"),
)

conversation_table = Table(
    "conversation_history",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("created_at", DateTime, default=datetime.utcnow),
    Column("question", Text, nullable=False),
    Column("answer", Text, nullable=False),
)

def get_engine() -> Engine:
    return create_engine(CONNECTION_STRING, future=True)

def create_tables():
    engine = get_engine()
    metadata.create_all(engine)
    print("Tables created/verified.")

@contextmanager
def get_conn():
    """Контекстний менеджер для підключення до БД."""
    engine = get_engine()
    conn = engine.connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()