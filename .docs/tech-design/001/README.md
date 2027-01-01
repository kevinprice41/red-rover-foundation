# 001 Foundation admin application and Acme user add

| Field | Value |
| --- | --- |
| sequence | `001` |
| date | 2027-01-01 |
| title | Foundation admin application and Acme user add |
| supersedes | none |
| baseline | empty repository, except the reference architecture at [`.docs/red-rover-foundation.drawio`](../../red-rover-foundation.drawio) |
| repository | `red-rover-foundation` |
| status | accepted |

Repository history: [`../README.md`](../README.md).

## Requirements artifacts

- User request, 2027-01-01: `red-rover-foundation` holds the administrative application that sits on the foundation applications
- User request, 2027-01-01: React frontend; backend language left to this design; style like the local workbench; first experience adds users to the seeded Acme client
- User clarification, 2027-01-01: tenant client `acme`; add user creates Keycloak identity and RBAC catalog user; Red Rover admins only
- Grill, 2027-01-01: client apps call hub, graph, and harness on each service’s own restricted interface; the foundation application is the admin UI
- Grill, 2027-01-01: Keycloak admin credentials and the first Red Rover admin are created by hand after setup
- Reference Architecture tab of [`.docs/red-rover-foundation.drawio`](../../red-rover-foundation.drawio)
- Local and GitOps setup manuals for Keycloak hand setup

## Documents

| Document | Contents |
| --- | --- |
| [design.md](design.md) | Application structure, auth, Acme user-add flow, HTTP contract, UI, tests, lint |
| [plan.md](plan.md) | Implementation plan |

Companion enhancements for the same change:

- `red-rover-gitops/.docs/tech-design/004/`
- `red-rover-local/.docs/tech-design/004/`

This repository owns the foundation administrative application: React shell, Python API, Keycloak sign-in, and the Red Rover admin experience that adds users to the seeded Acme client.
