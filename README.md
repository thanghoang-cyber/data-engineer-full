# Data Engineering Full Project

Data-Engineering-Projekt: **Daten von A (PostgreSQL) nach B (ADLS Gen2)** mit Transformation via **Python/Polars** (oder PySpark), orchestriert durch **Apache Airflow**. Infrastruktur: **Container** (lokal Docker, produktiv OpenShift).

## Architektur (Überblick)

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Source (A)     │     │  Airflow         │     │  Target (B)     │
│  PostgreSQL     │────▶│  DAGs + Polars   │────▶│  ADLS Gen2      │
│  (Container)    │     │  (Container)     │     │  (Azure)        │
└─────────────────┘     └──────────────────┘     └─────────────────┘
```

- **A**: PostgreSQL-Datenbank (in diesem Repo per Docker bereitgestellt)
- **Transformation**: Python mit Polars (optional PySpark) in Airflow-Tasks
- **B**: Azure Data Lake Storage Gen2 (Parquet/CSV)
- **Orchestrierung**: Apache Airflow (Container)
- **Infrastruktur**: Docker Compose (lokal), OpenShift-ready (Container Images)

## Voraussetzungen

- Docker & Docker Compose
- (Optional) OpenShift CLI für Deployment
- Azure: Storage Account mit Data Lake Gen2, Service Principal oder Connection String für ADLS

## Schnellstart (lokal)

1. **Umgebung anlegen**
   ```bash
   cp .env.example .env
   # .env anpassen: POSTGRES_*, AIRFLOW_*, AZURE_* (ADLS Gen2)
   ```

2. **Container starten**
   ```bash
   docker compose up -d
   ```

3. **Airflow UI**
   - URL: http://localhost:8080  
   - Login: `airflow` / `airflow` (siehe `.env`)

4. **DAG aktivieren**
   - Im Airflow UI den DAG `etl_source_to_adls` aktivieren und einmal triggern.

## Projektstruktur

```
.
├── README.md                 # Diese Datei
├── .env.example              # Beispiel-Umgebungsvariablen
├── docker-compose.yml       # Lokale Services: Postgres, Airflow
├── requirements.txt         # Python-Abhängigkeiten (Pipelines + Airflow)
├── catalog/                 # Datenkatalog (YAML-Datenprodukte)
│   ├── README.md
│   ├── _schema.yaml
│   └── data_products/
│       └── sales.yaml       # Beschreibung Sales inkl. Quelle, Ziel, Lineage
├── dags/                    # Airflow DAGs
│   └── etl_source_to_adls.py
├── pipelines/               # Gemeinsame ETL-Logik (Polars, ADLS)
│   ├── __init__.py
│   ├── extract.py           # Lesen aus PostgreSQL
│   ├── transform.py         # Transformation mit Polars
│   └── load.py              # Schreiben nach ADLS Gen2
├── sql/                     # DB-Schema und Seed-Daten
│   ├── 01_schema.sql
│   └── 02_seed.sql
├── openshift/               # OpenShift-Deployment (optional)
│   └── (Templates/ConfigMaps)
└── tests/
    └── (Unit-/Integrationstests)
```

## Konfiguration

| Umgebung | Beschreibung |
|----------|--------------|
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Verbindung zur Source-DB (A) |
| `AIRFLOW_UID`, `AIRFLOW_USER`, `AIRFLOW_PASSWORD` | Airflow-Admin |
| `AZURE_STORAGE_ACCOUNT_NAME`, `AZURE_STORAGE_ACCOUNT_KEY` oder `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | Zugriff auf ADLS Gen2 (B) |
| `ADLS_CONTAINER`, `ADLS_PATH_PREFIX` | Container und Pfad im Data Lake |

## Datenkatalog

Unter **`catalog/`** liegt ein YAML-basierter Datenkatalog. Jedes Datenprodukt hat eine Datei unter `catalog/data_products/<id>.yaml` mit Quelle (Schema, Tabelle, Spalten), Ziel (ADLS-Pfad, Format) und Lineage (DAG, Schedule). Die Pipeline kann den Katalog nutzen (`pipelines.catalog.get_data_product("sales")`). Details: siehe **`catalog/README.md`**.

## Mit GitHub verbinden

1. **Neues Repository auf GitHub anlegen**  
   Auf [github.com](https://github.com) → **New repository**, Name z. B. `data-engineer-full`. **Ohne** README/.gitignore initialisieren.

2. **Remote hinzufügen und pushen**
   ```bash
   cd /Users/thang/data_engineer_full
   git remote add origin https://github.com/thanghoang-cyber/data-engineer-full.git
   git branch -M main
   git push -u origin main
   ```
   Ersetze `DEIN_USERNAME` durch deinen GitHub-Benutzernamen.

3. **Mit SSH:**  
   `git remote add origin git@github.com:DEIN_USERNAME/data-engineer-full.git`  
   Dann `git push -u origin main`.

## Nächste Schritte

- [ ] Azure ADLS Gen2-Verbindung testen (z. B. mit Azurite lokal)
- [ ] Weitere DAGs für andere Tabellen/Quellen
- [ ] PySpark als Alternative zu Polars (z. B. für große Datenmengen)
- [ ] OpenShift-Templates und CI/CD

---

Viel Erfolg beim Vibe-Coden.