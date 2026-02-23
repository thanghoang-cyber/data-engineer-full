"""
Source-Daten (A): In-Memory – keine Datenbank.
Die „Tabelle“ Sales liegt als Python-Variable vor und wird per Python (Polars) gelesen.
"""

import polars as pl

# Sales-Daten als Liste von Zeilen (entspricht der ehemaligen Tabelle public.sales).
# Erweiterbar durch weitere Einträge oder weitere Variablen (z. B. PRODUCTS_DATA).
SALES_DATA = [
    {"id": 1, "product_id": 101, "amount": 99.50, "sold_at": "2025-01-15T10:00:00+01:00", "region": "EU"},
    {"id": 2, "product_id": 102, "amount": 149.00, "sold_at": "2025-01-15T11:30:00+01:00", "region": "US"},
    {"id": 3, "product_id": 103, "amount": 49.99, "sold_at": "2025-01-16T09:00:00+01:00", "region": "EU"},
    {"id": 4, "product_id": 101, "amount": 199.00, "sold_at": "2025-01-16T14:00:00+01:00", "region": "EU"},
    {"id": 5, "product_id": 104, "amount": 299.99, "sold_at": "2025-01-17T08:00:00+01:00", "region": "APAC"},
]


def get_sales_df() -> pl.DataFrame:
    """Gibt die Sales-Daten als Polars DataFrame zurück (typisiert, sold_at als Datetime)."""
    df = pl.DataFrame(SALES_DATA)
    return df.with_columns(pl.col("sold_at").str.to_datetime(time_zone="UTC"))
