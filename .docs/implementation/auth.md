# Auth

`authenticate` in `src/redrover_foundation/auth.py`.

| `REQUIRE_AUTH` | Caller |
| --- | --- |
| false | subject `local`, no token check |
| true | bearer JWT |

When auth is required:

1. Missing or non-bearer `Authorization` is 401 `missing bearer token`.
2. RS256 verify through PyJWT and `PyJWKClient`. Audience is `TOKEN_AUDIENCE` (default `foundation`). `exp` is required. Issuer claim is checked in application code, not by PyJWT `verify_iss`.
3. `iss` must equal `ISSUER_URL` or `PUBLIC_ISSUER_URL`. Failure is 401 `invalid bearer token`.
4. Claim `environment` or `red-rover:environment`, when present, must equal `ENVIRONMENT_ID`. Mismatch is 403 `environment mismatch`. A missing environment claim is accepted.
5. Empty `sub` is 401 `invalid bearer token`.

Admin routes call RBAC `GET /v1/subjects/{sub}/access` with the caller token. When auth is off, the caller is treated as having action `admin` and RBAC is not called for the gate. A caller whose access lacks `admin` is 403 `admin action required`.

`/v1/config` and the health routes do not require a token.
