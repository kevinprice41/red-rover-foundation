"""JWT verification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from redrover_foundation.config import Settings


class AuthError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class Caller:
    subject: str
    token: str = ""
    claims: dict[str, Any] = field(default_factory=dict)


def authenticate(settings: Settings, authorization: str | None) -> Caller:
    if not settings.require_auth:
        return Caller(subject="local")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError(401, "missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = _decode(settings, token)
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError(401, "invalid bearer token") from exc
    issuer = str(claims.get("iss") or "").rstrip("/")
    if issuer not in settings.accepted_issuers():
        raise AuthError(401, "invalid bearer token")
    environment = claims.get("environment") or claims.get("red-rover:environment")
    if environment and str(environment) != settings.environment_id:
        raise AuthError(403, "environment mismatch")
    subject = str(claims.get("sub") or "")
    if not subject:
        raise AuthError(401, "invalid bearer token")
    return Caller(subject=subject, token=token, claims=claims)


def _decode(settings: Settings, token: str) -> dict[str, Any]:
    import jwt
    from jwt import PyJWKClient

    if not settings.issuer_url and not settings.jwks_url:
        raise AuthError(401, "invalid bearer token")
    jwks_url = settings.jwks_url or (settings.issuer_url.rstrip("/") + "/protocol/openid-connect/certs")
    jwks = PyJWKClient(jwks_url)
    key = jwks.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        audience=settings.audience,
        options={"verify_aud": bool(settings.audience), "verify_iss": False, "require": ["exp"]},
    )
