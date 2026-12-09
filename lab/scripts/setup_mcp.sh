#!/usr/bin/env bash
# Configure Splunk MCP Server for the lab and write a local Cursor MCP client config.
# Secrets stay in gitignored files: lab/.mcp-token and .cursor/mcp.json
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a

HOST="${SPLUNK_MCP_HOST:-https://localhost:8089}"
AUTH="admin:${SPLUNK_PASSWORD}"
TOKEN_NAME="${MCP_TOKEN_NAME:-drew-lab-cursor}"
TOKEN_USER="${MCP_TOKEN_USER:-drew_ro}"
ROOT="$(cd .. && pwd)"
TOKEN_FILE="$(pwd)/.mcp-token"
CURSOR_MCP="${ROOT}/.cursor/mcp.json"
MCP_CONF_SRC="${ROOT}/mcp/mcp.conf.example"

echo "Waiting for Splunk management port..."
until curl -sk -u "$AUTH" "$HOST/services/server/info" >/dev/null; do sleep 5; done

echo "Ensuring token authentication is enabled..."
curl -sk -u "$AUTH" "$HOST/services/admin/token-auth/tokens_auth" \
  -d disabled=false >/dev/null || true

echo "Applying MCP guardrails from mcp/mcp.conf.example into Splunk_MCP_Server/local..."
docker exec -u splunk drew-health-splunk bash -lc '
  mkdir -p /opt/splunk/etc/apps/Splunk_MCP_Server/local
'
docker cp "$MCP_CONF_SRC" drew-health-splunk:/opt/splunk/etc/apps/Splunk_MCP_Server/local/mcp.conf
docker exec -u root drew-health-splunk chown splunk:splunk \
  /opt/splunk/etc/apps/Splunk_MCP_Server/local/mcp.conf
curl -sk -u "$AUTH" -X POST "$HOST/services/apps/local/Splunk_MCP_Server/_reload" >/dev/null || true

echo "Ensuring MCP encryption key exists..."
KP="$(curl -sk -u "$AUTH" "$HOST/services/mcp_token/key-pair")"
if echo "$KP" | grep -q '"current_key":null\|"current_key": null'; then
  curl -sk -u "$AUTH" -X POST "$HOST/services/mcp_token/key-pair" >/dev/null
  echo "Generated MCP encryption key."
else
  echo "MCP encryption key already present."
fi

echo "Creating encrypted MCP token for user '${TOKEN_USER}' (name=${TOKEN_NAME})..."
RESP="$(curl -sk -u "$AUTH" -X POST "$HOST/services/mcp_token/tokens" \
  -H 'Content-Type: application/json' \
  -d "{\"name\":\"${TOKEN_NAME}\",\"username\":\"${TOKEN_USER}\",\"expires_on\":\"+90d\"}")"
TOKEN="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("token",""))' <<<"$RESP")"
if [[ -z "$TOKEN" ]]; then
  echo "Failed to mint MCP token. Response:" >&2
  echo "$RESP" >&2
  exit 1
fi
umask 077
printf '%s\n' "$TOKEN" > "$TOKEN_FILE"
echo "Wrote $TOKEN_FILE"

mkdir -p "$(dirname "$CURSOR_MCP")"
cat > "$CURSOR_MCP" <<EOF
{
  "mcpServers": {
    "drew-health-lab": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "${HOST}/services/mcp",
        "--header",
        "Authorization: Bearer ${TOKEN}"
      ],
      "env": {
        "NODE_TLS_REJECT_UNAUTHORIZED": "0"
      }
    }
  }
}
EOF
chmod 600 "$CURSOR_MCP"
echo "Wrote $CURSOR_MCP (gitignored)."
echo
echo "Reload MCP servers in Cursor (or restart the agent) to pick up drew-health-lab."
echo "Endpoint: ${HOST}/services/mcp  user: ${TOKEN_USER}"
