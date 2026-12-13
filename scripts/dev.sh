#!/usr/bin/env bash
# Start Django, the Celery worker, Celery beat and Vite together. Ctrl+C stops all four.
# The app is then at http://localhost:5173 (Vite proxies /api and /admin to Django).
set -euo pipefail
cd "$(dirname "$0")/.."

# Use the Node version in .nvmrc when nvm is installed.
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
if [ -s "$NVM_DIR/nvm.sh" ]; then
  # shellcheck source=/dev/null
  . "$NVM_DIR/nvm.sh"
  nvm use --silent
fi

if [ ! -f .env ]; then
  echo "No .env at the repository root. Copy .env.example to .env and fill it in." >&2
  exit 1
fi

mkdir -p backend/var
HONCHO="$(cd backend && poetry env info --path)/bin/honcho"
# honcho also exports .env to every process. That is harmless: Django reads the
# same values, and Vite exposes only VITE_-prefixed variables to browser code.
exec "$HONCHO" start -f Procfile.dev
