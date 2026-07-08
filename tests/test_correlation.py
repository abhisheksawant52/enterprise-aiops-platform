"""Tests for alert correlation."""

from datetime import datetime, timedelta

from aiops.correlation import AlertCorrelator
from aiops.models import Alert

BASE = datetime(2026, 7, 8, 12, 0, 0)


def _alert(id_: str, offset_s: int, **labels: str) -> Alert:
    return Alert(id=id_, name="HighLatency", timestamp=BASE + timedelta(seconds=offset_s), labels=labels)


def test_two_alerts_in_window_merge_into_one_incident() -> None:
    alerts = [
        _alert("a1", 0, service="checkout"),
        _alert("a2", 30, service="checkout"),
    ]
    correlator = AlertCorrelator(window_seconds=300)
    incidents = correlator.correlate(alerts)
    assert len(incidents) == 1
    assert incidents[0].size == 2


def test_alerts_outside_window_stay_separate() -> None:
    alerts = [
        _alert("a1", 0, service="checkout"),
        _alert("a2", 1000, service="checkout"),
    ]
    correlator = AlertCorrelator(window_seconds=300)
    incidents = correlator.correlate(alerts)
    assert len(incidents) == 2


def test_alerts_without_shared_labels_stay_separate() -> None:
    alerts = [
        _alert("a1", 0, service="checkout"),
        _alert("a2", 10, service="payments"),
    ]
    correlator = AlertCorrelator(window_seconds=300)
    incidents = correlator.correlate(alerts)
    assert len(incidents) == 2
