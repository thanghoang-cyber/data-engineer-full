"""Transform: Transformation mit Polars."""

import polars as pl


def transform_sales(df: pl.DataFrame) -> pl.DataFrame:
    """
    Bereinigt und bereichert die Sales-Daten (Beispiel-Transformation).
    - Spalten-Normalisierung
    - Aggregation/Anreicherung nach Bedarf
    """
    if df.is_empty():
        return df

    return (
        df
        .with_columns(
            pl.col("sold_at").dt.convert_time_zone("UTC").alias("sold_at_utc"),
            (pl.col("amount") * 1.0).alias("amount_decimal"),
        )
        .with_columns(
            pl.col("sold_at_utc").dt.date().alias("date"),
        )
        .sort("sold_at")
    )


def transform_generic(df: pl.DataFrame) -> pl.DataFrame:
    """Generische leichte Transformation (z. B. Typen, Trim)."""
    return df
