"""Tests for the anomaly detectors."""

from aiops.detectors import EWMADetector, IsolationForestDetector, ZScoreDetector


def test_zscore_flags_obvious_spike() -> None:
    values = [10.0, 10.1, 9.9, 10.2, 10.0, 9.8, 100.0, 10.1, 9.9]
    detector = ZScoreDetector(threshold=3.0)
    anomalies = detector.detect(values)
    assert 6 in anomalies


def test_zscore_no_anomaly_on_flat_series() -> None:
    values = [5.0] * 20
    detector = ZScoreDetector(threshold=3.0)
    assert detector.detect(values) == []


def test_ewma_detects_level_shift() -> None:
    values = [1.0, 1.1, 0.9, 1.0, 1.05, 0.95, 50.0]
    detector = EWMADetector(alpha=0.3, threshold=3.0)
    anomalies = detector.detect(values)
    assert 6 in anomalies


def test_isolation_forest_detect_returns_indices() -> None:
    values = [1.0, 1.1, 0.9, 1.0, 1.2, 0.8, 25.0, 1.0, 1.1]
    detector = IsolationForestDetector(contamination=0.15, random_state=0)
    anomalies = detector.detect(values)
    assert isinstance(anomalies, list)
    assert 6 in anomalies
