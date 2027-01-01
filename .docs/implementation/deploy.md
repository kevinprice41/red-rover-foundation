# Deploy

## Image

`deploy/docker/Dockerfile` builds the web tree with Node 22, then installs the Python package on `python:3.12-slim`. The process user is `65532`. Exposed port is `8080`. Command is `red-rover-foundation`.

## Kubernetes base

`deploy/kustomize/base/` holds ServiceAccount `foundation`, ConfigMap `foundation`, Deployment `foundation`, and ClusterIP Service `foundation` in namespace `foundations`.

| Item | Base value |
| --- | --- |
| Image | `red-rover/foundation:latest` |
| Client | `acme` |
| Environment | `acme-primary` |
| Issuer | `https://auth.REPLACE_WITH_ENVIRONMENT_DOMAIN/realms/red-rover` |
| Audience | `foundation` |
| RBAC | `http://rbac.foundations.svc:8080` |
| Keycloak admin | `http://keycloak.identity.svc:8080` |
| Realm | `red-rover` |
| Admin client | `foundation-admin` |
| Probes | `/readyz` and `/healthz` on port `http` |

The base has no Ingress and no node selector. GitOps adds the tenant Ingress, node selector, resource requests, and image pin `pin-at-release`. Local applies its own NodePort `30885` and image `red-rover/foundation:local`.

`scripts/check-manifests.py` requires namespace `foundations` and env names `ISSUER_URL`, `PUBLIC_ISSUER_URL`, `JWKS_URL`, `RBAC_URL`, `TOKEN_AUDIENCE`, and `KEYCLOAK_ADMIN_URL`.
