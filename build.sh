#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ -d "venv" ]; then
  source venv/bin/activate
fi

log() { echo -e "\n➡️  $1\n"; }

# --- Build ---
log "Building Groef Sans..."
gftools builder sources/config.yaml
python sources/trim_instances.py

log "✅ Build complete!"
