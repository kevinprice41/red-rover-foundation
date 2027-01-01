# HTTP

`create_app` in `src/redrover_foundation/http.py` builds the FastAPI app. `cli.main` loads settings and runs uvicorn. OpenAPI docs are off.

| Method | Path | Auth | Behavior |
| --- | --- | --- | --- |
| GET | `/healthz` | none | `{"status":"ok","process":"foundation"}` |
| GET | `/readyz` | none | Keycloak JWKS and RBAC `/readyz`. 200 `{"status":"ready"}` or 503 `{"status":"not-ready"}` |
| GET | `/v1/config` | none | Public issuer, realm, client `foundation`, seeded client id, environment id |
| GET | `/v1/me` | bearer when `REQUIRE_AUTH=true` | Caller subject, actions, grants, denies, and `admin` |
| GET | `/v1/clients` | admin | One client: settings client id, environment id, name `Acme` |
| GET | `/v1/clients/{clientId}/users` | admin | Joined Keycloak users and RBAC catalog rows |
| POST | `/v1/clients/{clientId}/users` | admin | Create Keycloak user and RBAC user. 201 includes `temporaryPassword` |
| GET | `/v1/groups` | admin | RBAC group catalog |
| GET | `/v1/roles` | admin | RBAC role catalog |

Unknown client id is 404 `unknown client`. Missing username or email is 400. Duplicate username or email is 409. RBAC write failure deletes the Keycloak user and returns 502 `rbac user write failed`.

When `WEB_ROOT` is a directory, `/assets` is static and other paths fall back to `index.html`.

Create body fields: `username`, `email`, `firstName`, `lastName`, `groups`, `roles`, optional `id`, optional `temporaryPassword`. A missing password becomes `Tmp-` plus 12 random letters and digits. A missing id becomes `USR-` plus 6 hex characters.
