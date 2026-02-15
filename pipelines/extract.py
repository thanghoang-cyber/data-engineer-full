"""Extract: Lesen aus PostgreSQL (Source A)."""

import os
from typing import Optional

import polars as pl


def get_source_connection_string() -> str:
    """Baut die PostgreSQL-Connection-URL aus Umgebungsvariablen."""
    host = os.environ.get("POSTGRES_HOST", "postgres")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ.get("POSTGRES_DB", "source_db")
    user = os.environ.get("POSTGRES_USER", "source_user")
    password = os.environ.get("POSTGRES_PASSWORD", "change_me_source_secret")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def extract_table(
    table: str,
    connection_string: Optional[str] = None,
    schema: str = "public",
) -> pl.DataFrame:
    """
    Liest eine Tabelle aus PostgreSQL und gibt ein Polars DataFrame zurück.
    """
    conn = connection_string or get_source_connection_string()
    full_table = f'"{schema}"."{table}"' if schema else f'"{table}"'
    query = f'SELECT * FROM {full_table}'
    return pl.read_database_uri(query, conn)


def extract_sales(connection_string: Optional[str] = None) -> pl.DataFrame:
    """Beispiel: Liest die Tabelle public.sales."""
    return extract_table("sales", connection_string=connection_string, schema="public")
