# Datenkatalog

YAML-basierter **Datenkatalog** für Datenprodukte. Jedes Datenprodukt ist in einer eigenen YAML-Datei beschrieben und mit **Quelle (Schema/Tabelle), Ziel (ADLS-Pfad) und Pipeline (DAG/Tasks)** verbunden.

## Struktur

```
catalog/
├── README.md           # Diese Datei
├── _schema.yaml        # Optionale Beschreibung der Katalog-Metadaten
└── data_products/     # Ein YAML pro Datenprodukt
    └── sales.yaml
```

## Datenprodukt-YAML

Jede Datei unter `data_products/*.yaml` beschreibt ein Datenprodukt mit:

| Abschnitt   | Inhalt |
|------------|--------|
| **id, name, description** | Identifikation und Beschreibung |
| **owner, version** | Verantwortung, Version |
| **source** | Quellsystem (z. B. Postgres), Schema, Tabelle, **Spalten** (abgestimmt mit `sql/`) |
| **target** | Zielsystem (ADLS Gen2), Format, Pfad-Template |
| **lineage** | DAG-ID, Task, Schedule, Referenz auf Extract/Transform/Load-Module |
| **quality** (optional) | Freshness, Criticality |

Die Felder sind so gewählt, dass die Pipeline (z. B. `pipelines/catalog.py`) daraus **Quell-Tabelle und Ziel-Pfad** auslesen kann – der Katalog ist die Single Source of Truth für Metadaten.

## Nutzung in der Pipeline

```python
from pipelines.catalog import get_data_product

product = get_data_product("sales")
# product["source"]["table"]   → "sales"
# product["source"]["schema"]   → "public"
# product["target"]["format"]  → "parquet"
# product["lineage"]["dag_id"] → "etl_source_to_adls"
```

Neue Datenprodukte: YAML unter `data_products/<id>.yaml` anlegen, dann in einem DAG oder Task `get_data_product("<id>")` nutzen und Extract/Load damit steuern.
