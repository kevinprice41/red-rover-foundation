#!/usr/bin/env python3
"""Parse foundation Kubernetes manifests."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "deploy" / "kustomize" / "base"
REQUIRED = ("foundations", "ISSUER_URL", "PUBLIC_ISSUER_URL", "JWKS_URL", "RBAC_URL", "TOKEN_AUDIENCE", "KEYCLOAK_ADMIN_URL")


def main() -> int:
    files = sorted(BASE.glob("*.yaml"))
    if not files:
        print("no base manifests", file=sys.stderr)
        return 1
    combined = ""
    for path in files:
        text = path.read_text()
        if "kind:" not in text:
            print(f"{path} is missing kind", file=sys.stderr)
            return 1
        combined += text + "\n"
    for required in REQUIRED:
        if required not in combined:
            print(f"missing {required}", file=sys.stderr)
            return 1
    print(f"parsed {len(files)} manifests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
