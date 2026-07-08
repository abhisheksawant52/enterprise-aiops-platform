"""Orchestration layer tying detection, correlation, and noise reduction together."""

from __future__ import annotations

from collections.abc import Sequence

from .config import Settings, get_settings
from .correlation import AlertCorrelator
from .detectors import Detector, EWMADetector, IsolationForestDetector, ZScoreDetector
from .models import Alert, AnomalyResult, Incident, MetricSeries
from .noise_reduction import NoiseReducer


class AIOpsService:
    """High-level façade over the AIOps building blocks.

    The service wires detectors, the alert correlator, and the noise reducer
    using the supplied :class:`Settings`, exposing coarse operations that the
    API and batch jobs can call.

    Args:
        settings: Optional settings override; defaults to :func:`get_settings`.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._detectors: dict[str, Detector] = {
            "zscore": ZScoreDetector(threshold=self.settings.anomaly_zscore_threshold),
            "ewma": EWMADetector(
                alpha=self.settings.ewma_alpha,
                threshold=self.settings.anomaly_zscore_threshold,
            ),
            "isolation_forest": IsolationForestDetector(),
        }
        self.correlator = AlertCorrelator(
            window_seconds=self.settings.correlation_window_seconds
        )
        self.noise_reducer = NoiseReducer(
            dedup_window_seconds=self.settings.dedup_window_seconds
        )

    @property
    def available_detectors(self) -> list[str]:
        """Names of the detectors registered with the service."""
        return sorted(self._detectors)

    def detect(self, series: MetricSeries, detector: str = "zscore") -> AnomalyResult:
        """Run a named detector over a metric series.

        Args:
            series: The metric series to analyse.
            detector: Detector name; one of :attr:`available_detectors`.

        Returns:
            An :class:`AnomalyResult` describing the anomalies found.

        Raises:
            KeyError: If ``detector`` is not registered.
        """
        if detector not in self._detectors:
            raise KeyError(f"unknown detector: {detector}")
        impl = self._detectors[detector]
        values = series.values()
        indices = impl.detect(values)
        scores = impl.score(values)
        return AnomalyResult(
            metric=series.metric,
            detector=detector,
            anomaly_indices=indices,
            scores=scores,
        )

    def correlate(self, alerts: Sequence[Alert], *, reduce_noise: bool = True) -> list[Incident]:
        """Optionally reduce noise, then correlate alerts into incidents.

        Args:
            alerts: The raw alerts to process.
            reduce_noise: When True, apply noise reduction before correlation.

        Returns:
            The resulting incidents.
        """
        working = self.noise_reducer.reduce(alerts) if reduce_noise else list(alerts)
        return self.correlator.correlate(working)


__all__ = ["AIOpsService"]
