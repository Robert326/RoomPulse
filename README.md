# RoomPulse

**Real-time IoT monitoring of university classrooms – a cloud-native application for Kubernetes**

RoomPulse monitors temperature, CO2 levels and occupancy in classrooms in real time. A sensor simulator continuously sends readings to an ingestion service, which pushes them into a Redis queue. An analysis service stores them in PostgreSQL and detects anomalies such as high CO2, overcrowded rooms or offline sensors.

A React frontend shows a live floor map with each room colored by its status, charts with historical values, and the list of active alerts. Users can mark alerts as resolved and adjust the alert thresholds.

The application is installed in Kubernetes with a Helm chart. It includes autoscaling (HPA), custom metrics collected by Prometheus, a Grafana dashboard, SLOs, alerting rules and a controlled failure scenario.

> Project developed for the Cloud Computing course.

---

## Architecture

```mermaid
flowchart LR
    SIM["Sensor Simulator<br/>virtual sensors"] -->|"HTTP POST /readings"| ING["Ingest API<br/>HPA 2-8 replicas"]
    ING -->|"push"| Q[("Redis<br/>readings queue")]
    Q -->|"consume"| ANA["Analyzer<br/>anomaly detection"]
    ANA -->|"readings + alerts"| DB[("PostgreSQL<br/>StatefulSet + PVC")]

    USER(("User")) --> FE["Frontend<br/>React"]
    FE -->|"HTTP /api"| DASH["Dashboard API"]
    DASH --> DB

    PROM["Prometheus + Grafana"] -.->|"scrape /metrics"| ING
    PROM -.-> ANA
    PROM -.-> DASH

    classDef own fill:#E1F5EE,stroke:#0F6E56,color:#085041;
    classDef ext fill:#F1EFE8,stroke:#5F5E5A,color:#444441;
    class SIM,ING,ANA,FE,DASH own;
    class Q,DB,PROM,USER ext;
```

Green = components developed by the team · Gray = existing components

## Components

| Component | Responsibility | Technology |
|---|---|---|
| `sensor-simulator` | Generates realistic readings (temperature, CO2, occupancy) for each room; also used as the traffic generator | Python |
| `ingest-api` | Receives and validates readings, pushes them to the queue; stateless, scaled with HPA | Python / FastAPI |
| `analyzer` | Consumes the queue, stores readings, applies anomaly rules and raises alerts | Python |
| `dashboard-api` | Exposes room status, history, alerts and thresholds to the frontend | Python / FastAPI |
| `frontend` | Live colored floor map, charts, alerts panel, threshold settings | React |
| PostgreSQL | Persistent storage: rooms, readings, alerts, thresholds | StatefulSet + PVC |
| Redis | Queue between ingestion and analysis | Helm dependency |

## Functional flow

1. The simulator sends a reading: `{"room": "EC105", "type": "co2", "value": 1120, "ts": "..."}`
2. `ingest-api` validates it and pushes it to the Redis queue (`202 Accepted`)
3. `analyzer` picks it up, stores it in PostgreSQL and checks it against the thresholds; if a threshold is exceeded, it creates an alert
4. `frontend` periodically fetches room status from `dashboard-api` and updates the map
5. The user marks the alert as resolved or changes thresholds from the UI

## Repository structure

```
to do
```

## Quick start

> Work in progress – full instructions will be added.

```bash
to do
```

## Team

Each member owns their components end to end (code, `Dockerfile`, `.dockerignore`, Helm templates, resource requests/limits, security context, probes and custom metrics) and is also responsible for one shared cloud area.

### Robert-Ion – data path, Kubernetes core resources and autoscaling

**Components:** `ingest-api`, `sensor-simulator`

**Cloud responsibilities:**
- Multi-stage, non-root Docker images for `ingest-api` and `sensor-simulator`, with explicit version tags
- Kubernetes `Deployment` and `Service` for `ingest-api` (2+ replicas, rolling update strategy, readiness and liveness probes, resource requests and limits, security context)
- PostgreSQL as a `StatefulSet` with a `PersistentVolumeClaim`, credentials in a `Secret`
- Redis installed as a Helm dependency
- `ConfigMap` with the room list and simulator settings
- `HorizontalPodAutoscaler` for `ingest-api` (CPU-based, 2-8 replicas)
- Load testing with `scripts/load-test.sh` and the HPA demo (scale up and scale down)
- `scripts/build.sh` for reproducible image builds
- Custom metrics: `readings_ingested_total`, `http_requests_total`, `http_request_duration_seconds`

### Catalin Giuglan – user interface and Helm lifecycle

**Components:** `frontend`, `dashboard-api`

**Cloud responsibilities:**
- Helm chart structure: `Chart.yaml`, `values.yaml`, `values-demo.yaml`, helpers
- Dedicated namespace and external access (Ingress / NodePort)
- Versioning, `helm upgrade` to a new release, `helm history`, `helm rollback`
- `scripts/smoke-test.sh`

### Artiom Pujleacov – processing and observability

**Components:** `analyzer`

**Cloud responsibilities:**
- `ServiceMonitor` and `PrometheusRule` (alerting rules)
- Grafana dashboard (provisioned through the Helm chart)
- SLI / SLO definitions and PromQL queries in `observability/queries/`
- Failure scenario: `values-incident.yaml` and `scripts/incident.sh`
- Custom metrics: `readings_processed_total`, `readings_failed_total`, `queue_length`, `active_alerts`
