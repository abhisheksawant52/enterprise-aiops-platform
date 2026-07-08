"""Pydantic data models shared across the AIOps platform."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MetricPoint(BaseModel):
    """A single timestamped metric sample."""

    timestamp: datetime = Field(..., description="Sample timestamp (UTC).")
    value: float = Field(..., description="Observed metric value.")


class MetricSeries(BaseModel):
    """An ordered series of metric points for a single metric."""

    metric: str = Field(..., description="Metric name, e.g. 'node_cpu_seconds'.")
    labels: dict[str, str] = Field(
        default_factory=dict, description="Label set identifying the series."
    )
    points: list[MetricPoint] = Field(default_factory=list, description="Ordered samples.")

    def values(self) -> list[float]:
        """Return the raw values in series order."""
        return [p.value for p in self.points]


class Alert(BaseModel):
    """A single alert emitted by a monitoring system."""

    id: str = Field(..., description="Stable alert identifier.")
    name: str = Field(..., description="Alert rule name.")
    timestamp: datetime = Field(..., description="When the alert fired (UTC).")
    severity: str = Field(default="warning", description="Alert severity.")
    labels: dict[str, str] = Field(
        default_factory=dict, description="Labels used for correlation and dedup."
    )
    annotations: dict[str, str] = Field(
        default_factory=dict, description="Human-readable annotations."
    )


class Incident(BaseModel):
    """A group of correlated alerts treated as a single incident."""

    id: str = Field(..., description="Incident identifier.")
    alerts: list[Alert] = Field(default_factory=list, description="Member alerts.")
    started_at: datetime = Field(..., description="Earliest member alert time.")
    labels: dict[str, str] = Field(
        default_factory=dict, description="Labels shared across member alerts."
    )

    @property
    def size(self) -> int:
        """Number of alerts folded into this incident."""
        return len(self.alerts)


class AnomalyResult(BaseModel):
    """The outcome of running an anomaly detector over a series."""

    metric: str = Field(..., description="Metric the result refers to.")
    detector: str = Field(..., description="Detector name that produced the result.")
    anomaly_indices: list[int] = Field(
        default_factory=list, description="Indices of anomalous points in the series."
    )
    scores: list[float] = Field(
        default_factory=list, description="Per-point anomaly scores."
    )

    @property
    def anomaly_count(self) -> int:
        """Number of anomalous points detected."""
        return len(self.anomaly_indices)
