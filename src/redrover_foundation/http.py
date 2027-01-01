"""HTTP API and static shell."""

from __future__ import annotations

import secrets
import string
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from redrover_foundation.auth import AuthError, Caller, authenticate
from redrover_foundation.config import Settings, load_settings
from redrover_foundation.keycloak import KeycloakAdmin, KeycloakClient, KeycloakError
from redrover_foundation.rbac import RbacCatalog, RbacClient, RbacError

CLIENT_NAME = "Acme"


class CreateUserBody(BaseModel):
    username: str = ""
    email: str = ""
    firstName: str = ""
    lastName: str = ""
    groups: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    id: str = ""
    temporaryPassword: str = ""


def create_app(
    settings: Settings | None = None,
    keycloak: KeycloakAdmin | None = None,
    rbac: RbacCatalog | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    keycloak = keycloak or KeycloakClient(settings)
    rbac = rbac or RbacClient(settings)
    app = FastAPI(title="Red Rover Foundation", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.keycloak = keycloak
    app.state.rbac = rbac

    def caller(authorization: str | None) -> Caller:
        try:
            return authenticate(settings, authorization)
        except AuthError as exc:
            raise HTTPException(exc.status, exc.message) from exc

    def access_for(current: Caller) -> dict[str, Any]:
        if not settings.require_auth:
            return {"sub": current.subject, "actions": ["admin"], "grants": [], "denies": []}
        try:
            return rbac.access(current.subject, current.token)
        except RbacError as exc:
            raise HTTPException(exc.status, exc.message) from exc

    def require_admin(authorization: str | None) -> tuple[Caller, dict[str, Any]]:
        current = caller(authorization)
        access = access_for(current)
        if "admin" not in (access.get("actions") or []):
            raise HTTPException(403, "admin action required")
        return current, access

    def require_client(client_id: str) -> None:
        if client_id != settings.client_id:
            raise HTTPException(404, "unknown client")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "process": "foundation"}

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        ready = bool(keycloak.ping() and rbac.ping())
        return JSONResponse({"status": "ready" if ready else "not-ready"}, status_code=200 if ready else 503)

    @app.get("/v1/config")
    def config() -> dict[str, str]:
        return {
            "issuer": settings.browser_issuer(),
            "publicIssuerUrl": settings.browser_issuer(),
            "realm": settings.keycloak_realm,
            "clientId": "foundation",
            "seedClientId": settings.client_id,
            "environmentId": settings.environment_id,
        }

    @app.get("/v1/me")
    def me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current = caller(authorization)
        access = access_for(current)
        actions = list(access.get("actions") or [])
        return {
            "sub": current.subject,
            "actions": actions,
            "grants": list(access.get("grants") or []),
            "denies": list(access.get("denies") or []),
            "admin": "admin" in actions,
        }

    @app.get("/v1/clients")
    def clients(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        return {
            "clients": [
                {
                    "id": settings.client_id,
                    "environmentId": settings.environment_id,
                    "name": CLIENT_NAME,
                }
            ]
        }

    @app.get("/v1/clients/{client_id}/users")
    def list_users(client_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current, _access = require_admin(authorization)
        require_client(client_id)
        try:
            identity_users = keycloak.list_users(settings.environment_id)
            catalog_users = {str(row.get("sub")): row for row in rbac.list_users(current.token)}
        except (KeycloakError, RbacError) as exc:
            raise HTTPException(exc.status, exc.message) from exc
        joined = []
        for user in identity_users:
            sub = str(user.get("id") or "")
            catalog = catalog_users.get(sub) or {}
            joined.append(
                {
                    "sub": sub,
                    "id": catalog.get("id") or "",
                    "username": user.get("username") or "",
                    "email": user.get("email") or "",
                    "firstName": user.get("firstName") or "",
                    "lastName": user.get("lastName") or "",
                    "groups": list(catalog.get("groups") or []),
                    "roles": list(catalog.get("roles") or []),
                }
            )
        return {"users": joined}

    @app.post("/v1/clients/{client_id}/users", status_code=201)
    def create_user(client_id: str, body: CreateUserBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current, _access = require_admin(authorization)
        require_client(client_id)
        username = body.username.strip()
        email = body.email.strip()
        if not username or not email:
            raise HTTPException(400, "username and email are required")
        password = body.temporaryPassword.strip() or _temporary_password()
        display_id = body.id.strip() or _display_id()
        created: dict[str, Any] | None = None
        try:
            created = keycloak.create_user(
                {
                    "username": username,
                    "email": email,
                    "firstName": body.firstName,
                    "lastName": body.lastName,
                    "temporaryPassword": password,
                }
            )
            catalog = rbac.put_user(
                {
                    "sub": created["id"],
                    "id": display_id,
                    "groups": body.groups,
                    "roles": body.roles,
                    "grants": [],
                    "denies": [],
                },
                current.token,
            )
        except KeycloakError as exc:
            raise HTTPException(exc.status, exc.message) from exc
        except RbacError as exc:
            if created and created.get("id"):
                keycloak.delete_user(str(created["id"]))
            raise HTTPException(502, "rbac user write failed") from exc
        return {
            "sub": created["id"],
            "id": catalog.get("id") or display_id,
            "username": username,
            "email": email,
            "firstName": body.firstName,
            "lastName": body.lastName,
            "groups": body.groups,
            "roles": body.roles,
            "temporaryPassword": password,
        }

    @app.get("/v1/groups")
    def groups(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current, _access = require_admin(authorization)
        try:
            return {"groups": rbac.list_groups(current.token)}
        except RbacError as exc:
            raise HTTPException(exc.status, exc.message) from exc

    @app.get("/v1/roles")
    def roles(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current, _access = require_admin(authorization)
        try:
            return {"roles": rbac.list_roles(current.token)}
        except RbacError as exc:
            raise HTTPException(exc.status, exc.message) from exc

    web_root = Path(settings.web_root) if settings.web_root else None
    if web_root and web_root.is_dir():
        assets = web_root / "assets"
        if assets.is_dir():
            app.mount("/assets", StaticFiles(directory=assets), name="assets")

        @app.get("/{path:path}")
        def spa(path: str) -> FileResponse:
            candidate = web_root / path
            if path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(web_root / "index.html")

    return app


def _temporary_password() -> str:
    alphabet = string.ascii_letters + string.digits
    return "Tmp-" + "".join(secrets.choice(alphabet) for _ in range(12))


def _display_id() -> str:
    return "USR-" + secrets.token_hex(3)
