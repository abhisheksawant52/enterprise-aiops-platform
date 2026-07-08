"""Alert noise reduction: deduplication and flap suppression.

Two complementary strategies reduce alert fatigue:

* **Deduplication** — collapse repeated alerts with the same identity (name plus
  label set) that fire within a short time window into a single representative.
* **Flap suppression** — drop alerts from sources that toggle rapidly (more than
  a threshold of occurrences within the window), since these are usually noisy
  rather than actionable.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from .models import Alert


class NoiseReducer:
    """Deduplicate and suppress flapping alerts.

    Args:
        dedup_window_seconds: Window within which identical alerts are merged.
        flap_threshold: Number of occurrences of the same alert identity within
            the window above which the alert is treated as flapping.
    """

    def __init__(self, dedup_window_seconds: int = 60, flap_threshold: int = 5) -> None:
        self.dedup_window_seconds = dedup_window_seconds
        self.flap_threshold = flap_threshold

    @staticmethod
    def _identity(alert: Alert) -> tuple[str, tuple[tuple[str, str], ...]]:
        """Return a hashable identity for an alert (name + sorted labels)."""
        return alert.name, tuple(sorted(alert.labels.items()))

    def deduplicate(self, alerts: Iterable[Alert]) -> list[Alert]:
        """Collapse identical alerts firing within the dedup window.

        Args:
            alerts: The alerts to deduplicate.

        Returns:
            The earliest representative alert for each identity/window bucket,
            ordered by timestamp.
        """
        ordered = sorted(alerts, key=lambda a: a.timestamp)
        kept: list[Alert] = []
        last_seen: dict[tuple, Alert] = {}

        for alert in ordered:
            identity = self._identity(alert)
            previous = last_seen.get(identity)
            if previous is not None:
                gap = (alert.timestamp - previous.timestamp).total_seconds()
                if gap <= self.dedup_window_seconds:
                    # Within window: treat as duplicate, keep the representative.
                    continue
            last_seen[identity] = alert
            kept.append(alert)

        return kept

    def suppress_flapping(self, alerts: Iterable[Alert]) -> list[Alert]:
        """Drop alert identities that occur too frequently within the window.

        Args:
            alerts: The alerts to filter.

        Returns:
            Alerts belonging to non-flapping identities.
        """
        ordered = sorted(alerts, key=lambda a: a.timestamp)
        counts: dict[tuple, int] = defaultdict(int)
        for alert in ordered:
            counts[self._identity(alert)] += 1

        flapping = {identity for identity, c in counts.items() if c > self.flap_threshold}
        return [a for a in ordered if self._identity(a) not in flapping]

    def reduce(self, alerts: Iterable[Alert]) -> list[Alert]:
        """Apply flap suppression then deduplication.

        Args:
            alerts: The raw alert stream.

        Returns:
            The reduced alert set.
        """
        materialized = list(alerts)
        suppressed = self.suppress_flapping(materialized)
        return self.deduplicate(suppressed)


__all__ = ["NoiseReducer"]
