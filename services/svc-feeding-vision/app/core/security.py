"""Shared RS256 JWT verification, RBAC role checks, and pond ownership enforcement (OOP-27)."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID

import jwt
from fastapi import HTTPException, Request, status
from jwt import InvalidTokenError, PyJWK
from starlette.types import ASGIApp, Receive, Scope, Send

from .config import Settings
from .correlation import create_traced_http_client, get_correlation_id

_logger = logging.getLogger(__name__)

PUBLIC_HEALTH_PATHS = frozenset({"/health/live", "/health/ready"})
POND_PATH_PATTERN = re.compile(r"^/api/v1/ponds/([^/]+)(?:/.*)?$")
ALLOWED_ACCESS_TOKEN_TYPES = frozenset({"", "ACCESS", "ACCESS_TOKEN"})

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "UNPROCESSABLE_ENTITY",
    429: "TOO_MANY_REQUESTS",
}


class UserRole(str, Enum):
    """The 6 RBAC roles defined in AquaCare SRS FR-AUTH-001 and contracts/openapi.yaml."""

    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"
    WAREHOUSE = "WAREHOUSE"
    DELIVERY = "DELIVERY"
    MAINTENANCE = "MAINTENANCE"
    SUPPORT = "SUPPORT"

    @classmethod
    def from_claim(cls, raw_role: object) -> UserRole | None:
        if not isinstance(raw_role, str) or not raw_role.strip():
            return None
        normalized = raw_role.strip().upper()
        if normalized.startswith("ROLE_"):
            normalized = normalized[5:]
        try:
            return cls(normalized)
        except ValueError:
            return None


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified caller identity extracted from an RS256 AquaCare access JWT."""

    user_id: UUID
    role: UserRole
    raw_token: str
    claims: dict[str, Any]

    def has_role(self, *allowed_roles: UserRole) -> bool:
        return self.role in allowed_roles

    def is_owner_of(self, owner_user_id: UUID | None) -> bool:
        return owner_user_id is not None and owner_user_id == self.user_id


def _load_public_key_pem(settings: Settings) -> str | None:
    if settings.jwt_public_key:
        pem = settings.jwt_public_key.replace("\\n", "\n").replace("\r", "").strip()
        if "-----BEGIN PUBLIC KEY-----" not in pem or "-----END PUBLIC KEY-----" not in pem:
            raise ValueError("JWT_PUBLIC_KEY must be a valid PEM SubjectPublicKeyInfo")
        return pem
    if settings.jwt_public_key_location:
        location = settings.jwt_public_key_location.strip()
        if location.startswith("file:"):
            location = location[5:]
        pem = Path(location).read_text(encoding="utf-8").replace("\r", "").strip()
        if "-----BEGIN PUBLIC KEY-----" not in pem or "-----END PUBLIC KEY-----" not in pem:
            raise ValueError(f"Invalid PEM public key at JWT_PUBLIC_KEY_LOCATION: {location}")
        return pem
    return None


def _parse_strict_uuid(raw: object) -> UUID | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    trimmed = raw.strip()
    try:
        parsed = UUID(trimmed)
        return parsed if str(parsed).lower() == trimmed.lower() else None
    except ValueError:
        return None


def _is_allowed_token_type(raw_claim: object) -> bool:
    if raw_claim is None:
        return True
    if not isinstance(raw_claim, str):
        return False
    return raw_claim.strip().upper() in ALLOWED_ACCESS_TOKEN_TYPES


class JwtVerifier:
    """Async RS256 JWT verifier supporting inline PEM, PEM file, or cached non-blocking JWKS."""

    def __init__(
        self,
        settings: Settings,
        *,
        jwks_cache_ttl: float = 300.0,
        jwks_refresh_cooldown: float = 10.0,
        jwks_timeout: float = 3.0,
    ) -> None:
        if not settings.jwt_issuer or not settings.jwt_issuer.strip():
            raise ValueError("JWT_ISSUER must not be blank")
        self._issuer = settings.jwt_issuer.strip()
        self._public_key_pem = _load_public_key_pem(settings)
        self._jwk_set_uri = (
            settings.jwt_jwk_set_uri.strip()
            if self._public_key_pem is None and settings.jwt_jwk_set_uri
            else None
        )
        self._jwks_cache_ttl = jwks_cache_ttl
        self._jwks_refresh_cooldown = jwks_refresh_cooldown
        self._jwks_timeout = jwks_timeout
        self._jwks_lock = asyncio.Lock()
        self._jwks_by_kid: dict[str, Any] = {}
        self._jwks_all: list[Any] = []
        self._jwks_expires_at: float = 0.0
        self._last_refresh_attempt: float = 0.0

    def _lookup_cached_key(self, kid: str | None) -> Any | None:
        if kid is not None:
            return self._jwks_by_kid.get(kid)
        if len(self._jwks_all) == 1:
            return self._jwks_all[0]
        return None

    async def _refresh_jwks(self) -> None:
        if not self._jwk_set_uri:
            return
        self._last_refresh_attempt = time.monotonic()
        try:
            async with create_traced_http_client(timeout=self._jwks_timeout) as client:
                response = await client.get(
                    self._jwk_set_uri, headers={"Accept": "application/json"}
                )
            if response.status_code != 200:
                _logger.warning(
                    "JWKS fetch returned HTTP %d from %s",
                    response.status_code,
                    self._jwk_set_uri,
                )
                return
            payload = response.json()
        except Exception as exc:
            _logger.warning(
                "JWKS fetch failed from %s: %s",
                self._jwk_set_uri,
                type(exc).__name__,
            )
            return

        raw_keys = payload.get("keys") if isinstance(payload, dict) else None
        if not isinstance(raw_keys, list):
            _logger.warning("JWKS payload missing 'keys' array")
            return

        by_kid: dict[str, Any] = {}
        all_keys: list[Any] = []
        for entry in raw_keys:
            if not isinstance(entry, dict) or entry.get("kty") != "RSA":
                continue
            try:
                jwk_key = PyJWK.from_dict(entry).key
            except Exception:
                continue
            all_keys.append(jwk_key)
            entry_kid = entry.get("kid")
            if isinstance(entry_kid, str) and entry_kid.strip():
                by_kid[entry_kid.strip()] = jwk_key

        if all_keys:
            self._jwks_by_kid = by_kid
            self._jwks_all = all_keys
            self._jwks_expires_at = time.monotonic() + self._jwks_cache_ttl

    async def _resolve_jwk_key(self, token: str) -> Any:
        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as exc:
            raise ValueError("Invalid JWT header") from exc

        if header.get("alg") != "RS256":
            raise ValueError("Unsupported JWT algorithm")

        raw_kid = header.get("kid")
        kid = raw_kid.strip() if isinstance(raw_kid, str) and raw_kid.strip() else None

        now = time.monotonic()
        if now < self._jwks_expires_at:
            cached = self._lookup_cached_key(kid)
            if cached is not None:
                return cached

        async with self._jwks_lock:
            now = time.monotonic()
            cache_fresh = now < self._jwks_expires_at
            cached = self._lookup_cached_key(kid)
            if cache_fresh and cached is not None:
                return cached

            cooldown_elapsed = (
                self._last_refresh_attempt == 0.0
                or (now - self._last_refresh_attempt) >= self._jwks_refresh_cooldown
            )
            if cooldown_elapsed:
                await self._refresh_jwks()

            if time.monotonic() < self._jwks_expires_at:
                resolved = self._lookup_cached_key(kid)
                if resolved is not None:
                    return resolved
            else:
                self._jwks_by_kid = {}
                self._jwks_all = []

        raise ValueError("Unable to resolve JWT signing key")

    async def verify_access_token(self, raw_token: str) -> AuthenticatedUser:
        token = raw_token.strip()
        if not token:
            raise ValueError("Missing JWT")

        key: Any
        if self._public_key_pem is not None:
            key = self._public_key_pem
        elif self._jwk_set_uri is not None:
            key = await self._resolve_jwk_key(token)
        else:
            raise ValueError("No JWT verification key configured")

        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                issuer=self._issuer,
                options={"require": ["exp", "sub"], "verify_aud": False},
            )
        except InvalidTokenError as exc:
            raise ValueError("Invalid or expired JWT") from exc

        user_id = _parse_strict_uuid(claims.get("sub"))
        if user_id is None:
            raise ValueError("JWT sub must be a valid UUID")

        role = UserRole.from_claim(claims.get("role"))
        if role is None:
            raise ValueError("JWT role is missing or invalid")

        if claims.get("purpose") is not None:
            raise ValueError("Step-up token cannot be used as API access token")

        if not _is_allowed_token_type(claims.get("token_type")) or not _is_allowed_token_type(
            claims.get("type")
        ):
            raise ValueError("Non-access token rejected")

        return AuthenticatedUser(user_id=user_id, role=role, raw_token=token, claims=claims)


class PondOwnershipVerifier:
    """Fail-closed pond ownership verifier delegating to svc-pond-config over HTTP."""

    def __init__(self, pond_config_base_url: str, timeout_seconds: float = 3.0) -> None:
        self._base_url = pond_config_base_url.rstrip("/")
        self._timeout = timeout_seconds

    async def is_owner(self, pond_id: UUID, user: AuthenticatedUser) -> bool:
        url = f"{self._base_url}/api/v1/ponds/{pond_id}"
        headers = {
            "Authorization": f"Bearer {user.raw_token}",
            "Accept": "application/json",
        }
        try:
            async with create_traced_http_client(timeout=self._timeout) as client:
                response = await client.get(url, headers=headers)
            if response.status_code == 200:
                return True
            if response.status_code not in {403, 404}:
                _logger.warning(
                    "Pond ownership check returned HTTP %d for pondId=%s",
                    response.status_code,
                    pond_id,
                )
            return False
        except Exception as exc:
            _logger.warning(
                "Pond ownership check failed closed for pondId=%s: %s",
                pond_id,
                type(exc).__name__,
            )
            return False


def build_error_payload(code: str, message: str) -> dict[str, Any]:
    """Build flat OpenAPI Error schema payload matching contracts/openapi.yaml."""
    payload: dict[str, Any] = {"code": code, "message": message}
    correlation_id = get_correlation_id()
    if correlation_id:
        payload["correlationId"] = correlation_id
    return payload


def normalize_http_error(status_code: int, detail: object) -> dict[str, Any]:
    """Normalize HTTPException detail into a flat OpenAPI Error payload."""
    if isinstance(detail, dict) and "code" in detail and "message" in detail:
        payload = dict(detail)
        correlation_id = get_correlation_id()
        if correlation_id and not payload.get("correlationId"):
            payload["correlationId"] = correlation_id
        return payload
    code = _HTTP_STATUS_CODES.get(status_code, f"HTTP_{status_code}")
    message = detail if isinstance(detail, str) and detail.strip() else code
    return build_error_payload(code, message)


def extract_bearer_token(authorization_header: str | None) -> str | None:
    if not authorization_header:
        return None
    parts = authorization_header.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


async def get_current_user(request: Request) -> AuthenticatedUser:
    """FastAPI dependency returning the authenticated user (401 if unauthenticated)."""
    user = getattr(request.state, "user", None)
    if isinstance(user, AuthenticatedUser):
        return user
    token = extract_bearer_token(request.headers.get("authorization"))
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=build_error_payload(
                "UNAUTHORIZED", "Thiếu hoặc không hợp lệ thông tin xác thực JWT."
            ),
        )
    verifier: JwtVerifier = request.app.state.jwt_verifier
    try:
        verified = await verifier.verify_access_token(token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=build_error_payload(
                "UNAUTHORIZED", "Thiếu hoặc không hợp lệ thông tin xác thực JWT."
            ),
        ) from exc
    request.state.user = verified
    return verified


def require_roles(*allowed_roles: UserRole) -> Callable[[Request], Awaitable[AuthenticatedUser]]:
    """FastAPI dependency factory enforcing that the caller holds one of the allowed RBAC roles."""

    async def _dependency(request: Request) -> AuthenticatedUser:
        user = await get_current_user(request)
        if not user.has_role(*allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=build_error_payload(
                    "FORBIDDEN", "Tài khoản không có quyền thực hiện thao tác này."
                ),
            )
        return user

    return _dependency


def require_owner(user: AuthenticatedUser, owner_user_id: UUID | None) -> None:
    """Enforce direct resource ownership against a locally stored owner_user_id."""
    if not user.is_owner_of(owner_user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=build_error_payload(
                "FORBIDDEN", "Tài khoản không phải chủ sở hữu tài nguyên này."
            ),
        )


async def require_pond_owner(pond_id: UUID, request: Request) -> AuthenticatedUser:
    """FastAPI dependency enforcing CUSTOMER role and verified pond ownership."""
    user = await require_roles(UserRole.CUSTOMER)(request)
    verifier: PondOwnershipVerifier = request.app.state.pond_ownership_verifier
    if not await verifier.is_owner(pond_id, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=build_error_payload("FORBIDDEN", "Tài khoản không phải chủ sở hữu ao nuôi này."),
        )
    return user


class AuthEnforcementMiddleware:
    """ASGI middleware enforcing JWT, RBAC roles, and pond ownership on all non-health routes."""

    def __init__(
        self,
        app: ASGIApp,
        jwt_verifier: JwtVerifier,
        pond_ownership_verifier: PondOwnershipVerifier,
        allowed_roles: Iterable[UserRole],
        enforce_pond_ownership: bool = True,
    ) -> None:
        self.app = app
        self._jwt_verifier = jwt_verifier
        self._pond_ownership_verifier = pond_ownership_verifier
        self._allowed_roles = frozenset(allowed_roles)
        self._enforce_pond_ownership = enforce_pond_ownership

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in PUBLIC_HEALTH_PATHS:
            await self.app(scope, receive, send)
            return

        auth_header: str | None = None
        for key, value in scope.get("headers", []):
            if key.lower() == b"authorization":
                auth_header = value.decode("latin-1")
                break

        token = extract_bearer_token(auth_header)
        if token is None:
            await self._send_error(
                send, 401, "UNAUTHORIZED", "Thiếu hoặc không hợp lệ thông tin xác thực JWT."
            )
            return

        try:
            user = await self._jwt_verifier.verify_access_token(token)
        except ValueError:
            await self._send_error(
                send, 401, "UNAUTHORIZED", "Thiếu hoặc không hợp lệ thông tin xác thực JWT."
            )
            return

        if user.role not in self._allowed_roles:
            await self._send_error(
                send, 403, "FORBIDDEN", "Tài khoản không có quyền thực hiện thao tác này."
            )
            return

        if self._enforce_pond_ownership:
            match = POND_PATH_PATTERN.match(path)
            if match is not None:
                pond_id = _parse_strict_uuid(match.group(1))
                if pond_id is None or not await self._pond_ownership_verifier.is_owner(
                    pond_id, user
                ):
                    await self._send_error(
                        send, 403, "FORBIDDEN", "Tài khoản không phải chủ sở hữu ao nuôi này."
                    )
                    return

        state = scope.setdefault("state", {})
        state["user"] = user
        await self.app(scope, receive, send)

    async def _send_error(self, send: Send, status_code: int, code: str, message: str) -> None:
        body = json.dumps(build_error_payload(code, message), ensure_ascii=False).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [
                    (b"content-type", b"application/json; charset=utf-8"),
                    (b"content-length", str(len(body)).encode("latin-1")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
