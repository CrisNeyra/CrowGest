"""Sincroniza custom claims de Firebase Auth con el rol de negocio.

Uso (service account en FIREBASE_CREDENTIALS_JSON):

  uv run python scripts/sync_firebase_claims.py --uid UID --rol supervisor

El JWT queda con claim `role` para que la API aplique el mismo RBAC que la UI.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ALLOWED_ROLES = ("admin", "supervisor", "vendedor", "compras", "tesoreria", "contador")


def main() -> int:
    parser = argparse.ArgumentParser(description="Setea custom claims role en Firebase Auth")
    parser.add_argument("--uid", required=True)
    parser.add_argument("--rol", required=True, choices=ALLOWED_ROLES)
    args = parser.parse_args()

    creds = os.environ.get("FIREBASE_CREDENTIALS_JSON")
    if not creds:
        print("Definí FIREBASE_CREDENTIALS_JSON (path o JSON)", file=sys.stderr)
        return 1

    import firebase_admin
    from firebase_admin import auth, credentials

    try:
        payload = json.loads(creds)
        cred = credentials.Certificate(payload)
    except json.JSONDecodeError:
        cred = credentials.Certificate(creds)
    firebase_admin.initialize_app(cred)
    auth.set_custom_user_claims(args.uid, {"role": args.rol})
    print(f"Claims actualizados: uid={args.uid} role={args.rol}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
