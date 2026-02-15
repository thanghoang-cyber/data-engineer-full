"""Load: Schreiben nach Azure Data Lake Storage Gen2 (Target B)."""

import io
import os
from datetime import datetime
from typing import Optional

import polars as pl


def get_adls_config() -> dict:
    """Liest ADLS-Konfiguration aus Umgebungsvariablen."""
    return {
        "account_name": os.environ.get("AZURE_STORAGE_ACCOUNT_NAME", ""),
        "account_key": os.environ.get("AZURE_STORAGE_ACCOUNT_KEY"),
        "container": os.environ.get("ADLS_CONTAINER", "raw"),
        "path_prefix": os.environ.get("ADLS_PATH_PREFIX", "ingestion/postgres"),
    }


def write_to_adls(
    df: pl.DataFrame,
    path_suffix: str,
    format: str = "parquet",
    adls_config: Optional[dict] = None,
) -> str:
    """
    Schreibt ein Polars DataFrame nach ADLS Gen2 (Parquet oder CSV).
    Gibt den geschriebenen Pfad zurück.

    path_suffix: z. B. "sales/2025/01/15" (ohne führenden Slash)
    """
    config = adls_config or get_adls_config()
    container = config["container"]
    prefix = (config["path_prefix"] or "").strip("/")
    full_path = f"{prefix}/{path_suffix}".strip("/")

    try:
        import adlfs
    except ImportError:
        raise ImportError("adlfs ist erforderlich: pip install adlfs")

    fs = adlfs.AzureBlobFileSystem(
        account_name=config["account_name"],
        account_key=config.get("account_key"),
        tenant_id=os.environ.get("AZURE_TENANT_ID"),
        client_id=os.environ.get("AZURE_CLIENT_ID"),
        client_secret=os.environ.get("AZURE_CLIENT_SECRET"),
    )
    target = f"{container}/{full_path}"

    if format == "parquet":
        path_with_file = f"{target}/data.parquet"
        buf = io.BytesIO()
        df.write_parquet(buf)
        with fs.open(path_with_file, "wb") as f:
            f.write(buf.getvalue())
    elif format == "csv":
        path_with_file = f"{target}/data.csv"
        buf = io.BytesIO()
        df.write_csv(buf)
        with fs.open(path_with_file, "wb") as f:
            f.write(buf.getvalue())
    else:
        raise ValueError(f"Unbekanntes Format: {format}")

    return path_with_file


def load_sales_to_adls(
    df: pl.DataFrame,
    partition_by_date: bool = True,
    adls_config: Optional[dict] = None,
) -> str:
    """
    Schreibt Sales-DataFrame nach ADLS (Parquet).
    Wenn partition_by_date und Spalte 'date' vorhanden: Pfad inkl. Datum.
    """
    if partition_by_date and "date" in df.columns and not df.is_empty():
        first_date = df["date"][0]
        year, month, day = first_date.year, first_date.month, first_date.day
        path_suffix = f"sales/year={year}/month={month:02d}/day={day:02d}"
    else:
        path_suffix = f"sales/run_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    return write_to_adls(df, path_suffix, format="parquet", adls_config=adls_config)
