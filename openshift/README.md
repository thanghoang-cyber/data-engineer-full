# Deployment auf OpenShift

Kurze Anleitung, wie du das Data-Engineering-Projekt in dein **OpenShift-Cluster** bringst. Lokal läuft alles über Docker Compose; in OpenShift laufen dieselben **Container Images**, orchestriert über OpenShift/Kubernetes-Ressourcen.

## Überblick

| Lokal (Docker Compose)     | OpenShift (Kubernetes)        |
|---------------------------|-------------------------------|
| `docker-compose.yml`      | Deployments, Services, PVCs, Secrets, ConfigMaps |
| `.env`                    | Secrets + ConfigMaps          |
| Volumes `./dags`, `./pipelines`, `./catalog` | ConfigMaps oder im Image      |
| Port 8080 → localhost     | Route → HTTPS-URL             |

## Voraussetzungen

- OpenShift-CLI (`oc`) installiert und eingeloggt: `oc login <cluster-url>`
- Rechte zum Anlegen von Projekten/Deployments im Ziel-Projekt (Namespace)
- Optional: eigene Image-Registry (z. B. OpenShift Internal Registry oder Quay), um angepasste Images zu pushen

## Option A: Off-the-Shelf Images nutzen

Die Images aus dem Docker Compose kommen von Docker Hub:

- `postgres:16-alpine` (nur für Airflow-Metadaten-DB)
- `apache/airflow:2.8.3-python3.11`

**Source (A)** ist In-Memory (Python-Variable in `pipelines/source_data.py`) – keine eigene Source-DB nötig. OpenShift kann die Images pullen (sofern der Cluster Docker Hub erreicht und ggf. ImagePullSecrets gesetzt sind). Du musst dann:

1. **Projekt anlegen**
   ```bash
   oc new-project data-engineer-full
   ```

2. **Secrets anlegen** (statt .env)
   - Airflow: DB-Connection für Airflow-Metadaten, Airflow-User/Passwort
   - Azure/ADLS: Storage Account Name, Key (oder Service Principal)

   Beispiel (Werte durch echte ersetzen oder aus Dateien lesen):
   ```bash
   oc create secret generic airflow-db-secret \
     --from-literal=sql_alchemy_conn="postgresql+psycopg2://airflow:airflow@airflow-db:5432/airflow"

   oc create secret generic adls-secret \
     --from-literal=AZURE_STORAGE_ACCOUNT_NAME=dein_storage \
     --from-literal=AZURE_STORAGE_ACCOUNT_KEY=dein_key
   ```

3. **PersistentVolumeClaims** für Airflow-DB (Daten bleiben erhalten).

4. **Deployments + Services** für:
   - `airflow-db`
   - `airflow-webserver` (mit Route)
   - `airflow-scheduler`

   DAGs und Pipeline-Code (inkl. `source_data.py`) müssen in die Airflow-Pods: entweder als **ConfigMap** (Dateien als Volume gemountet) oder in einem **eigenen Image** (Dockerfile, das z. B. `dags/` und `pipelines/` ins Airflow-Image kopiert).

5. **Route** für den Webserver, damit du die Airflow-UI per Browser erreichst.

## Option B: Eigenes Airflow-Image mit DAGs/Pipelines

Damit DAGs und `pipelines/` im Cluster verfügbar sind, ohne sie manuell als ConfigMap zu pflegen:

1. **Dockerfile** (im Projektroot oder unter `openshift/`) anlegen, z. B.:
   ```dockerfile
   FROM apache/airflow:2.8.3-python3.11
   USER root
   RUN pip install --no-cache-dir polars psycopg2-binary adlfs azure-identity azure-storage-file-datalake pyarrow pyyaml
   USER airflow
   COPY dags/ /opt/airflow/dags/
   COPY pipelines/ /opt/airflow/pipelines/
   COPY catalog/ /opt/airflow/catalog/
   ```
2. **Image bauen** (lokal oder in OpenShift mit BuildConfig) und in die **OpenShift Internal Registry** oder Quay pushen.
3. In den OpenShift-Deployments dieses Image statt `apache/airflow:2.8.3-python3.11` verwenden.

## Option C: Kompose als Einstieg

Mit [Kompose](https://kompose.io/) kannst du die `docker-compose.yml` in Kubernetes-/OpenShift-YAML umwandeln:

```bash
 kompose convert -f ../docker-compose.yml -o ./generated/
```

Danach in `generated/` prüfen und anpassen:

- **Secrets** aus `.env` per `oc create secret` anlegen und in den Deployments referenzieren (nicht Passwörter ins YAML schreiben).
- **Volumes**: Statt lokaler Pfade (`./dags`) entweder ConfigMaps verwenden oder das Image mit DAGs/Pipelines bauen (Option B).
- **PersistentVolumeClaims** für `postgres_data` und `airflow_db_data` sicherstellen.
- **Route** für den Airflow-Webserver anlegen: `oc expose svc/airflow-webserver`.

## Nächste Schritte im Repo

- In diesem Ordner können bei Bedarf konkrete YAML-Beispiele ergänzt werden (z. B. `deployment-postgres.yaml`, `deployment-airflow.yaml`, `secrets.example.yaml` ohne echte Werte).
- CI/CD (z. B. GitOps mit Argo CD oder Jenkins) kann nach Push Images bauen und in OpenShift deployen.

Wenn du möchtest, können wir als Nächstes ein minimales Set an YAML-Dateien (ein Deployment Postgres, ein Deployment Airflow inkl. Service/Route) ausarbeiten, das du mit `oc apply -f openshift/` anwenden kannst.
