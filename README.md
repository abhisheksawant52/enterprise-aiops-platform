# Enterprise AIOps Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abhisheksawant52/enterprise-aiops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/abhisheksawant52/enterprise-aiops-platform/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

An AIOps service that turns raw observability signals into a small number of
actionable incidents: it detects anomalies in metric time series, reduces alert
noise, and correlates related alerts into incidents — all behind a small FastAPI
service with Prometheus metrics.

## Overview

Operations teams drown in signals: thousands of metric series and a firehose of
alerts, most of which are duplicates, flapping, or symptoms of the same root
cause. This platform applies three complementary techniques to cut through that
noise:

1. **Anomaly detection** on metric series (z-score, EWMA, Isolation Forest).
2. **Noise reduction** to deduplicate and suppress flapping alerts.
3. **Alert correlation** to group related alerts into incidents by time window
   and shared labels.

It is aimed at platform and SRE teams who want an embeddable, dependency-light
building block rather than a monolithic observability suite.

## Architecture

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

Components:

- **Detectors** (`aiops.detectors`) — pluggable anomaly detectors with a common
  `fit` / `score` / `detect` interface.
- **Noise reduction** (`aiops.noise_reduction`) — dedup within a window and
  suppression of flapping alert identities.
- **Correlation** (`aiops.correlation`) — union-find grouping of alerts that are
  close in time and share labels.
- **Service** (`aiops.service`) — orchestrates the above using runtime settings.
- **API** (`aiops.main`) — FastAPI app with health, readiness, metrics, and the
  `detect` / `correlate` operations.

See [`docs/architecture.md`](docs/architecture.md) for a deeper walkthrough.

## Features

- Three anomaly detectors: z-score, EWMA, and an Isolation Forest wrapper.
- Alert correlation into incidents by time proximity and shared labels.
- Noise reduction: deduplication and flap suppression.
- FastAPI service with `/health`, `/ready`, `/metrics`, `/detect`, `/correlate`.
- Prometheus metrics and structured JSON logging out of the box.
- Environment-driven configuration with an `AIOPS_` prefix.
- Container image, Kubernetes manifests, and a Helm chart for deployment.

## Tech Stack

Python 3.11+ · FastAPI · Pydantic · scikit-learn · NumPy · pandas ·
prometheus-client · structlog · Uvicorn · pytest · ruff · black

## Getting Started

### Prerequisites

- Python 3.11 or 3.12
- `make` (optional, for the developer shortcuts below)

### Install

```bash
make install        # pip install -e ".[dev]"
```

### Run the service

```bash
make run            # or: aiops
# service listens on http://localhost:8000
```

### Detect anomalies

```bash
curl -s -X POST http://localhost:8000/detect \
  -H 'content-type: application/json' \
  -d '{
        "series": {
          "metric": "http_request_latency_ms",
          "labels": {"service": "checkout"},
          "points": [
            {"timestamp": "2026-07-08T12:00:00Z", "value": 100},
            {"timestamp": "2026-07-08T12:00:30Z", "value": 102},
            {"timestamp": "2026-07-08T12:01:00Z", "value": 99},
            {"timestamp": "2026-07-08T12:01:30Z", "value": 900}
          ]
        },
        "detector": "zscore"
      }'
```

The response is an `AnomalyResult` listing the anomalous point indices and their
scores.

## Project Structure

```
enterprise-aiops-platform/
├── src/aiops/
│   ├── __init__.py
│   ├── config.py            # AIOPS_ settings via pydantic-settings
│   ├── logging_config.py    # structlog JSON logging
│   ├── models.py            # pydantic models
│   ├── detectors.py         # ZScore / EWMA / IsolationForest
│   ├── correlation.py       # AlertCorrelator (union-find)
│   ├── noise_reduction.py   # dedup + flap suppression
│   ├── service.py           # orchestration façade
│   └── main.py              # FastAPI app + run() entrypoint
├── tests/                   # detectors, correlation, noise, health
├── deploy/
│   ├── k8s/                 # namespace, deployment, service
│   └── helm/                # Helm chart
├── docs/                    # architecture, ADRs, runbooks
├── ansible/ terraform/      # infrastructure automation
├── Dockerfile               # multi-stage, non-root
├── pyproject.toml
└── Makefile
```

## Configuration

All settings are read from environment variables with an `AIOPS_` prefix (see
[`.env.example`](.env.example)).

| Variable | Default | Description |
| --- | --- | --- |
| `AIOPS_SERVICE_NAME` | `aiops-platform` | Logical service name in logs/metrics. |
| `AIOPS_PROMETHEUS_URL` | `http://localhost:9090` | Prometheus base URL. |
| `AIOPS_ANOMALY_ZSCORE_THRESHOLD` | `3.0` | Z-score threshold for anomalies. |
| `AIOPS_EWMA_ALPHA` | `0.3` | EWMA smoothing factor in (0, 1]. |
| `AIOPS_CORRELATION_WINDOW_SECONDS` | `300` | Window for correlating alerts. |
| `AIOPS_DEDUP_WINDOW_SECONDS` | `60` | Window for deduplicating alerts. |
| `AIOPS_LOG_LEVEL` | `INFO` | Root log level. |

## Deployment

The service is published as a container image to
`ghcr.io/abhisheksawant52/enterprise-aiops-platform` and listens on port `8000`.

```bash
# Plain Kubernetes manifests
kubectl apply -f deploy/k8s/

# Helm
helm install aiops deploy/helm
```

Prometheus discovers the service through the pod annotations set on the
deployment and scrapes the `/metrics` endpoint.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening a pull request.

## Security

Please report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
