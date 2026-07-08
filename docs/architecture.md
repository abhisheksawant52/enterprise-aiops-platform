# Architecture

The Enterprise AIOps Platform ingests metric time series and alerts from
observability sources, reduces noise, detects anomalies, and correlates related
alerts into a small number of actionable incidents.

## Data flow

```mermaid
flowchart LR
    subgraph Sources
        M[Metric series]
        A[Raw alerts]
    end
    M --> ING[Ingestion / API]
    A --> ING
    ING --> DET[Detectors\nZScore / EWMA / IsolationForest]
    ING --> NR[Noise reduction\ndedup + flap suppression]
    NR --> COR[Alert correlation\ntime window + shared labels]
    DET --> RES[Anomaly results]
    COR --> INC[Incidents]
    RES --> API[(REST API)]
    INC --> API
    PROM[Prometheus] -. scrape /metrics .-> API
```

## Components

| Component | Module | Responsibility |
| --- | --- | --- |
| Configuration | `aiops.config` | Environment-driven settings (`AIOPS_` prefix). |
| Logging | `aiops.logging_config` | Structured JSON logging via structlog. |
| Models | `aiops.models` | Pydantic schemas: metrics, alerts, incidents, results. |
| Detectors | `aiops.detectors` | Z-score, EWMA, and Isolation Forest anomaly detectors. |
| Correlation | `aiops.correlation` | Union-find grouping of related alerts into incidents. |
| Noise reduction | `aiops.noise_reduction` | Deduplication and flap suppression. |
| Service | `aiops.service` | Orchestrates detectors, correlation, and noise reduction. |
| API | `aiops.main` | FastAPI app exposing health, metrics, detect, correlate. |

## Detection strategies

- **Z-score** — flags points whose deviation from the mean exceeds a configurable
  number of standard deviations. Cheap, good for roughly stationary signals.
- **EWMA** — tracks an exponentially weighted moving average and flags large
  residuals, adapting to slow drift while catching sudden shifts.
- **Isolation Forest** — an unsupervised sklearn model that isolates outliers;
  useful when the distribution is not well described by a single mean/variance.

## Correlation and noise reduction

Correlation groups alerts that fire within `AIOPS_CORRELATION_WINDOW_SECONDS` and
share correlation labels, using a union-find structure so transitively related
alerts collapse into one incident. Before correlation, noise reduction suppresses
flapping sources and deduplicates identical alerts within
`AIOPS_DEDUP_WINDOW_SECONDS`.

## Deployment

The service is packaged as a multi-stage, non-root container image published to
`ghcr.io/abhisheksawant52/enterprise-aiops-platform` and listens on port `8000`.
Plain Kubernetes manifests live under [`deploy/k8s/`](../deploy/k8s) and a Helm
chart under [`deploy/helm/`](../deploy/helm). Prometheus scrapes the `/metrics`
endpoint using the pod annotations set on the deployment.
