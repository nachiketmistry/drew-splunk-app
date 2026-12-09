# Drew Health lab

Local Splunk for developing and testing `drew_health`.

## Requirements

- Docker
- Splunk MCP Server app archive from Splunkbase (app 7931) — copy into `vendor/` (not committed)

## Splunk version

Default image: **`splunk/splunk:10.6.2`** (`SPLUNK_IMAGE` in `.env`).

| Constraint | Detail |
|---|---|
| Why 10.6 | MCP-forward line; Splunk Cloud **10.6+** ships MCP Server by default |
| Enterprise lab | Still installs MCP from `vendor/*.tgz` (not preinstalled like Cloud) |
| MCP package | Supports Enterprise **9.3+ / 9.4 / 10.x** — 10.6.2 is in range |
| Not allowed | `:latest` (moves without notice) |

Override in `.env` only to another pinned tag if you must. Compose sets `platform: linux/amd64` for Apple Silicon.

## MCP package

Expected default filename: `vendor/splunk-mcp-server_220.tgz` (MCP Server **2.2.0**).  
If your download uses another name, set `MCP_SERVER_PACKAGE` in `.env` to match.

## Bring up

From the **repo root**:

```sh
make lab-env          # creates lab/.env — set SPLUNK_PASSWORD, DREW_RO_PASSWORD
make lab              # compose up + bootstrap drew_ro
make lab-logs         # optional: watch startup
```

- Splunk Web: http://localhost:8001  
- Management / MCP: https://localhost:8089  

Confirm version after start: `| rest /services/server/info | table version`.
