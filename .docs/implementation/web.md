# Web

`web/` is a React 19 and Vite application. Production build output is `web/dist`. The image copies that tree to `/app/web` and sets `WEB_ROOT=/app/web`.

`App` defaults the hash to `#/users`. After config load it finishes a PKCE callback or starts sign-in. Tokens stay in JavaScript memory. The PKCE verifier stays in `sessionStorage` key `foundation.pkce`.

Public client id is `foundation`. The browser uses `publicIssuerUrl` from `GET /v1/config`. Redirect URI is the page origin with path `/`.

The Users page loads `/v1/clients`, then users, groups, and roles for the first client. The seeded client label is `Acme`. The form posts username, email, names, one group, and one role. A successful create shows the temporary password once.

Vite dev server proxies `/v1`, `/healthz`, and `/readyz` to `http://127.0.0.1:8080`. That proxy is for source development. The cluster image does not use it.

Sign-out clears memory tokens and redirects to the Keycloak logout endpoint.
