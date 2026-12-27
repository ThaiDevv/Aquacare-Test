"""Environment-driven configuration for svc-feeding-vision (OOP-5)."""

from __future__ import annotations

import os
from dataclasses import dataclass

ALLOWED_SSLMODES = frozenset({"disable", "allow", "prefer", "require", "verify-ca", "verify-full"})


def _parse_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer, got '{raw}'") from exc


def _parse_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be a number, got '{raw}'") from exc


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded strictly from environment variables."""

    service_name: str
    server_port: int
    log_level: str
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_schema: str
    db_search_path: str | None
    db_sslmode: str
    db_pool_min_size: int
    db_pool_max_size: int
    db_connect_timeout: float
    db_query_timeout: float

    def __post_init__(self) -> None:
        if self.db_sslmode not in ALLOWED_SSLMODES:
            allowed = ", ".join(sorted(ALLOWED_SSLMODES))
            raise ValueError(f"Invalid DB_SSLMODE '{self.db_sslmode}'. Allowed values: {allowed}")
        if not (1 <= self.server_port <= 65535):
            raise ValueError(f"SERVER_PORT must be between 1 and 65535, got {self.server_port}")
        if not (1 <= self.db_port <= 65535):
            raise ValueError(f"DB_PORT must be between 1 and 65535, got {self.db_port}")
        if self.db_pool_min_size < 0:
            raise ValueError(f"DB_POOL_MIN_SIZE must be >= 0, got {self.db_pool_min_size}")
        if self.db_pool_max_size < 1:
            raise ValueError(f"DB_POOL_MAX_SIZE must be >= 1, got {self.db_pool_max_size}")
        if self.db_pool_min_size > self.db_pool_max_size:
            raise ValueError(
                f"DB_POOL_MIN_SIZE ({self.db_pool_min_size}) must be <= "
                f"DB_POOL_MAX_SIZE ({self.db_pool_max_size})"
            )
        if self.db_connect_timeout <= 0:
            raise ValueError(f"DB_CONNECT_TIMEOUT must be > 0, got {self.db_connect_timeout}")
        if self.db_query_timeout <= 0:
            raise ValueError(f"DB_QUERY_TIMEOUT must be > 0, got {self.db_query_timeout}")

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            service_name=os.getenv("SERVICE_NAME", "svc-feeding-vision").strip()
            or "svc-feeding-vision",
            server_port=_parse_int("SERVER_PORT", 8084),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
            db_host=os.getenv("DB_HOST", "localhost").strip() or "localhost",
            db_port=_parse_int("DB_PORT", 5432),
            db_name=os.getenv("DB_NAME", "postgres").strip() or "postgres",
            db_user=os.getenv("DB_USER", "svc_feeding_vision").strip() or "svc_feeding_vision",
            db_password=os.getenv("DB_PASSWORD", ""),
            db_schema="feeding_vision_schema",
            db_search_path=os.getenv("DB_SEARCH_PATH", "").strip() or None,
            db_sslmode=os.getenv("DB_SSLMODE", "prefer").strip().lower() or "prefer",
            db_pool_min_size=_parse_int("DB_POOL_MIN_SIZE", 1),
            db_pool_max_size=_parse_int("DB_POOL_MAX_SIZE", 5),
            db_connect_timeout=_parse_float("DB_CONNECT_TIMEOUT", 3.0),
            db_query_timeout=_parse_float("DB_QUERY_TIMEOUT", 2.0),
        )
