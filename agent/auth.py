"""Verify a hilir Access token forwarded by the edge (AUTH-REBUILD.md §4.3).

Delegates JWT (EdDSA JWKS, multi-audience RFC 8707) and opaque agent key
verification (RFC 7662 introspection) to the shared `hilir_auth` package.

Roles still come from the account row in the user store — identity from the
token, authorisation from our own data. Nothing here mints or stores anything.

Environment:
  HILIR_ISSUER    default https://access.hilir.app/api/auth
  HILIR_AUDIENCE  comma-separated registered RFC 8707 resource origins whose
                  tokens this service accepts. Default covers the UI origin
                  (the edge forwards the browser session's token) and this API
                  host's own origin (direct MCP clients). NEVER a client name.
"""

from __future__ import annotations

import hashlib
import logging
import os
import time
from typing import Any
from urllib.parse import urlparse

import httpx
import jwt
from hilir_auth import AuthConfig, GateError, HilirAuthenticator, Principal, looks_like_jwt

_LOG = logging.getLogger("hilir.auth")

ISSUER = os.environ.get("HILIR_ISSUER", "https://access.hilir.app/api/auth").rstrip("/")
AUDIENCES = [
    a.strip()
    for a in os.environ.get(
        "HILIR_AUDIENCE",
        "https://techlib.hilir.app,https://techlib-api.hilir.app",
    ).split(",")
    if a.strip()
]
JWKS_URL = f"{ISSUER}/jwks"
USERINFO_URL = os.environ.get("HILIR_USERINFO_URL", f"{ISSUER}/oauth2/userinfo")
_UA = "hilir-techlib/1.0"

INTROSPECT_URL = os.environ.get(
    "HILIR_INTROSPECT_URL", f"{ISSUER.rsplit('/api/auth', 1)[0]}/api/v2-introspect"
)
HILIR_CLIENT_ID = os.environ.get("HILIR_CLIENT_ID", "").strip()
HILIR_CLIENT_SECRET = os.environ.get("HILIR_CLIENT_SECRET", "").strip()

_IDENTITY_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_IDENTITY_TTL_S = 60.0
_IDENTITY_CACHE_MAX = 1024

_GATES: dict[tuple, HilirAuthenticator] = {}
_HTTP = httpx.Client(timeout=10.0, headers={"user-agent": _UA})


def _gate() -> HilirAuthenticator:
    key = (
        ISSUER,
        tuple(AUDIENCES),
        INTROSPECT_URL,
        HILIR_CLIENT_ID,
        HILIR_CLIENT_SECRET,
    )
    gate = _GATES.get(key)
    if gate is None:
        gate = HilirAuthenticator(
            AuthConfig(
                realm="techlib",
                resource=AUDIENCES[0] if AUDIENCES else "https://techlib.hilir.app",
                audiences=tuple(AUDIENCES),
                issuer=ISSUER,
                introspect_url=INTROSPECT_URL,
                client_id=HILIR_CLIENT_ID,
                client_secret=HILIR_CLIENT_SECRET,
                required_scope="",
                user_agent=_UA,
            ),
            http_client=_HTTP,
        )
        _GATES[key] = gate
    return gate


def bearer(request: Any) -> str | None:
    """The token the edge attached, or None. Header only — never a cookie."""
    raw = request.headers.get("authorization", "")
    if not raw.lower().startswith("bearer "):
        return None
    token = raw[7:].strip()
    return token or None


def _looks_like_jwt(token: str) -> bool:
    """An access token is a three-segment JWT; a person's key is opaque."""
    return looks_like_jwt(token)


def verify(token: str) -> dict[str, Any] | None:
    """Claims for a valid token or key, else None. Never raises, never logs
    the token."""
    if not token:
        return None
    gate = _gate()
    try:
        if _looks_like_jwt(token):
            p: Principal | None = gate.verify_jwt(token)
        else:
            if not HILIR_CLIENT_ID or not HILIR_CLIENT_SECRET:
                return None
            p = gate.verify_key(token)
    except (GateError, jwt.PyJWTError, httpx.HTTPError, ValueError, KeyError) as exc:
        _LOG.debug("credential verify failed: %s", type(exc).__name__)
        return None
    if p is None:
        return None
    scopes = list(p.scopes)
    return {
        "email": p.email,
        "sub": p.sub,
        "scopes": scopes,
        "claims": {"sub": p.sub, "scope": scopes, "email": p.email, "name": p.name},
    }


def identify(request: Any) -> dict[str, Any] | None:
    """Resolve the caller from the forwarded bearer token."""
    token = bearer(request)
    return verify(token) if token else None


def identity(token: str) -> dict[str, Any] | None:
    """The caller's identity from the provider's userinfo endpoint (cached 60s)."""
    parsed = urlparse(USERINFO_URL)
    if parsed.scheme != "https" or not parsed.hostname:
        return None

    cache_key = hashlib.sha256(token.encode()).hexdigest()
    now = time.time()
    cached = _IDENTITY_CACHE.get(cache_key)
    if cached and cached[0] > now:
        return cached[1]

    try:
        response = _HTTP.get(
            USERINFO_URL,
            headers={
                "authorization": f"Bearer {token}",
                "accept": "application/json",
                "user-agent": _UA,
            },
        )
    except Exception:  # noqa: BLE001 — network failure = no identity
        return None
    if response.status_code != 200:
        return None
    try:
        data = response.json()
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if len(_IDENTITY_CACHE) > _IDENTITY_CACHE_MAX:
        _IDENTITY_CACHE.clear()
    _IDENTITY_CACHE[cache_key] = (now + _IDENTITY_TTL_S, data)
    return data


def has_scope(identity: dict[str, Any] | None, scope: str) -> bool:
    return identity is not None and scope in identity.get("scopes", [])
