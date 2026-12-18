#!/usr/bin/env bash
set -euo pipefail

cd "$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"

npx --yes npm-check-updates@latest -u
npm install
npx playwright-cli install --skills=agents
npx playwright-cli install --skills=claude

UV_PROJECT_ENVIRONMENT=.venv uv sync --upgrade
echo "[Update] Complete. Review git status and diffs before committing."
