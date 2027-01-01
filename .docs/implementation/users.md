# Users

Add-user writes two systems and rolls back the first if the second fails.

```mermaid
sequenceDiagram
  participant UI as foundation UI
  participant API as foundation API
  participant KC as Keycloak Admin REST
  participant RBAC as rbac

  UI->>API: POST /v1/clients/acme/users
  API->>KC: client credentials foundation-admin
  API->>KC: create user, environment attribute, temporary password
  API->>RBAC: PUT /v1/users with caller token
  alt RBAC write fails
    API->>KC: delete user
    API-->>UI: 502
  else success
    API-->>UI: 201 and temporaryPassword
  end
```

Keycloak client credentials use `KEYCLOAK_ADMIN_CLIENT_ID` and `KEYCLOAK_ADMIN_CLIENT_SECRET` against `{KEYCLOAK_ADMIN_URL}/realms/{realm}/protocol/openid-connect/token`. Admin REST is `{KEYCLOAK_ADMIN_URL}/admin/realms/{realm}`.

Created users are enabled, email verified, attribute `environment` set to `ENVIRONMENT_ID`, credential temporary, required action `UPDATE_PASSWORD`.

List filters Keycloak users whose `environment` attribute contains `ENVIRONMENT_ID`, then joins RBAC `GET /v1/users` by `sub`. The list response omits `temporaryPassword`.

The service account needs Keycloak `realm-management` roles `manage-users`, `view-users`, and `query-users`. Those roles are assigned by hand after setup. The setup manuals are in the GitOps and local repositories.
