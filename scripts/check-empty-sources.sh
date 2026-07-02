#!/usr/bin/env bash
set -euo pipefail
found=0
while IFS= read -r -d '' f; do
  if [[ ! -s "$f" ]]; then
    if [[ "$f" == *"__init__.py" ]]; then
      continue
    fi
    echo "Archivo vacio: $f"
    found=1
  fi
done < <(find . -type f \( -name '*.py' -o -name '*.jsx' -o -name '*.js' -o -name '*.ts' -o -name '*.tsx' \) \
  ! -path './node_modules/*' ! -path './backend/.venv/*' ! -path './dist/*' -print0)
exit "$found"
