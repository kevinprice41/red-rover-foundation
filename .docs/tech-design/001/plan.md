# Implementation plan: 001 Foundation admin application and Acme user add

This plan executes [`design.md`](design.md). It does not replace that design.

Branch: `tech-design/001`

Companion plans: `red-rover-gitops/.docs/tech-design/004/plan.md`, `red-rover-local/.docs/tech-design/004/plan.md`.

## Order

1. Create the process skeleton, settings, and JWT auth.
2. Implement Keycloak Admin REST and RBAC clients.
3. Implement the HTTP contract and Acme user-add flow.
4. Add the React shell styled like the local workbench.
5. Add the image, Kubernetes base, tests, and manifest checks.

Do this repository before GitOps `004` and local `004`. Those companions deploy this image.

## Work

Create the tree named in the design. Package `red-rover-foundation` `0.1.0`, console script `red-rover-foundation`. Match the sibling FastAPI layout: settings, auth, HTTP, CLI.

Listen on `8080`. Serve `/healthz`, `/readyz`, `/v1`, and `WEB_ROOT`. Unknown browser paths return `index.html`.

Auth follows the six design steps. Admin routes require `admin` in RBAC access. `GET /v1/config` stays unauthenticated.

`POST /v1/clients/{clientId}/users` creates the Keycloak user, writes RBAC `PUT /v1/users` with the caller token, and deletes the Keycloak user when the RBAC write fails. Success `201` includes `temporaryPassword`. Duplicate username or email is 409.

The React shell uses hash routes, default `#/users`, PKCE against public client `foundation`, and in-memory tokens. Copy visual tokens and assets from the local workbench.

Dockerfile: Node 22 builds `web/`, Python 3.12 runtime, user `65532`, command `red-rover-foundation`. Laptop tag `red-rover/foundation:latest`.

Kubernetes base in namespace `foundations`: ServiceAccount, ConfigMap, Deployment, Service `foundation` port 8080. Do not store Secret `foundation-admin`.

## Tests

Implement the nine design tests. Stub Keycloak Admin REST and RBAC in unit tests.

## Checks

- `ruff check src tests scripts`
- `pytest -q`
- `tsc --noEmit` and Vite build
- `python3 scripts/check-manifests.py`

## Close-out

After implementation: grill, update `.docs/implementation/`, then open the pull request with sequence `001`, date `2027-01-01`, and title `Foundation admin application and Acme user add`.
