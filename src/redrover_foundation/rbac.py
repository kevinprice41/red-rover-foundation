"""RBAC catalog client."""

from __future__ import annotations

from typing import Any, Protocol

import httpx

from redrover_foundation.config import Settings


class RbacError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class RbacCatalog(Protocol):
    def ping(self) -> bool: ...
    def access(self, subject: str, token: str) -> dict[str, Any]: ...
    def list_users(self, token: str) -> list[dict[str, Any]]: ...
    def put_user(self, body: dict[str, Any], token: str) -> dict[str, Any]: ...
    def list_groups(self, token: str) -> list[dict[str, Any]]: ...
    def list_roles(self, token: str) -> list[dict[str, Any]]: ...


class RbacClient:
    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        self.settings = settings
        self.client = client or httpx.Client(timeout=10.0)

    def ping(self) -> bool:
        try:
            response = self.client.get(self.settings.rbac_url.rstrip("/") + "/readyz")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    def access(self, subject: str, token: str) -> dict[str, Any]:
        response = self.client.get(
            self.settings.rbac_url.rstrip("/") + f"/v1/subjects/{subject}/access",
            headers=self._headers(token),
        )
        if response.status_code >= 400:
            raise RbacError(response.status_code, "rbac access lookup failed")
        return response.json()

    def list_users(self, token: str) -> list[dict[str, Any]]:
        response = self.client.get(self.settings.rbac_url.rstrip("/") + "/v1/users", headers=self._headers(token))
        if response.status_code >= 400:
            raise RbacError(response.status_code, "rbac user list failed")
        return list(response.json().get("users") or [])

    def put_user(self, body: dict[str, Any], token: str) -> dict[str, Any]:
        response = self.client.put(self.settings.rbac_url.rstrip("/") + "/v1/users", json=body, headers=self._headers(token))
        if response.status_code >= 400:
            raise RbacError(502, "rbac user write failed")
        return response.json()

    def list_groups(self, token: str) -> list[dict[str, Any]]:
        response = self.client.get(self.settings.rbac_url.rstrip("/") + "/v1/groups", headers=self._headers(token))
        if response.status_code >= 400:
            raise RbacError(response.status_code, "rbac group list failed")
        return list(response.json().get("groups") or [])

    def list_roles(self, token: str) -> list[dict[str, Any]]:
        response = self.client.get(self.settings.rbac_url.rstrip("/") + "/v1/roles", headers=self._headers(token))
        if response.status_code >= 400:
            raise RbacError(response.status_code, "rbac role list failed")
        return list(response.json().get("roles") or [])

    def _headers(self, token: str) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers
