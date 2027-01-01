# Tests

## Pytest

`tests/test_http.py` and `tests/test_web.py`. Current run: 9 passed.

| Test | What it checks |
| --- | --- |
| `test_health` | `GET /healthz` |
| `test_config` | public client `foundation`, seed client `acme`, public issuer |
| `test_missing_bearer_is_401` | auth on, no bearer |
| `test_signed_non_admin_token_cannot_add_user` | RS256 token whose RBAC access lacks `admin` is 403 |
| `test_admin_creates_keycloak_and_rbac_user` | admin create writes both stores and returns a temporary password |
| `test_rbac_failure_deletes_keycloak_user` | RBAC failure deletes the Keycloak user |
| `test_list_joins_keycloak_and_rbac` | list joins username and groups and omits the temporary password |
| `test_duplicate_username_is_409` | second create of the same username |
| `test_users_route_source_has_acme_label` | Users page source contains `Acme` and the app hash route is `#/users` |

Keycloak and RBAC are in-memory fakes. The signed-token test generates an RSA key and stubs `PyJWKClient`. The admin create test still stubs `authenticate`.

## Web

`web` `npm test` runs Vitest. `UsersPage.test.tsx` renders the Users page against a stubbed fetch and expects the heading `Acme`. Current run: 1 passed.

`npm run build` runs `tsc --noEmit` and Vite production build. Current run: passed.

## Manifests

`python3 scripts/check-manifests.py` parses the five base YAML files. Current run: passed.
