"""Keycloak Admin REST client."""

from __future__ import annotations

from typing import Any, Protocol

import httpx

from redrover_foundation.config import Settings


class KeycloakError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class KeycloakAdmin(Protocol):
    def ping(self) -> bool: ...
    def list_users(self, environment_id: str) -> list[dict[str, Any]]: ...
    def create_user(self, body: dict[str, Any]) -> dict[str, Any]: ...
    def delete_user(self, user_id: str) -> None: ...


class KeycloakClient:
    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        self.settings = settings
        self.client = client or httpx.Client(timeout=10.0)

    def ping(self) -> bool:
        url = self.settings.jwks_url or (self.settings.keycloak_admin_url.rstrip("/") + f"/realms/{self.settings.keycloak_realm}/protocol/openid-connect/certs")
        try:
            response = self.client.get(url)
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    def list_users(self, environment_id: str) -> list[dict[str, Any]]:
        token = self._token()
        users: list[dict[str, Any]] = []
        first = 0
        while True:
            response = self.client.get(
                self._admin("/users"),
                params={"first": first, "max": 100},
                headers={"Authorization": f"Bearer {token}"},
            )
            if response.status_code >= 400:
                raise KeycloakError(502, "keycloak user list failed")
            batch = response.json()
            if not batch:
                break
            users.extend(batch)
            if len(batch) < 100:
                break
            first += 100
        matched = []
        for user in users:
            attributes = user.get("attributes") or {}
            values = attributes.get("environment") or []
            if environment_id in values:
                matched.append(user)
        return matched

    def create_user(self, body: dict[str, Any]) -> dict[str, Any]:
        token = self._token()
        payload = {
            "username": body["username"],
            "email": body["email"],
            "firstName": body.get("firstName") or "",
            "lastName": body.get("lastName") or "",
            "enabled": True,
            "emailVerified": True,
            "attributes": {"environment": [self.settings.environment_id]},
            "credentials": [{"type": "password", "value": body["temporaryPassword"], "temporary": True}],
            "requiredActions": ["UPDATE_PASSWORD"],
        }
        response = self.client.post(
            self._admin("/users"),
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 409:
            raise KeycloakError(409, "username or email already exists")
        if response.status_code >= 400:
            raise KeycloakError(502, "keycloak user create failed")
        location = response.headers.get("Location") or ""
        user_id = location.rstrip("/").split("/")[-1]
        if not user_id:
            found = self._find_user(token, body["username"])
            user_id = str(found.get("id") or "")
        if not user_id:
            raise KeycloakError(502, "keycloak user create failed")
        return {"id": user_id, "username": body["username"], "email": body["email"], "firstName": payload["firstName"], "lastName": payload["lastName"]}

    def delete_user(self, user_id: str) -> None:
        token = self._token()
        self.client.delete(self._admin(f"/users/{user_id}"), headers={"Authorization": f"Bearer {token}"})

    def _find_user(self, token: str, username: str) -> dict[str, Any]:
        response = self.client.get(
            self._admin("/users"),
            params={"username": username, "exact": "true"},
            headers={"Authorization": f"Bearer {token}"},
        )
        rows = response.json() if response.status_code < 400 else []
        return rows[0] if rows else {}

    def _token(self) -> str:
        response = self.client.post(
            self.settings.keycloak_admin_url.rstrip("/") + f"/realms/{self.settings.keycloak_realm}/protocol/openid-connect/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.settings.keycloak_admin_client_id,
                "client_secret": self.settings.keycloak_admin_client_secret,
            },
        )
        if response.status_code >= 400:
            raise KeycloakError(502, "keycloak admin token failed")
        token = str(response.json().get("access_token") or "")
        if not token:
            raise KeycloakError(502, "keycloak admin token failed")
        return token

    def _admin(self, path: str) -> str:
        return self.settings.keycloak_admin_url.rstrip("/") + f"/admin/realms/{self.settings.keycloak_realm}{path}"
