"""In-memory Keycloak and RBAC fakes."""

from __future__ import annotations

from typing import Any

from redrover_foundation.keycloak import KeycloakError
from redrover_foundation.rbac import RbacError


class FakeKeycloak:
    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.deleted: list[str] = []
        self.ready = True
        self.next_id = 1

    def ping(self) -> bool:
        return self.ready

    def list_users(self, environment_id: str) -> list[dict[str, Any]]:
        matched = []
        for user in self.users.values():
            values = (user.get("attributes") or {}).get("environment") or []
            if environment_id in values:
                matched.append(user)
        return matched

    def create_user(self, body: dict[str, Any]) -> dict[str, Any]:
        for user in self.users.values():
            if user.get("username") == body["username"] or user.get("email") == body["email"]:
                raise KeycloakError(409, "username or email already exists")
        user_id = f"kc-{self.next_id}"
        self.next_id += 1
        record = {
            "id": user_id,
            "username": body["username"],
            "email": body["email"],
            "firstName": body.get("firstName") or "",
            "lastName": body.get("lastName") or "",
            "attributes": {"environment": ["acme-primary"]},
        }
        self.users[user_id] = record
        return {"id": user_id, "username": body["username"], "email": body["email"], "firstName": record["firstName"], "lastName": record["lastName"]}

    def delete_user(self, user_id: str) -> None:
        self.deleted.append(user_id)
        self.users.pop(user_id, None)


class FakeRbac:
    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.access_by_sub: dict[str, dict[str, Any]] = {
            "admin-1": {"sub": "admin-1", "actions": ["admin", "read"], "grants": [], "denies": []},
            "reader-1": {"sub": "reader-1", "actions": ["read"], "grants": [], "denies": []},
        }
        self.groups = [
            {"id": "GRP-product-a-discovery", "name": "Product A discovery"},
            {"id": "GRP-foundation-operator", "name": "Foundation operator"},
        ]
        self.roles = [
            {"id": "ROL-reader", "actions": ["read", "query"]},
            {"id": "ROL-operator", "actions": ["read", "query", "write", "run", "admin"]},
        ]
        self.fail_put = False
        self.ready = True

    def ping(self) -> bool:
        return self.ready

    def access(self, subject: str, token: str) -> dict[str, Any]:
        return self.access_by_sub.get(subject) or {"sub": subject, "actions": [], "grants": [], "denies": []}

    def list_users(self, token: str) -> list[dict[str, Any]]:
        return [{"sub": sub, **body} for sub, body in self.users.items()]

    def put_user(self, body: dict[str, Any], token: str) -> dict[str, Any]:
        if self.fail_put:
            raise RbacError(502, "rbac user write failed")
        sub = str(body["sub"])
        stored = {
            "id": body.get("id") or sub,
            "groups": list(body.get("groups") or []),
            "roles": list(body.get("roles") or []),
            "grants": list(body.get("grants") or []),
            "denies": list(body.get("denies") or []),
        }
        self.users[sub] = stored
        return {"sub": sub, **stored}

    def list_groups(self, token: str) -> list[dict[str, Any]]:
        return list(self.groups)

    def list_roles(self, token: str) -> list[dict[str, Any]]:
        return list(self.roles)
