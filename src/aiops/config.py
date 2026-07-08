"""Runtime configuration for the AIOps platform.

Settings are read from environment variables prefixed with ``AIOPS_`` (case
insensitive) and can also be supplied via a local ``.env`` file. See
``.env.example`` for the full list of supported variables.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from the environment.

    Attributes:
        service_name: Logical name reported in logs and metrics.
        prometheus_url: Base URL of the Prometheus instance to query metrics from.
        anomaly_zscore_threshold: Absolute z-score above which a point is anomalous.
        ewma_alpha: Smoothing factor (0 < alpha <= 1) for the EWMA detector.
        correlation_window_seconds: Time window used to group related alerts.
        dedup_window_seconds: Time window used to deduplicate identical alerts.
        log_level: Root log level (e.g. ``INFO``, ``DEBUG``).
    """

    model_config = SettingsConfigDict(
        env_prefix="AIOPS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "aiops-platform"
    prometheus_url: str = "http://localhost:9090"
    anomaly_zscore_threshold: float = 3.0
    ewma_alpha: float = 0.3
    correlation_window_seconds: int = 300
    dedup_window_seconds: int = 60
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
