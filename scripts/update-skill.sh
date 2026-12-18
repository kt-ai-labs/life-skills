#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

npx skills add 'https://github.com/kt-ai-labs/life-skills.git#feat/agentic-execution-0.5' \
    --skill agentic-execution \
    --agent codex claude-code \
    --copy \
    --yes
