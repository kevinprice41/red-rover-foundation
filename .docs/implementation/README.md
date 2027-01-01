# Foundation implementation

Current state of `red-rover-foundation`, taken from source, tests, the image, and the Kubernetes base in this working tree.

This repository is the administrative application. One image starts one process: `red-rover-foundation`. Listen address is `LISTEN_HOST:LISTEN_PORT` (default `0.0.0.0:8080`). The process serves the HTTP API and, when `WEB_ROOT` exists, the built React shell.

Client applications do not call this process. They call document-hub, semantic-gateway, and harness on those services’ own interfaces. This process talks to Keycloak Admin REST and to RBAC for the admin UI.

Cluster GitOps and the laptop profile live in companion repositories. This repository does not know about k3d, MinIO, or NodePorts.

## Pages

| Page | Contents |
| --- | --- |
| [http.md](http.md) | Every HTTP route, status code, and auth requirement |
| [auth.md](auth.md) | JWT verification, caller subject, and the admin gate |
| [users.md](users.md) | List and add users for the seeded client |
| [web.md](web.md) | React shell, PKCE sign-in, and the Users page |
| [config.md](config.md) | Every setting and its default |
| [deploy.md](deploy.md) | Image and Kubernetes base |
| [tests.md](tests.md) | What the suites cover and the current check results |

## Logical breakdown

| Path | What it is |
| --- | --- |
| `src/redrover_foundation/` | CLI, settings, JWT auth, HTTP API, Keycloak client, RBAC client |
| `web/` | React 19 shell. Hash route `#/users`. Vite build |
| `deploy/docker/Dockerfile` | Node web build, then `python:3.12-slim`. Command `red-rover-foundation` |
| `deploy/kustomize/base/` | ServiceAccount, ConfigMap, Deployment, Service in namespace `foundations` |
| `tests/` | Pytest suite. Current run: 9 passed |
| `web/src/pages/UsersPage.test.tsx` | Vitest render of the Acme label |
| `scripts/check-manifests.py` | Parses the base YAML files and checks required keys |

## How it works

```mermaid
flowchart LR
  Admin["Red Rover admin"]
  UI["foundation UI"]
  KC["Keycloak"]
  RBAC["rbac"]
  Client["client app"]
  Hub["document-hub"]
  GW["semantic-gateway"]
  Harness["harness"]

  Admin -->|"PKCE"| KC
  Admin --> UI
  UI -->|"Admin REST"| KC
  UI --> RBAC
  Client --> Hub
  Client --> GW
  Client --> Harness
```

`REQUIRE_AUTH=false` treats the caller as subject `local` with action `admin`. Cluster profiles set `REQUIRE_AUTH=true`. The first Red Rover admin is created by hand after setup. This process does not create that admin.

## Checks

Current working tree:

- `ruff check src tests scripts` passes
- `pytest -q` passes 9 tests
- `web` `npm test` passes the Users page render
- `web` `npm run build` passes
- `python3 scripts/check-manifests.py` parses 5 manifests

## Current limits

- One seeded client. Unknown client ids return 404.
- The UI lists and adds users. It does not edit groups after create, and it does not manage products.
- `REQUIRE_AUTH` defaults to false so source runs and tests can call the API without Keycloak.
- `/readyz` pings Keycloak JWKS and RBAC `/readyz`. It does not require the `foundation-admin` client secret. Add-user fails until that secret exists and the service account can manage users.
- The Kubernetes base uses placeholder issuer host `auth.REPLACE_WITH_ENVIRONMENT_DOMAIN`. GitOps supplies the tenant host. Local supplies localhost.
