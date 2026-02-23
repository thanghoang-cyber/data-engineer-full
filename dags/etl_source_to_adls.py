"""
ETL-DAG: Source (In-Memory, Python-Variable) → Transform (Polars) → Target (ADLS Gen2).
Aktivierbar im Airflow UI; führt täglich (oder manuell) die Pipeline aus.
"""

from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator


def run_etl_sales():
    """Extrahiert Sales aus In-Memory (source_data), transformiert mit Polars, lädt nach ADLS Gen2."""
    import sys
    import os
    # Damit Airflow die Pipelines findet (falls nicht über Image-PYTHONPATH)
    sys.path.insert(0, os.environ.get("AIRFLOW_HOME", "/opt/airflow"))

    from pipelines.extract import extract_sales
    from pipelines.transform import transform_sales
    from pipelines.load import load_sales_to_adls

    df = extract_sales()
    df = transform_sales(df)
    path = load_sales_to_adls(df, partition_by_date=True)
    print(f"Geschrieben nach: {path}")
    return path


with DAG(
    dag_id="etl_source_to_adls",
    default_args={
        "owner": "data-engineering",
        "retries": 1,
        "retry_delay": __import__("datetime").timedelta(minutes=2),
    },
    description="ETL: In-Memory (A) → Polars → ADLS Gen2 (B)",
    schedule_interval="@daily",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["etl", "in_memory", "adls", "polars"],
) as dag:
    task_etl = PythonOperator(
        task_id="extract_transform_load_sales",
        python_callable=run_etl_sales,
    )
