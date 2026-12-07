#!/usr/bin/env bash
set -euo pipefail

npx --yes npm-check-updates@latest -u
npm install

UV_PROJECT_ENVIRONMENT=.venv uv sync --upgrade
echo "[Update] Complete. Review git status and diffs before committing."
