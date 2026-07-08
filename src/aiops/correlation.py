"""Alert correlation: group related alerts into incidents.

Alerts are considered related when they fire within a configurable time window
of one another *and* share at least one correlation label (for example the same
``service`` or ``host``). Correlation is computed with a union-find structure so
that transitively related alerts collapse into a single incident.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from .models import Alert, Incident


class _UnionFind:
    """Minimal disjoint-set (union-find) over integer indices."""

    def __init__(self, size: int) -> None:
        self._parent = list(range(size))

    def find(self, x: int) -> int:
        """Return the representative root of ``x`` with path compression."""
        while self._parent[x] != x:
            self._parent[x] = self._parent[self._parent[x]]
            x = self._parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        """Merge the sets containing ``a`` and ``b``."""
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self._parent[rb] = ra


class AlertCorrelator:
    """Correlate alerts into incidents by time proximity and shared labels.

    Args:
        window_seconds: Maximum gap between two alerts for them to be related.
        correlation_labels: Label keys that must match for correlation. When
            empty, any shared label key/value pair is sufficient.
    """

    def __init__(
        self,
        window_seconds: int = 300,
        correlation_labels: Sequence[str] | None = None,
    ) -> None:
        self.window_seconds = window_seconds
        self.correlation_labels = list(correlation_labels or [])

    def _shares_labels(self, a: Alert, b: Alert) -> bool:
        """Return True when two alerts share the required labels."""
        if self.correlation_labels:
            return all(
                a.labels.get(k) is not None and a.labels.get(k) == b.labels.get(k)
                for k in self.correlation_labels
            )
        shared = set(a.labels.items()) & set(b.labels.items())
        return bool(shared)

    def _related(self, a: Alert, b: Alert) -> bool:
        """Return True when two alerts are within window and share labels."""
        gap = abs((a.timestamp - b.timestamp).total_seconds())
        return gap <= self.window_seconds and self._shares_labels(a, b)

    def correlate(self, alerts: Iterable[Alert]) -> list[Incident]:
        """Group alerts into incidents.

        Args:
            alerts: The alerts to correlate.

        Returns:
            A list of incidents, ordered by start time.
        """
        ordered = sorted(alerts, key=lambda a: a.timestamp)
        n = len(ordered)
        if n == 0:
            return []

        uf = _UnionFind(n)
        for i in range(n):
            for j in range(i + 1, n):
                if self._related(ordered[i], ordered[j]):
                    uf.union(i, j)

        groups: dict[int, list[Alert]] = {}
        for idx, alert in enumerate(ordered):
            groups.setdefault(uf.find(idx), []).append(alert)

        incidents: list[Incident] = []
        for root, members in groups.items():
            members.sort(key=lambda a: a.timestamp)
            shared_labels = dict(set.intersection(*(set(a.labels.items()) for a in members)))
            incidents.append(
                Incident(
                    id=f"incident-{members[0].id}",
                    alerts=members,
                    started_at=members[0].timestamp,
                    labels=shared_labels,
                )
            )

        incidents.sort(key=lambda inc: inc.started_at)
        return incidents


__all__ = ["AlertCorrelator"]
