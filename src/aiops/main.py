"""FastAPI application exposing the AIOps platform.

Endpoints:

* ``GET  /health``   — liveness probe.
* ``GET  /ready``    — readiness probe.
* ``GET  /metrics``  — Prometheus metrics exposition.
* ``POST /detect``   — run anomaly detection on a metric series.
* ``POST /correlate``— correlate alerts into incidents.
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from pydantic import BaseModel, Field

from . import __version__
from .config import get_settings
from .logging_config import configure_logging, get_logger
from .models import Alert, AnomalyResult, Incident, MetricSeries
from .service import AIOpsService

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)

DETECT_REQUESTS = Counter("aiops_detect_requests_total", "Number of /detect requests")
CORRELATE_REQUESTS = Counter(
    "aiops_correlate_requests_total", "Number of /correlate requests"
)

app = FastAPI(
    title="Enterprise AIOps Platform",
    version=__version__,
    description="Anomaly detection, alert correlation, and noise reduction.",
)
service = AIOpsService(settings)


class DetectRequest(BaseModel):
    """Request body for the ``/detect`` endpoint."""

    series: MetricSeries = Field(..., description="Metric series to analyse.")
    detector: Literal["zscore", "ewma", "isolation_forest"] = Field(
        default="zscore", description="Detector to use."
    )


class CorrelateRequest(BaseModel):
    """Request body for the ``/correlate`` endpoint."""

    alerts: list[Alert] = Field(default_factory=list, description="Alerts to correlate.")
    reduce_noise: bool = Field(default=True, description="Apply noise reduction first.")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    """Readiness probe."""
    return {"status": "ready", "detectors": ",".join(service.available_detectors)}


@app.get("/metrics")
def metrics() -> Response:
    """Expose Prometheus metrics."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/detect", response_model=AnomalyResult)
def detect(request: DetectRequest) -> AnomalyResult:
    """Run anomaly detection on a metric series."""
    DETECT_REQUESTS.inc()
    try:
        return service.detect(request.series, detector=request.detector)
    except KeyError as exc:  # pragma: no cover - guarded by request schema
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/correlate", response_model=list[Incident])
def correlate(request: CorrelateRequest) -> list[Incident]:
    """Correlate alerts into incidents."""
    CORRELATE_REQUESTS.inc()
    return service.correlate(request.alerts, reduce_noise=request.reduce_noise)


def run() -> None:
    """Entry point for the ``aiops`` console script."""
    import uvicorn

    uvicorn.run(
        "aiops.main:app",
        host="0.0.0.0",  # noqa: S104 - container listens on all interfaces
        port=8000,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":  # pragma: no cover
    run()
