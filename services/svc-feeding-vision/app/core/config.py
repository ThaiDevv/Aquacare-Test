"""Environment-driven configuration for svc-feeding-vision (OOP-5 + OOP-27)."""

from __future__ import annotations

import math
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
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be a number, got '{raw}'") from exc
    if not math.isfinite(value):
        raise ValueError(f"Environment variable {name} must be a finite number, got '{raw}'")
    return value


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
    jwt_public_key: str | None = None
    jwt_public_key_location: str | None = None
    jwt_jwk_set_uri: str | None = "http://svc-identity:8081/.well-known/jwks.json"
    jwt_issuer: str = "aquacare-identity"
    pond_config_base_url: str = "http://svc-pond-config:8082"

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
        if not math.isfinite(self.db_connect_timeout) or self.db_connect_timeout <= 0:
            raise ValueError(
                f"DB_CONNECT_TIMEOUT must be a finite number > 0, got {self.db_connect_timeout}"
            )
        if not math.isfinite(self.db_query_timeout) or self.db_query_timeout <= 0:
            raise ValueError(
                f"DB_QUERY_TIMEOUT must be a finite number > 0, got {self.db_query_timeout}"
            )
        if not self.jwt_issuer or not self.jwt_issuer.strip():
            raise ValueError("JWT_ISSUER must not be blank")

    @classmethod
    def from_env(cls) -> Settings:
        pond_url = (
            os.getenv("POND_CONFIG_BASE_URL", "http://svc-pond-config:8082").strip()
            or "http://svc-pond-config:8082"
        )
        raw_issuer = os.getenv("JWT_ISSUER")
        jwt_issuer = "aquacare-identity" if raw_issuer is None else raw_issuer.strip()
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
            jwt_public_key=os.getenv("JWT_PUBLIC_KEY", "").strip() or None,
            jwt_public_key_location=os.getenv("JWT_PUBLIC_KEY_LOCATION", "").strip() or None,
            jwt_jwk_set_uri=os.getenv(
                "JWT_JWK_SET_URI", "http://svc-identity:8081/.well-known/jwks.json"
            ).strip()
            or None,
            jwt_issuer=jwt_issuer,
            pond_config_base_url=pond_url.rstrip("/"),
        )
