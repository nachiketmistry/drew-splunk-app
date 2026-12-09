# Vendored Splunk packages (local lab only)

Put the **Splunk MCP Server** app archive here before `docker compose up`.
It is installed from disk via `SPLUNK_APPS_URL` — no Splunkbase login in Compose.

```sh
# from repo root — filename must match MCP_SERVER_PACKAGE in lab/.env
cp /path/to/splunk-mcp-server_220.tgz lab/vendor/splunk-mcp-server_220.tgz
```

Current lab default: `splunk-mcp-server_220.tgz` (MCP Server **2.2.0**, app id `Splunk_MCP_Server`).

- Allowed names: `*.tgz`, `*.tar.gz`, `*.spl`
- **Do not commit** the package (proprietary Splunkbase app). See `.gitignore`.
