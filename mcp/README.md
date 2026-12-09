# Splunk MCP Server config

Drew (and this lab’s Cursor agent) reach Splunk through the official **Splunk MCP Server** app, authenticated with an encrypted MCP token for `drew_ro`.

| File | Purpose |
|---|---|
| `mcp.conf.example` | Row/timeout guardrails applied to `Splunk_MCP_Server/local/` by `make lab-mcp` |
| `cursor.mcp.json.example` | Shape of the Cursor MCP client entry (no secrets) |

## Lab wiring

```sh
make lab          # Splunk up + drew_ro user
make lab-mcp      # guardrails + encryption key + token + .cursor/mcp.json
```

Then reload MCP in Cursor. Secrets are written only to gitignored paths:

- `lab/.mcp-token`
- `.cursor/mcp.json`

Endpoint: `https://localhost:8089/services/mcp` (self-signed; lab client sets `NODE_TLS_REJECT_UNAUTHORIZED=0`).
