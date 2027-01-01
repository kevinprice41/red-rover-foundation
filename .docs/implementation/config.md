# Config

`Settings` in `src/redrover_foundation/config.py` loads environment variables and an optional `.env`. Extra keys are ignored.

| Field | Env | Default |
| --- | --- | --- |
| `listen_host` | `LISTEN_HOST` | `0.0.0.0` |
| `listen_port` | `LISTEN_PORT` | `8080` |
| `client_id` | `CLIENT_ID` | `acme` |
| `environment_id` | `ENVIRONMENT_ID` | `acme-primary` |
| `require_auth` | `REQUIRE_AUTH` | `false` |
| `issuer_url` | `ISSUER_URL` | empty |
| `public_issuer_url` | `PUBLIC_ISSUER_URL` | empty |
| `jwks_url` | `JWKS_URL` | empty |
| `audience` | `TOKEN_AUDIENCE` | `foundation` |
| `rbac_url` | `RBAC_URL` | `http://rbac.foundations.svc:8080` |
| `keycloak_admin_url` | `KEYCLOAK_ADMIN_URL` | `http://keycloak.identity.svc:8080` |
| `keycloak_realm` | `KEYCLOAK_REALM` | `red-rover` |
| `keycloak_admin_client_id` | `KEYCLOAK_ADMIN_CLIENT_ID` | `foundation-admin` |
| `keycloak_admin_client_secret` | `KEYCLOAK_ADMIN_CLIENT_SECRET` | empty |
| `web_root` | `WEB_ROOT` | empty |

`browser_issuer()` returns `PUBLIC_ISSUER_URL` when set, otherwise `ISSUER_URL`. `accepted_issuers()` is the set of those two values.

The Kubernetes base sets `REQUIRE_AUTH=true` and reads client, environment, issuers, JWKS, RBAC, and Keycloak admin URL from ConfigMap `foundation`. The admin client secret comes from Secret `foundation-admin` key `client_secret`. The base Secret ref is required. GitOps marks that ref optional so the Deployment can become Ready before the secret is written by hand.
