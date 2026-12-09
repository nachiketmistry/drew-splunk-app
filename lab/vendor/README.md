# Vendored Splunk packages (local lab only)

Put the **Splunk MCP Server** app archive here before `docker compose up`.
It is installed from disk via `SPLUNK_APPS_URL` — no Splunkbase login in Compose.

```sh
# from repo root (name must match MCP_SERVER_PACKAGE in lab/.env)
cp /path/to/your-mcp-server-download.tgz lab/vendor/splunk-mcp-server.tgz
```

- Allowed names: `*.tgz`, `*.tar.gz`, `*.spl`
- **Do not commit** the package (proprietary Splunkbase app). See `.gitignore`.
