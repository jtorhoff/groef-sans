#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ -d "venv" ]; then
  source venv/bin/activate
fi

log() { echo -e "\n➡️  $1\n"; }

# --- Build Text ---
log "Building Stack Sans Text..."
gftools builder sources/config-text.yaml

log "✅ All builds complete!"
