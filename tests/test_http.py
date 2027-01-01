import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from redrover_foundation.auth import Caller
from redrover_foundation.config import Settings
from redrover_foundation.http import create_app
from tests.fakes import FakeKeycloak, FakeRbac


def _settings(**overrides: object) -> Settings:
    values = {
        "require_auth": False,
        "client_id": "acme",
        "environment_id": "acme-primary",
        "public_issuer_url": "https://auth.primary.acme.platform.example/realms/red-rover",
        "issuer_url": "https://auth.primary.acme.platform.example/realms/red-rover",
    }
    values.update(overrides)
    return Settings(**values)


def _client(settings: Settings | None = None, keycloak: FakeKeycloak | None = None, rbac: FakeRbac | None = None) -> tuple[TestClient, FakeKeycloak, FakeRbac]:
    keycloak = keycloak or FakeKeycloak()
    rbac = rbac or FakeRbac()
    app = create_app(settings or _settings(), keycloak, rbac)
    return TestClient(app), keycloak, rbac


def test_health() -> None:
    client, _kc, _rbac = _client()
    assert client.get("/healthz").json() == {"status": "ok", "process": "foundation"}


def test_config() -> None:
    client, _kc, _rbac = _client()
    body = client.get("/v1/config").json()
    assert body["clientId"] == "foundation"
    assert body["seedClientId"] == "acme"
    assert body["publicIssuerUrl"] == "https://auth.primary.acme.platform.example/realms/red-rover"


def test_missing_bearer_is_401() -> None:
    client, _kc, _rbac = _client(_settings(require_auth=True, issuer_url="https://issuer.example/realms/red-rover"))
    assert client.get("/v1/clients").status_code == 401
    assert client.get("/v1/clients").json()["detail"] == "missing bearer token"


def _rsa_token(*, subject: str, issuer: str, audience: str = "foundation", environment: str = "acme-primary") -> tuple[str, object]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = jwt.encode(
        {
            "sub": subject,
            "iss": issuer,
            "aud": audience,
            "exp": int(time.time()) + 3600,
            "environment": environment,
        },
        private_key,
        algorithm="RS256",
    )
    return token, private_key.public_key()


def test_signed_non_admin_token_cannot_add_user(monkeypatch) -> None:
    issuer = "https://issuer.example/realms/red-rover"
    settings = _settings(require_auth=True, issuer_url=issuer, jwks_url=f"{issuer}/protocol/openid-connect/certs")
    client, _kc, _rbac = _client(settings)
    token, public_key = _rsa_token(subject="reader-1", issuer=issuer)

    class SigningKey:
        key = public_key

    class FakeJwks:
        def __init__(self, _url: str) -> None:
            return None

        def get_signing_key_from_jwt(self, _token: str) -> SigningKey:
            return SigningKey()

    monkeypatch.setattr("jwt.PyJWKClient", FakeJwks)
    response = client.post(
        "/v1/clients/acme/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"username": "alex.acme", "email": "alex.acme@example.com", "groups": ["GRP-product-a-discovery"], "roles": ["ROL-reader"]},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "admin action required"


def test_admin_creates_keycloak_and_rbac_user(monkeypatch) -> None:
    settings = _settings(require_auth=True, issuer_url="https://issuer.example/realms/red-rover")
    client, keycloak, rbac = _client(settings)

    def fake_authenticate(_settings: Settings, authorization: str | None) -> Caller:
        return Caller(subject="admin-1", token="admin-token")

    monkeypatch.setattr("redrover_foundation.http.authenticate", fake_authenticate)
    response = client.post(
        "/v1/clients/acme/users",
        headers={"Authorization": "Bearer admin-token"},
        json={
            "username": "alex.acme",
            "email": "alex.acme@example.com",
            "firstName": "Alex",
            "lastName": "Acme",
            "groups": ["GRP-product-a-discovery"],
            "roles": ["ROL-reader"],
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["temporaryPassword"]
    assert body["username"] == "alex.acme"
    assert "kc-1" in keycloak.users
    assert rbac.users["kc-1"]["groups"] == ["GRP-product-a-discovery"]


def test_rbac_failure_deletes_keycloak_user(monkeypatch) -> None:
    settings = _settings(require_auth=True, issuer_url="https://issuer.example/realms/red-rover")
    rbac = FakeRbac()
    rbac.fail_put = True
    client, keycloak, _rbac = _client(settings, rbac=rbac)

    def fake_authenticate(_settings: Settings, authorization: str | None) -> Caller:
        return Caller(subject="admin-1", token="admin-token")

    monkeypatch.setattr("redrover_foundation.http.authenticate", fake_authenticate)
    response = client.post(
        "/v1/clients/acme/users",
        headers={"Authorization": "Bearer admin-token"},
        json={"username": "alex.acme", "email": "alex.acme@example.com"},
    )
    assert response.status_code == 502
    assert response.json()["detail"] == "rbac user write failed"
    assert keycloak.deleted == ["kc-1"]
    assert keycloak.users == {}


def test_list_joins_keycloak_and_rbac() -> None:
    client, keycloak, rbac = _client()
    created = client.post(
        "/v1/clients/acme/users",
        json={"username": "alex.acme", "email": "alex.acme@example.com", "groups": ["GRP-product-a-discovery"], "roles": ["ROL-reader"]},
    )
    assert created.status_code == 201
    listed = client.get("/v1/clients/acme/users").json()["users"]
    assert listed[0]["username"] == "alex.acme"
    assert listed[0]["groups"] == ["GRP-product-a-discovery"]
    assert "temporaryPassword" not in listed[0]
    assert keycloak.users
    assert rbac.users


def test_duplicate_username_is_409() -> None:
    client, _kc, _rbac = _client()
    payload = {"username": "alex.acme", "email": "alex.acme@example.com"}
    assert client.post("/v1/clients/acme/users", json=payload).status_code == 201
    duplicate = client.post("/v1/clients/acme/users", json=payload)
    assert duplicate.status_code == 409
