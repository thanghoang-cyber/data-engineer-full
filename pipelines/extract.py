"""Extract: Lesen aus In-Memory-Quelle (Python-Variable). Keine Datenbank."""

import polars as pl

from pipelines.source_data import get_sales_df


def extract_sales() -> pl.DataFrame:
    """Liest die Sales-Daten aus der Python-Variable (source_data.SALES_DATA)."""
    return get_sales_df()
