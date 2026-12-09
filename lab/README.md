# Drew Health lab

Local Splunk for developing and testing `drew_health`.

## Requirements

- Docker
- Splunk MCP Server app archive from Splunkbase (app 7931) — copy into `vendor/` (not committed)

## Splunk version

Default image: **`splunk/splunk:9.4.18`** (`SPLUNK_IMAGE` in `.env`).

| Constraint | Detail |
|---|---|
| MCP Server | Compatible with Enterprise **9.3, 9.4, 10.x** ([Splunkbase 7931](https://splunkbase.splunk.com/app/7931)) |
| Lab default | **9.4.18** — current 9.4 patch, in MCP’s support matrix |
| Not allowed | `:latest` (moves without notice) |

Override in `.env` only to another MCP-compatible pin (e.g. `splunk/splunk:9.3.11`). Compose sets `platform: linux/amd64` for Apple Silicon.

## Bring up

```sh
cp /path/to/mcp-server.tgz vendor/splunk-mcp-server.tgz
cp .env.example .env          # set SPLUNK_PASSWORD, DREW_RO_PASSWORD
docker compose up -d
./scripts/bootstrap.sh        # drew_ro user; role ships in the app
```

- Splunk Web: http://localhost:8001  
- Management / MCP: https://localhost:8089  

Confirm version after start: Settings → Server settings → General settings, or `| rest /services/server/info | table version`.
