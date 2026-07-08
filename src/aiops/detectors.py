"""Anomaly detectors for metric time series.

Each detector exposes a small, consistent interface:

* ``fit(values)`` — learn any required statistics from a training window.
* ``score(values)`` — return a per-point anomaly score.
* ``detect(values)`` — return the indices of points flagged as anomalous.

Detectors are intentionally lightweight and dependency-minimal so they can run
inline in the request path as well as in batch jobs.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np
from sklearn.ensemble import IsolationForest


@runtime_checkable
class Detector(Protocol):
    """Common interface implemented by all anomaly detectors."""

    name: str

    def fit(self, values: list[float]) -> "Detector":
        """Fit the detector on a training window."""
        ...

    def score(self, values: list[float]) -> list[float]:
        """Return a per-point anomaly score."""
        ...

    def detect(self, values: list[float]) -> list[int]:
        """Return indices of anomalous points."""
        ...


def _as_array(values: list[float]) -> np.ndarray:
    """Convert a list of floats to a 1-D float array."""
    return np.asarray(values, dtype=float)


class ZScoreDetector:
    """Flag points whose absolute z-score exceeds a threshold.

    Args:
        threshold: Absolute z-score above which a point is anomalous.
    """

    name = "zscore"

    def __init__(self, threshold: float = 3.0) -> None:
        self.threshold = threshold
        self._mean: float = 0.0
        self._std: float = 1.0

    def fit(self, values: list[float]) -> "ZScoreDetector":
        """Learn the mean and standard deviation of the training window."""
        arr = _as_array(values)
        self._mean = float(arr.mean()) if arr.size else 0.0
        std = float(arr.std()) if arr.size else 0.0
        self._std = std if std > 0 else 1.0
        return self

    def score(self, values: list[float]) -> list[float]:
        """Return the absolute z-score of each point."""
        arr = _as_array(values)
        return list(np.abs((arr - self._mean) / self._std))

    def detect(self, values: list[float]) -> list[int]:
        """Return indices whose z-score exceeds the threshold.

        The detector self-fits when it has not been fitted, making it usable
        on a single series without a separate training call.
        """
        arr = _as_array(values)
        if self._std == 1.0 and self._mean == 0.0 and arr.size:
            self.fit(values)
        scores = self.score(values)
        return [i for i, s in enumerate(scores) if s > self.threshold]


class EWMADetector:
    """Exponentially weighted moving average detector.

    Flags points that deviate from the running EWMA by more than a number of
    standard deviations of the residuals.

    Args:
        alpha: Smoothing factor in ``(0, 1]``. Higher reacts faster.
        threshold: Residual z-score above which a point is anomalous.
    """

    name = "ewma"

    def __init__(self, alpha: float = 0.3, threshold: float = 3.0) -> None:
        if not 0 < alpha <= 1:
            raise ValueError("alpha must be in (0, 1]")
        self.alpha = alpha
        self.threshold = threshold

    def _ewma(self, arr: np.ndarray) -> np.ndarray:
        """Compute the EWMA of an array."""
        ewma = np.empty_like(arr)
        if arr.size == 0:
            return ewma
        ewma[0] = arr[0]
        for i in range(1, arr.size):
            ewma[i] = self.alpha * arr[i] + (1 - self.alpha) * ewma[i - 1]
        return ewma

    def fit(self, values: list[float]) -> "EWMADetector":
        """No-op fit; the EWMA adapts online. Present for interface parity."""
        return self

    def score(self, values: list[float]) -> list[float]:
        """Return the absolute residual z-score of each point."""
        arr = _as_array(values)
        if arr.size == 0:
            return []
        residuals = arr - self._ewma(arr)
        std = float(residuals.std()) or 1.0
        return list(np.abs(residuals) / std)

    def detect(self, values: list[float]) -> list[int]:
        """Return indices whose residual z-score exceeds the threshold."""
        scores = self.score(values)
        return [i for i, s in enumerate(scores) if s > self.threshold]


class IsolationForestDetector:
    """Wrapper around scikit-learn's :class:`IsolationForest`.

    Args:
        contamination: Expected proportion of anomalies in the data.
        random_state: Seed for reproducible fitting.
    """

    name = "isolation_forest"

    def __init__(self, contamination: float = 0.05, random_state: int = 42) -> None:
        self.contamination = contamination
        self._model = IsolationForest(
            contamination=contamination, random_state=random_state
        )
        self._fitted = False

    def fit(self, values: list[float]) -> "IsolationForestDetector":
        """Fit the isolation forest on the training window."""
        arr = _as_array(values).reshape(-1, 1)
        if arr.size:
            self._model.fit(arr)
            self._fitted = True
        return self

    def score(self, values: list[float]) -> list[float]:
        """Return anomaly scores (higher is more anomalous)."""
        arr = _as_array(values).reshape(-1, 1)
        if not self._fitted:
            self.fit(values)
        if arr.size == 0:
            return []
        # decision_function: higher = more normal, so negate for anomaly score.
        return list(-self._model.decision_function(arr))

    def detect(self, values: list[float]) -> list[int]:
        """Return indices the model labels as anomalies."""
        arr = _as_array(values).reshape(-1, 1)
        if not self._fitted:
            self.fit(values)
        if arr.size == 0:
            return []
        preds = self._model.predict(arr)
        return [i for i, p in enumerate(preds) if p == -1]


__all__ = [
    "Detector",
    "ZScoreDetector",
    "EWMADetector",
    "IsolationForestDetector",
]
