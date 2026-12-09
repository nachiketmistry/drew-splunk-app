#!/usr/bin/env bash
# Creates the drew_ro *user* in the lab Splunk (role comes from drew_health/default/authorize.conf).
# Reads passwords from lab/.env.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
HOST=https://localhost:8089
echo "Waiting for Splunk..."
until curl -sk -u "admin:${SPLUNK_PASSWORD}" "$HOST/services/server/info" >/dev/null; do sleep 5; done
curl -sk -u "admin:${SPLUNK_PASSWORD}" "$HOST/services/authentication/users" \
  -d name=drew_ro -d password="${DREW_RO_PASSWORD}" -d roles=drew_ro >/dev/null && echo "drew_ro user created (or already exists)."
echo "Next: in Splunk Web (http://localhost:8001), create an MCP token for drew_ro in the MCP Server app, and keep it out of this repo."
