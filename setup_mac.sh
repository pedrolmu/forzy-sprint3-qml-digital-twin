#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# iCloud Desktop evicta binários da .venv. Sufixo .nosync mantém o ambiente local.
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  python3 -m venv "$ROOT/.venv.nosync"
  ln -sfn .venv.nosync .venv
fi
xattr -w 'com.apple.fileprovider.ignore#P' 1 "$ROOT/.venv" 2>/dev/null || true
if [ -d "$ROOT/.venv.nosync" ]; then
  xattr -w 'com.apple.fileprovider.ignore#P' 1 "$ROOT/.venv.nosync" 2>/dev/null || true
fi

PY="$ROOT/.venv/bin/python"
"$PY" -m pip install --upgrade pip wheel
"$PY" -m pip install 'setuptools<82'
"$PY" -m pip install -r requirements.txt
"$PY" scripts/validate_forzy_data.py
"$PY" scripts/smoke_test.py
echo "Ambiente FORZY pronto."
