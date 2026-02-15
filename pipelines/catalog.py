"""
Datenkatalog: YAML-Datenprodukte laden und für die Pipeline bereitstellen.
Verbindet Katalog (catalog/data_products/*.yaml) mit Extract/Load.
"""

import os
from pathlib import Path
from typing import Any, Optional

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore


def _catalog_root() -> Path:
    """Stammverzeichnis des Katalogs (catalog/)."""
    # In Airflow-Container: AIRFLOW_HOME=/opt/airflow, catalog dort gemountet
    env_root = os.environ.get("AIRFLOW_HOME") or os.environ.get("CATALOG_ROOT")
    if env_root:
        return Path(env_root) / "catalog"
    # Lokal: Projektroot = parent von pipelines
    root = Path(__file__).resolve().parent.parent
    return root / "catalog"


def get_data_product(product_id: str) -> dict[str, Any]:
    """
    Lädt ein Datenprodukt aus dem Katalog (catalog/data_products/<id>.yaml).
    Gibt das komplette YAML als Dictionary zurück.
    """
    if yaml is None:
        raise ImportError("PyYAML benötigt: pip install pyyaml")

    catalog_dir = _catalog_root() / "data_products"
    path = catalog_dir / f"{product_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Datenprodukt '{product_id}' nicht gefunden: {path}")

    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_source_config(product_id: str) -> dict[str, Any]:
    """Gibt die Quell-Konfiguration (Schema, Tabelle, ggf. Spalten) für ein Datenprodukt zurück."""
    product = get_data_product(product_id)
    return product.get("source", {})


def get_target_config(product_id: str) -> dict[str, Any]:
    """Gibt die Ziel-Konfiguration (Format, Pfad-Template) für ein Datenprodukt zurück."""
    product = get_data_product(product_id)
    return product.get("target", {})


def list_data_products() -> list[str]:
    """Listet alle Datenprodukt-IDs (YAML-Dateinamen ohne .yaml) auf."""
    catalog_dir = _catalog_root() / "data_products"
    if not catalog_dir.exists():
        return []
    return [f.stem for f in catalog_dir.glob("*.yaml")]
