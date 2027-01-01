"""Process configuration."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    listen_host: str = Field(default="0.0.0.0", alias="LISTEN_HOST")
    listen_port: int = Field(default=8080, alias="LISTEN_PORT")
    client_id: str = Field(default="acme", alias="CLIENT_ID")
    environment_id: str = Field(default="acme-primary", alias="ENVIRONMENT_ID")
    require_auth: bool = Field(default=False, alias="REQUIRE_AUTH")
    issuer_url: str = Field(default="", alias="ISSUER_URL")
    public_issuer_url: str = Field(default="", alias="PUBLIC_ISSUER_URL")
    jwks_url: str = Field(default="", alias="JWKS_URL")
    audience: str = Field(default="foundation", alias="TOKEN_AUDIENCE")
    rbac_url: str = Field(default="http://rbac.foundations.svc:8080", alias="RBAC_URL")
    keycloak_admin_url: str = Field(default="http://keycloak.identity.svc:8080", alias="KEYCLOAK_ADMIN_URL")
    keycloak_realm: str = Field(default="red-rover", alias="KEYCLOAK_REALM")
    keycloak_admin_client_id: str = Field(default="foundation-admin", alias="KEYCLOAK_ADMIN_CLIENT_ID")
    keycloak_admin_client_secret: str = Field(default="", alias="KEYCLOAK_ADMIN_CLIENT_SECRET")
    web_root: str = Field(default="", alias="WEB_ROOT")

    def browser_issuer(self) -> str:
        return (self.public_issuer_url or self.issuer_url).rstrip("/")

    def accepted_issuers(self) -> set[str]:
        issuers = {self.issuer_url.rstrip("/")} if self.issuer_url else set()
        if self.public_issuer_url:
            issuers.add(self.public_issuer_url.rstrip("/"))
        return {item for item in issuers if item}


def load_settings() -> Settings:
    return Settings()
