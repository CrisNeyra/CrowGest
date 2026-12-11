"""Sincroniza custom claims de Firebase Auth con el rol de negocio.

Uso (service account en FIREBASE_CREDENTIALS_JSON):

  uv run python scripts/sync_firebase_claims.py --uid UID --rol supervisor

Preferí PATCH /api/v1/usuarios/{uid}/rol desde Configuracion; este script es fallback.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.firebase_claims import sync_role_claims
from app.core.rbac import ALLOWED_ROLES
from app.core.settings import get_settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Setea custom claims role en Firebase Auth")
    parser.add_argument("--uid", required=True)
    parser.add_argument("--rol", required=True, choices=ALLOWED_ROLES)
    args = parser.parse_args()

    settings = get_settings()
    sync_role_claims(args.uid, args.rol, settings)
    print(f"Claims actualizados: uid={args.uid} role={args.rol}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
