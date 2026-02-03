from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}  # Solo para SQLite
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from app.models import (
        client,
        client_location,
        loan,
        reference,
        payment,
        mora,
        crypto,
        conversation,
        user,
        receipt,
        receipt_delivery,
        cash_variance,
        dispute,
        expense,
        audit,
        batch,
        payment_allocation,
        payment_void,
        invoice,
        lottery,
        loan_request,
        reconciliation,
    )
    Base.metadata.create_all(bind=engine)

    # Lightweight migration for newly added columns (SQLite only)
    if engine.dialect.name == "sqlite":
        inspector = inspect(engine)

        def add_column_if_missing(table: str, column: str, ddl: str) -> None:
            if table not in inspector.get_table_names():
                return
            columns = [c["name"] for c in inspector.get_columns(table)]
            if column in columns:
                return
            with engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))

        add_column_if_missing("daily_batches", "route_name", "route_name VARCHAR(100)")
        add_column_if_missing("daily_batches", "cash_limit", "cash_limit FLOAT DEFAULT 0")
        add_column_if_missing("daily_batches", "cash_used", "cash_used FLOAT DEFAULT 0")
