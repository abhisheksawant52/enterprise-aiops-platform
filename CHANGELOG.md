# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-08

### Added

- `aiops` FastAPI service with `/health`, `/ready`, `/metrics`, `/detect`, and
  `/correlate` endpoints.
- Anomaly detectors: z-score, EWMA, and an Isolation Forest wrapper.
- Alert correlation using time windows and shared labels (union-find).
- Noise reduction via deduplication and flap suppression.
- Pydantic models for metrics, alerts, incidents, and anomaly results.
- Environment-driven configuration (`AIOPS_` prefix) and structured logging.
- Multi-stage, non-root Dockerfile plus Kubernetes manifests and a Helm chart.
- Architecture documentation, CI pipeline, pre-commit hooks, and open-source
  project files (LICENSE, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT).
