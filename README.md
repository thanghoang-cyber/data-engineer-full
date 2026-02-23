# Data Engineering Full Project

Data-Engineering-Projekt: **Daten von A (In-Memory, Python-Variable) nach B (ADLS Gen2)** mit Transformation via **Python/Polars** (oder PySpark), orchestriert durch **Apache Airflow**. Infrastruktur: **Container** (lokal Docker, produktiv OpenShift). Keine Datenbank für die Quelle – die „Tabelle“ Sales liegt in einer Python-Variable und wird per Python/Polars gelesen.

## Architektur (Überblick)

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Source (A)     │     │  Airflow         │     │  Target (B)     │
│  In-Memory      │────▶│  DAGs + Polars   │────▶│  ADLS Gen2      │
│  (Python-Var.)  │     │  (Container)     │     │  (Azure)        │
└─────────────────┘     └──────────────────┘     └─────────────────┘
```

- **A**: In-Memory – Sales-Daten in `pipelines/source_data.py` (Variable `SALES_DATA`), Zugriff per `extract_sales()` → Polars DataFrame
- **Transformation**: Python mit Polars (optional PySpark) in Airflow-Tasks
- **B**: Azure Data Lake Storage Gen2 (Parquet/CSV)
- **Orchestrierung**: Apache Airflow (Container)
- **Infrastruktur**: Docker Compose (lokal), OpenShift-ready (Container Images)

## Voraussetzungen

- Docker & Docker Compose
- (Optional) OpenShift CLI für Deployment
- Azure: Storage Account mit Data Lake Gen2, Service Principal oder Connection String für ADLS

## Schnellstart (lokal)

**Vorher:** Docker Desktop starten (unter macOS/Windows). Ohne laufenden Docker-Daemon schlägt `docker compose up` mit „Cannot connect to the Docker daemon“ fehl.

1. **Umgebung anlegen**
   ```bash
   cp .env.example .env
   # .env anpassen: AIRFLOW_*, AZURE_* (ADLS Gen2)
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
├── docker-compose.yml       # Lokale Services: Airflow (keine Source-DB)
├── requirements.txt         # Python-Abhängigkeiten (Pipelines + Airflow)
├── catalog/                 # Datenkatalog (YAML-Datenprodukte)
│   ├── README.md
│   ├── _schema.yaml
│   └── data_products/
│       └── sales.yaml       # Beschreibung Sales inkl. Quelle, Ziel, Lineage
├── dags/                    # Airflow DAGs
│   └── etl_source_to_adls.py
├── pipelines/               # ETL-Logik (Polars, ADLS)
│   ├── __init__.py
│   ├── source_data.py       # Source (A): Sales-Daten als Python-Variable
│   ├── extract.py           # Lesen aus In-Memory (source_data)
│   ├── transform.py         # Transformation mit Polars
│   └── load.py              # Schreiben nach ADLS Gen2
├── openshift/               # OpenShift-Deployment (optional)
│   └── (Templates/ConfigMaps)
└── tests/
    └── (Unit-/Integrationstests)
```

## Container-Konzept und Docker Compose

### Was sind Container?

Ein **Container** ist eine abgeschottete Laufzeitumgebung: deine Anwendung plus alles, was sie braucht (Runtime, Bibliotheken), in einem Paket. Es läuft überall gleich – auf deinem Laptop, auf einem Server, in OpenShift. Kein „bei mir funktioniert es, auf dem Server nicht“.

- **Image**: Bauanleitung + Dateisystem (z. B. `postgres:16-alpine`, `apache/airflow:2.8.3-python3.11`). Wird aus einem Registry gezogen (Docker Hub, Quay, …).
- **Container**: Eine laufende Instanz eines Images. Mehrere Container können parallel laufen und sich über ein Netzwerk ansprechen.

### Was macht die `docker-compose.yml`?

**Docker Compose** beschreibt **alle Services** deines Projekts in einer Datei: welche Images, mit welchen Umgebungsvariablen, Volumes und Ports, und in welcher Reihenfolge sie starten. Ein Befehl (`docker compose up -d`) startet die ganze Umgebung.

| Service         | Image                          | Aufgabe |
|-----------------|---------------------------------|--------|
| **airflow-db**  | postgres:16-alpine              | Interne Datenbank für Airflow (Metadaten: DAGs, Runs, User). |
| **airflow-init**| apache/airflow:2.8.3-python3.11| Läuft **einmal**: installiert Python-Pakete (Polars, adlfs, …), führt `airflow db init` aus, legt den Admin-User an. |
| **airflow-webserver** | apache/airflow:2.8.3-python3.11 | Airflow-Weboberfläche. Port 8080, liest DAGs aus `./dags`, Code aus `./pipelines` und `./catalog`. |
| **airflow-scheduler** | apache/airflow:2.8.3-python3.11 | Führt die DAGs aus. Source (A) = In-Memory (`source_data.py`), Target (B) = ADLS – nur ADLS-Umgebungsvariablen nötig. |

- **Volumes**: `./dags`, `./pipelines`, `./catalog` werden in die Airflow-Container **gemountet** – Änderungen am Code sind sofort sichtbar. `airflow_db_data` ist ein persistentes Volume für die Airflow-Metadaten-DB.
- **Netzwerk**: Compose legt ein internes Netz an; die Services erreichen sich unter ihrem **Namen** (z. B. `airflow-db`).

**Kurz:** In der `docker-compose.yml` ist die **gesamte Laufzeitumgebung** für lokale Entwicklung beschrieben (ohne eigene Source-Datenbank – Quelle ist die Python-Variable in `pipelines/source_data.py`). Für Produktion/OpenShift nutzt du dieselben **Images**, aber eine andere **Orchestrierung** (OpenShift/Kubernetes statt Compose).

### Von Docker Compose zu OpenShift

OpenShift ist Kubernetes mit Zusatzfunktionen. Dort laufen ebenfalls **Container**, aber sie werden nicht über Docker Compose gesteuert, sondern über **OpenShift/Kubernetes-Ressourcen** (Deployments, Services, ConfigMaps, Secrets, ggf. Routes).

- **Gleich:** Die **Container Images** (Airflow, ggf. Postgres nur für Airflow-Metadaten) können unverändert in einer Registry liegen und von OpenShift gezogen werden.
- **Anders:** Statt einer `docker-compose.yml` brauchst du z. B.:
  - **Deployments** (welches Image, wie viele Pods, Umgebungsvariablen),
  - **Services** (interne DNS-Namen),
  - **PersistentVolumeClaims** für DB-Daten,
  - **Secrets/ConfigMaps** für Passwörter und Konfiguration (statt `.env`),
  - **Routes** für Zugriff von außen (z. B. Airflow-UI).

Mögliche Wege:

1. **Manuell:** YAML für Deployment/Service/PVC/Secret anlegen und mit `oc apply -f ...` einspielen. Siehe **`openshift/README.md`** für einen Einstieg.
2. **Helm:** Falls du Helm-Charts für Airflow/Postgres nutzt, kannst du diese im Cluster installieren und Werte (z. B. Umgebungsvariablen) über `values.yaml` übergeben.
3. **Kompose:** Tool, das eine `docker-compose.yml` in Kubernetes/OpenShift-YAML übersetzt – gut als Start, danach oft manuell nachbearbeiten (Secrets, PVCs, Images aus eigener Registry).

Wichtig für OpenShift: **Secrets** (DB-Passwörter, Azure Keys) nicht in YAML im Repo committen, sondern z. B. mit `oc create secret` anlegen oder aus einem Secret-Management (Vault, etc.) befüllen. DAGs und Pipeline-Code kannst du als **ConfigMap** oder über ein **Build** (Source-to-Image oder Dockerfile) ins Image packen und deployen.

Eine konkrete Schrittfolge für dein Projekt steht in **`openshift/README.md`**.

## Konfiguration

| Umgebung | Beschreibung |
|----------|--------------|
| `AIRFLOW_UID`, `AIRFLOW_USER`, `AIRFLOW_PASSWORD` | Airflow-Admin |
| `AZURE_STORAGE_ACCOUNT_NAME`, `AZURE_STORAGE_ACCOUNT_KEY` oder `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | Zugriff auf ADLS Gen2 (B) |
| `ADLS_CONTAINER`, `ADLS_PATH_PREFIX` | Container und Pfad im Data Lake |

Source (A) ist In-Memory – keine DB-Verbindung nötig; Daten in `pipelines/source_data.py`.

## Target (B): ADLS Gen2 einrichten

Damit die Pipeline Daten nach **Azure Data Lake Storage Gen2** schreiben kann, brauchst du einen Storage Account in Azure und die Zugangsdaten in deiner `.env`.

### 1. Im Azure Portal einloggen

- Öffne **[https://portal.azure.com](https://portal.azure.com)** und melde dich mit deinem Microsoft-/Azure-Account an.
- Falls du noch kein Abo hast: Kostenloses [Azure-Abo](https://azure.microsoft.com/free/) anlegen (u. a. 5 GB Blob Storage für 12 Monate).

### 2. Storage Account anlegen

1. Oben in der Suche **„Storage account“** eingeben → **Storage accounts** auswählen.
2. **+ Create** (Erstellen).
3. **Basics** ausfüllen:
   - **Subscription**: dein Abo
   - **Resource group**: z. B. neu anlegen: `rg-data-engineer`
   - **Storage account name**: z. B. `stdataengineerdev` (nur Kleinbuchstaben und Zahlen, global eindeutig)
   - **Region**: z. B. West Europe
   - **Performance**: Standard
   - **Redundancy**: LRS (für Dev reicht das)
4. **Wichtig für ADLS Gen2:** Auf **Advanced** gehen und:
   - **Hierarchical namespace** auf **Enable** stellen.  
   Das macht aus dem normalen Blob-Storage einen **Data Lake Storage Gen2**-Account.
5. Rest ggf. auf Standard lassen, dann **Review** → **Create**.

### 3. Container („Filesystem“) anlegen

1. Nach dem Erstellen: Resource öffnen (oder über **Go to resource**).
2. Links unter **Data storage** → **Containers**.
3. **+ Container** → Name z. B. **`raw`** (entspricht `ADLS_CONTAINER=raw` in der `.env`) → **Create**.

### 4. Zugriff für die Pipeline: Account Key (einfach für Dev/Test)

1. Im Storage Account links unter **Security + networking** → **Access keys**.
2. **Key1** (oder Key2) anzeigen: **Show** bei „Key“ klicken.
3. **Key** und den **Storage account name** (oben auf der Seite) kopieren – das sind deine Werte für die `.env`.

**Nicht** den Key in Git committen. Nur in der lokalen `.env` verwenden.

### 5. `.env` ausfüllen

In deinem Projektordner (z. B. `data_engineer_full`):

```bash
cp .env.example .env
```

In der `.env` die Azure-Zeilen anpassen:

```env
# Target (B): ADLS Gen2
AZURE_STORAGE_ACCOUNT_NAME=stdataengineerdev
AZURE_STORAGE_ACCOUNT_KEY=dein_langer_key_aus_dem_portal

ADLS_CONTAINER=raw
ADLS_PATH_PREFIX=ingestion
```

- **AZURE_STORAGE_ACCOUNT_NAME**: genau der Name des Storage Accounts (z. B. `stdataengineerdev`).
- **AZURE_STORAGE_ACCOUNT_KEY**: der angezeigte Key (Key1 oder Key2).
- **ADLS_CONTAINER**: Name des Containers, den du angelegt hast (z. B. `raw`).
- **ADLS_PATH_PREFIX**: Ordner-Prefix im Container, unter dem die Pipeline schreibt (z. B. `ingestion`).

Danach Airflow-Container neu starten, damit sie die neue `.env` laden:

```bash
docker compose down
docker compose up -d
```

Dann im Airflow-UI den DAG `etl_source_to_adls` ausführen – die Daten landen unter  
`<ADLS_CONTAINER>/<ADLS_PATH_PREFIX>/sales/...` in deinem Storage Account.

### Optional: Zugriff per Service Principal (für Produktion)

Statt Account Key kannst du einen **Service Principal** (App-Registrierung) nutzen:

1. **Azure Active Directory** → **App registrations** → **New registration** → Name vergeben, **Register**.
2. **Certificates & secrets** → **New client secret** → Wert kopieren (= `AZURE_CLIENT_SECRET`).
3. **Overview**: **Application (client) ID** (= `AZURE_CLIENT_ID`) und **Directory (tenant) ID** (= `AZURE_TENANT_ID`) notieren.
4. Beim **Storage Account** unter **Access control (IAM)** → **Add role assignment** → Rolle **Storage Blob Data Contributor** → Member = deine App (Service Principal) zuweisen.

In der `.env` dann z. B.:

```env
AZURE_STORAGE_ACCOUNT_NAME=stdataengineerdev
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...
# AZURE_STORAGE_ACCOUNT_KEY weglassen
```

Die Pipeline nutzt dann automatisch den Service Principal (siehe `pipelines/load.py` / `adlfs`).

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

## Git – Bedienungsanleitung

Kurze Anleitung, wie du Git im Alltag für dieses Projekt nutzt. Alle Befehle im Projektordner ausführen: `cd /Users/thang/data_engineer_full` (bzw. dein Pfad zum Repo).

### Status prüfen

- **Was wurde geändert? Welche Dateien sind neu/unversioniert?**
  ```bash
  git status
  ```
  Zeigt: geänderte (modified), neue (untracked) und zum Commit vorgemerkte (staged) Dateien.

- **Kurzübersicht pro Datei (geändert, gelöscht, neu)**
  ```bash
  git status -s
  ```

### Änderungen committen und pushen

1. **Dateien für den nächsten Commit vormerken (stagen)**  
   Alle geänderten und neuen Projektdateien:
   ```bash
   git add .
   ```
   Nur bestimmte Dateien:
   ```bash
   git add README.md dags/etl_source_to_adls.py pipelines/
   ```
   Ignorierte Dateien (z. B. in `.gitignore`) werden nicht hinzugefügt.

2. **Commit anlegen (Stand lokal speichern)**
   ```bash
   git commit -m "Kurze Beschreibung der Änderung"
   ```
   Beispiel:  
   `git commit -m "README: Git-Anleitung ergänzt"`

3. **Änderungen zu GitHub schicken**
   ```bash
  git push origin main
  ```
  Beim ersten Mal auf diesem Branch:  
  `git push -u origin main` (legt „main“ als Standard-Branch für `git push` fest).

**Typischer Ablauf (alles auf aktuellen Stand bringen):**
```bash
git status
git add .
git commit -m "Deine Commit-Nachricht"
git push origin main
```

### Änderungen von GitHub holen

- **Neueste Commits und Branches holen (ohne zu mergen)**
  ```bash
  git fetch origin
  ```

- **Holen und in deinen aktuellen Branch einspielen**
  ```bash
  git pull origin main
  ```
  Sinnvoll, bevor du weiterarbeitest oder pushest, wenn andere (oder du auf anderem Rechner) ins Repo pushen.

### Remote und Branch

- **Welche Remote-Repos sind eingetragen?**
  ```bash
  git remote -v
  ```
  Zeigt z. B. `origin` → `https://github.com/thanghoang-cyber/data-engineer-full.git`.

- **Auf welchem Branch bin ich?**
  ```bash
  git branch
  ```
  Aktueller Branch ist mit `*` markiert.

- **Neuen Branch anlegen und wechseln**
  ```bash
  git checkout -b feature/mein-feature
  ```
  Danach Commits wie gewohnt; pushen mit:  
  `git push -u origin feature/mein-feature`.

- **Wieder auf `main` wechseln**
  ```bash
  git checkout main
  ```

### Nützliche Zusatzbefehle

- **Letzte Commits anzeigen**
  ```bash
  git log --oneline -10
  ```

- **Änderungen einer Datei anzeigen (gegen letzten Commit)**
  ```bash
  git diff README.md
  ```

- **Staging rückgängig (Datei aus „staged“ nehmen, Änderung bleibt)**
  ```bash
  git restore --staged dateiname
  ```

- **Lokale Änderung verwerfen (Vorsicht: ungespeichert weg)**
  ```bash
  git restore dateiname
  ```

### Wichtig für dieses Projekt

- **Nicht committen:** `.env` (Secrets), `chat.txt` (steht in `.gitignore`).  
- **Immer prüfen:** Vor `git add .` einmal `git status` – dann siehst du, was ins Repo käme.

## Nächste Schritte

- [ ] Azure ADLS Gen2-Verbindung testen (z. B. mit Azurite lokal)
- [ ] Weitere DAGs für andere Tabellen/Quellen
- [ ] PySpark als Alternative zu Polars (z. B. für große Datenmengen)
- [ ] OpenShift-Templates und CI/CD

---

Viel Erfolg beim Vibe-Coden.