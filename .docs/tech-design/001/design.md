# Foundation admin application and Acme user add

## Requirements overview

`red-rover-foundation` is the administrative application that sits on the foundation applications. It will expose client product design and other administrative features. Some of those features belong to Red Rover admins. Some belong to client admins.

Client applications call hub, graph, and harness on each service’s own interface. Each of those services authenticates the caller and restricts the call with RBAC. The foundation application is the administrative UI. It is not a gateway in front of hub, graph, or harness.

This first enhancement creates the application and one Red Rover admin experience:

1. Application structure: React frontend, Python API, one image, one process.
2. Visual shell styled like the current local workbench at [`red-rover-local/admin`](/Users/kevinprice41/Development/RedRover/red-rover-local/admin). This application will eventually replace that workbench. `001` leaves the workbench running.
3. Sign-in through Keycloak realm `red-rover`.
4. A Red Rover admin can list users and add a user to the seeded Acme client. Adding a user creates the Keycloak identity and the RBAC catalog user.
5. Client-admin user management, product design, and the remaining administrative features stay later enhancements.
6. Companion [`red-rover-gitops` `004`](/Users/kevinprice41/Development/RedRover/red-rover-gitops/.docs/tech-design/004/design.md) deploys the app with Flux. Companion [`red-rover-local` `004`](/Users/kevinprice41/Development/RedRover/red-rover-local/.docs/tech-design/004/design.md) runs the same GitOps solution on the laptop.

The seeded client is tenant `acme` in environment `acme-primary`. Hub corpus clients `CLI-01` and `CLI-02` remain product-world documents.

Grill decisions this design takes:

| Question | Decision |
| --- | --- |
| Backend language | Python. Graph, harness, and RBAC already use FastAPI, PyJWT, and httpx. |
| Who adds users in `001` | Red Rover admins only. The caller must resolve with action `admin`. |
| What add-user writes | Keycloak user plus RBAC `PUT /v1/users`. |
| Client call path | Client apps call document-hub, semantic-gateway, and harness control directly. |
| Foundation admin app | Operator UI. Client namespaces cannot call it. |
| Admin accounts and client credentials | Created by hand in Keycloak after setup. Manuals live in local and GitOps. |
| First password | Create returns a temporary password once. The user changes it at first login. |
| Groups and roles | Assign from the current RBAC seed catalog. |

## Current state

This repository has no process, image, or deploy manifest. The only tracked artifact is [`.docs/red-rover-foundation.drawio`](../../red-rover-foundation.drawio).

The Reference Architecture tab places a Foundation Interface Application above Red Rover Hub, Red Rover Graph, and Red Rover Agent Harness. Product Discovery, Product Design, Product Architecture, Technical Design, Development, Deployment, and Operations enter through that administrative application. Client applications still call the hub, graph, and harness services those products use. Each of those services already authenticates and applies RBAC.

Current runtime facts:

| Fact | Current state |
| --- | --- |
| Tenant client | GitOps `clientId: acme`, `environmentId: acme-primary` |
| Identity | Keycloak `26.8.4` in namespace `identity`, realm `red-rover` |
| Realm users | `users: []`. Users are created in Keycloak, not imported |
| Realm clients | `document-hub`, `semantic-gateway`, `agent-harness`, `rbac`, `grafana` |
| Grants | RBAC in `foundations`. Seed has roles and groups. `rbac.users` is empty |
| Hub, graph, harness | Verify JWT, then load RBAC access and restrict the call |
| Client traffic today | GitOps `002` lets `acme` call document-hub and rbac. Gateway and harness control are closed to `acme` |
| Local workbench | React 19 hash-routed shell on port 4180. It does not manage users |
| Platform identity | Identity Center is AWS operator access. Keycloak is installed later by GitOps |

```mermaid
flowchart TB
  subgraph today [Current Acme path]
    Client["acme client app"]
    AdminWB["local admin workbench"]
    KC["Keycloak realm red-rover"]
    RBAC["rbac"]
    Hub["document-hub"]
    GW["semantic-gateway"]
    Harness["harness"]
  end

  Client --> Hub
  Client --> RBAC
  Client -.->|"blocked today"| GW
  Client -.->|"blocked today"| Harness
  AdminWB --> Hub
  AdminWB --> Harness
  Hub --> RBAC
  GW --> RBAC
  Harness --> RBAC
```

There is no administrative UI that creates a Keycloak user or an RBAC catalog user.

## Target application

One repository, one image, one process. The process listens on `8080`. It serves `/healthz`, `/readyz`, `/v1`, and the built React tree. Unknown browser paths fall back to `index.html`.

```text
red-rover-foundation/
  README.md
  pyproject.toml
  web/                  React 19 + Vite shell
  src/redrover_foundation/
  tests/
  deploy/docker/Dockerfile
  deploy/kustomize/base/
  scripts/check-manifests.py
  .docs/
```

Python package `red-rover-foundation` version `0.1.0`. Console script `red-rover-foundation`. The web tree builds to `web/dist`.

The backend is a BFF for the admin UI. The browser talks to this process and to Keycloak. The browser does not call Keycloak Admin REST or RBAC admin routes. Client applications do not call this process.

```mermaid
flowchart LR
  Admin["Red Rover admin"]
  Client["acme client app"]
  Found["foundation admin UI"]
  KC["Keycloak"]
  RBAC["rbac"]
  Hub["document-hub"]
  GW["semantic-gateway"]
  Harness["harness control"]

  Admin -->|"PKCE"| KC
  Admin --> Found
  Found -->|"Admin REST"| KC
  Found --> RBAC
  Client --> Hub
  Client --> GW
  Client --> Harness
  Client --> RBAC
  Hub --> GW
  Harness --> Hub
  Harness --> GW
```

`001` wires Keycloak and RBAC for the admin UI. Hub, graph, and harness keep their own client interfaces. GitOps `004` opens `acme` to those three Services.

### Process settings

| Env | Acme value | Purpose |
| --- | --- | --- |
| `LISTEN_HOST` | `0.0.0.0` | bind |
| `LISTEN_PORT` | `8080` | bind |
| `CLIENT_ID` | `acme` | seeded tenant client |
| `ENVIRONMENT_ID` | `acme-primary` | environment claim and user attribute |
| `REQUIRE_AUTH` | `true` | verify JWT |
| `ISSUER_URL` | `https://auth.primary.acme.platform.example/realms/red-rover` | issuer used to verify JWT `iss` |
| `PUBLIC_ISSUER_URL` | same as `ISSUER_URL` on Acme | issuer the browser uses for PKCE |
| `JWKS_URL` | `http://keycloak.identity.svc:8080/realms/red-rover/protocol/openid-connect/certs` | JWKS |
| `TOKEN_AUDIENCE` | `foundation` | access-token audience |
| `RBAC_URL` | `http://rbac.foundations.svc:8080` | grant catalog |
| `KEYCLOAK_ADMIN_URL` | `http://keycloak.identity.svc:8080` | Admin REST base |
| `KEYCLOAK_REALM` | `red-rover` | realm |
| `KEYCLOAK_ADMIN_CLIENT_ID` | `foundation-admin` | confidential client |
| `KEYCLOAK_ADMIN_CLIENT_SECRET` | Secret `foundation-admin` | client credentials created by hand after setup |
| `WEB_ROOT` | `/app/web` | built React tree |

Local source runs may set `REQUIRE_AUTH=false`. Cluster profiles set `REQUIRE_AUTH=true`.

### Auth

1. `REQUIRE_AUTH=false` returns caller `local` with unrestricted admin access. Tests and source runs use this mode.
2. Missing or non-bearer `Authorization` is 401 `missing bearer token`.
3. JWKS RS256 verify, audience `foundation`, future `exp`. `iss` must equal `ISSUER_URL`, or `PUBLIC_ISSUER_URL` when that value is set. Failure is 401 `invalid bearer token`.
4. Environment claim `environment` or `red-rover:environment`, when present, must equal `ENVIRONMENT_ID`. Mismatch is 403 `environment mismatch`.
5. Load RBAC access with `GET {RBAC_URL}/v1/subjects/{sub}/access`, forwarding the caller token.
6. Admin routes require `admin` in `access.actions`.

The first Red Rover admin is created by hand after setup. The setup manuals tell the operator to create that Keycloak user and the matching RBAC operator row. This application does not bootstrap that admin.

```mermaid
sequenceDiagram
  participant UI as React shell
  participant KC as Keycloak
  participant API as foundation
  participant RBAC as rbac

  UI->>KC: authorization code + PKCE, client foundation
  KC-->>UI: access token aud foundation and rbac
  UI->>API: Authorization Bearer
  API->>KC: JWKS verify
  API->>RBAC: GET /v1/subjects/{sub}/access
  RBAC-->>API: actions, grants, denies
  alt admin action present
    API-->>UI: admin payload
  else
    API-->>UI: 403 admin action required
  end
```

`GET /v1/config` does not authenticate. It returns `PUBLIC_ISSUER_URL`, realm `red-rover`, public client id `foundation`, `CLIENT_ID`, and `ENVIRONMENT_ID`. Tokens stay in memory for the tab session.

### Seeded Acme client

`GET /v1/clients` returns:

```json
{
  "clients": [
    {
      "id": "acme",
      "environmentId": "acme-primary",
      "name": "Acme"
    }
  ]
}
```

`001` has one client. New Keycloak users receive attribute `environment=acme-primary`.

### Add user

A Red Rover admin opens Users and submits username, email, given name, family name, RBAC groups, and RBAC roles. The API generates a temporary password when the form omits one. The new user must change that password at first Keycloak login (`UPDATE_PASSWORD`).

1. Authenticate the caller and require `admin`.
2. Reject a missing username or email with 400.
3. Create the Keycloak user through Admin REST with the `foundation-admin` service account.
4. Read the created user id. That id is the JWT `sub`.
5. Allocate RBAC display id `USR-` plus a short unique suffix when the form omits `id`.
6. `PUT {RBAC_URL}/v1/users` with the caller token.
7. If RBAC put fails after Keycloak create, delete the Keycloak user and return 502 `rbac user write failed`.

```mermaid
sequenceDiagram
  participant Admin as Red Rover admin
  participant UI as Users page
  participant API as foundation
  participant KC as Keycloak Admin REST
  participant RBAC as rbac

  Admin->>UI: add user on Acme
  UI->>API: POST /v1/clients/acme/users
  API->>API: JWT and admin gate
  API->>KC: create user, environment=acme-primary
  KC-->>API: user id
  API->>RBAC: PUT /v1/users with caller token
  alt RBAC accepts
    API-->>UI: joined user and temporary password
  else RBAC fails
    API->>KC: delete user
    API-->>UI: 502
  end
```

List users joins Keycloak users whose `environment` attribute equals `ENVIRONMENT_ID` with RBAC `GET /v1/users` on `sub`. `001` does not add edit, disable, or delete.

Group and role pickers load the current RBAC seed catalog: `GRP-product-a-discovery`, `GRP-product-a-architecture`, `GRP-foundation-operator`, `GRP-product-a-runner`, `ROL-reader`, `ROL-author`, `ROL-runner`, `ROL-operator`.

### HTTP contract

| Method | Path | Auth | Behavior |
| --- | --- | --- | --- |
| GET | `/healthz` | none | `{ "status": "ok", "process": "foundation" }` |
| GET | `/readyz` | none | Keycloak JWKS reachable and RBAC `/readyz` |
| GET | `/v1/config` | none | public OIDC and client seed |
| GET | `/v1/me` | bearer | caller `sub`, actions, grants, denies, `admin` boolean |
| GET | `/v1/clients` | admin | seeded client list |
| GET | `/v1/clients/{clientId}/users` | admin | joined users. Unknown client is 404 |
| POST | `/v1/clients/{clientId}/users` | admin | create Keycloak user and RBAC user |
| GET | `/v1/groups` | admin | RBAC groups |
| GET | `/v1/roles` | admin | RBAC roles |
| GET | other | none | static file or SPA fallback |

`POST /v1/clients/acme/users` body:

```json
{
  "username": "alex.acme",
  "email": "alex.acme@example.com",
  "firstName": "Alex",
  "lastName": "Acme",
  "groups": ["GRP-product-a-discovery"],
  "roles": ["ROL-reader"]
}
```

Success `201` includes `temporaryPassword`. List does not return passwords.

### React shell

Match the local workbench identity: paper background, wine and rover-red accents, DM Sans and Space Grotesk, left rail, wordmark. Copy [`admin/src/styles.css`](/Users/kevinprice41/Development/RedRover/red-rover-local/admin/src/styles.css) tokens and [`admin/src/assets/`](/Users/kevinprice41/Development/RedRover/red-rover-local/admin/src/assets).

| Group | Item | Route |
| --- | --- | --- |
| Client | Users | `#/users` |
| Session | signed-in user, sign out | rail |

Default route is Users. The Users page shows the Acme client, the joined user table, the add-user form, and the temporary password once. Unauthenticated visits start Keycloak PKCE.

### Image and manifests

Dockerfile: Node 22 build of `web/`, Python 3.12 runtime, user `65532`, listen `8080`, command `red-rover-foundation`.

Kubernetes base, namespace `foundations`: ServiceAccount `foundation`, ConfigMap `foundation`, Deployment `foundation`, Service `foundation` port 8080. Secret `foundation-admin` is created after setup from the manuals. This repository does not store the secret value.

Laptop image tag is `red-rover/foundation:latest`. Tenant promotion pins a digest.

## New and enhanced

### New

- Foundation administrative application: Python API, React shell, image, base manifests
- Keycloak public client `foundation` and confidential client `foundation-admin`
- Red Rover admin Users experience for the seeded Acme client
- Setup manuals for hand-created Keycloak admin credentials and the first Red Rover admin

### Enhanced

- None in this empty repository

### Unchanged

- Hub, graph, and harness application code and their own client interfaces
- RBAC application code and seed groups
- Local Compose admin workbench
- Realm import `users: []`

## Data model

This application stores no grant catalog and no password database. Keycloak remains identity. RBAC remains grants.

```mermaid
erDiagram
  CLIENT ||--o{ USER : scopes
  USER ||--|| KEYCLOAK_USER : identity
  USER ||--o| RBAC_USER : catalog
  RBAC_USER ||--o{ GROUP : memberOf
  RBAC_USER ||--o{ ROLE : assumes

  CLIENT {
    string id
    string environmentId
  }
  KEYCLOAK_USER {
    string id
    string username
    string environment
  }
  RBAC_USER {
    string sub
    string id
  }
```

## References needed for implementation

| Artifact | Why |
| --- | --- |
| [`.docs/red-rover-foundation.drawio`](../../red-rover-foundation.drawio) | Administrative application placement |
| [`red-rover-local/admin/src/styles.css`](/Users/kevinprice41/Development/RedRover/red-rover-local/admin/src/styles.css) | Visual identity |
| [`red-rover-rbac/.docs/implementation/http.md`](/Users/kevinprice41/Development/RedRover/red-rover-rbac/.docs/implementation/http.md) | `PUT /v1/users` and admin gate |
| [`red-rover-hub/.docs/implementation/auth.md`](/Users/kevinprice41/Development/RedRover/red-rover-hub/.docs/implementation/auth.md) | Hub client interface restriction |
| [`red-rover-graph/.docs/implementation/gateway.md`](/Users/kevinprice41/Development/RedRover/red-rover-graph/.docs/implementation/gateway.md) | Graph client interface restriction |
| [`red-rover-agent-harness/.docs/implementation/auth.md`](/Users/kevinprice41/Development/RedRover/red-rover-agent-harness/.docs/implementation/auth.md) | Harness client interface restriction |
| Local manual [`red-rover-local/.docs/setup/keycloak-admin.md`](/Users/kevinprice41/Development/RedRover/red-rover-local/.docs/setup/keycloak-admin.md) | Laptop Keycloak hand setup |
| GitOps manual [`red-rover-gitops/.docs/setup/keycloak-admin.md`](/Users/kevinprice41/Development/RedRover/red-rover-gitops/.docs/setup/keycloak-admin.md) | Tenant Keycloak hand setup |
| GitOps companion [`004`](/Users/kevinprice41/Development/RedRover/red-rover-gitops/.docs/tech-design/004/design.md) | Flux deploy and client traffic |
| Local companion [`004`](/Users/kevinprice41/Development/RedRover/red-rover-local/.docs/tech-design/004/design.md) | Laptop Flux and `:latest` builds |

## Tests

1. `GET /healthz` returns process `foundation`.
2. `GET /v1/config` returns public client `foundation`, seeded client `acme`, and `PUBLIC_ISSUER_URL`.
3. Missing bearer on `GET /v1/clients` is 401 when `REQUIRE_AUTH=true`.
4. A signed token whose RBAC access lacks `admin` is 403 on `POST /v1/clients/acme/users`.
5. An admin token creates a Keycloak user and an RBAC user.
6. When RBAC put fails, the Keycloak user is deleted.
7. `GET /v1/clients/acme/users` joins Keycloak username and RBAC groups.
8. Duplicate username or email is 409.
9. React typecheck and production build succeed. The Users route renders the Acme client label.

## Lint and related checks

- `ruff check src tests scripts` with line length 160 and select `E`, `F`, `I`, `UP`, `B`
- `pytest -q`
- `tsc --noEmit` and Vite build for `web/`
- `python3 scripts/check-manifests.py` requires namespace `foundations`, `ISSUER_URL`, `PUBLIC_ISSUER_URL`, `JWKS_URL`, `RBAC_URL`, `TOKEN_AUDIENCE`, and `KEYCLOAK_ADMIN_URL`

The useful check is that only a Red Rover admin can add an Acme user, and that a successful add leaves both a Keycloak identity and an RBAC catalog row.
