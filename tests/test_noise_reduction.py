"""Tests for alert noise reduction."""

from datetime import datetime, timedelta

from aiops.models import Alert
from aiops.noise_reduction import NoiseReducer

BASE = datetime(2026, 7, 8, 12, 0, 0)


def _alert(id_: str, offset_s: int, name: str = "DiskFull") -> Alert:
    return Alert(id=id_, name=name, timestamp=BASE + timedelta(seconds=offset_s), labels={"host": "n1"})


def test_duplicates_removed_within_window() -> None:
    alerts = [_alert("a1", 0), _alert("a2", 10), _alert("a3", 20)]
    reducer = NoiseReducer(dedup_window_seconds=60, flap_threshold=100)
    reduced = reducer.deduplicate(alerts)
    assert len(reduced) == 1
    assert reduced[0].id == "a1"


def test_distinct_alerts_preserved() -> None:
    alerts = [_alert("a1", 0, name="DiskFull"), _alert("a2", 5, name="HighCPU")]
    reducer = NoiseReducer(dedup_window_seconds=60, flap_threshold=100)
    reduced = reducer.deduplicate(alerts)
    assert len(reduced) == 2


def test_flapping_alerts_suppressed() -> None:
    alerts = [_alert(f"a{i}", i * 2) for i in range(10)]
    reducer = NoiseReducer(dedup_window_seconds=0, flap_threshold=5)
    reduced = reducer.suppress_flapping(alerts)
    assert reduced == []
