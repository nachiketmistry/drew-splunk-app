# drew-splunk-app

The open-source half of **Drew**, an AI Splunk admin teammate that works alongside Splunk admins 24/7.

This repo holds everything that lives *inside* Splunk, plus a local lab to build and test it. Drew's agent (triage, scoring, knowledge graph, Slack messaging and approvals) is a separate, closed product and is **not** in this repo.

Agents: see [AGENTS.md](AGENTS.md) and `.cursor/rules/` for how to work in this repo.

| Part | Where | What it is |
|---|---|---|
| Splunk app | `drew_health/` | Health dashboards, `drew_hc_*` searches, and the `drew_ro` role (`default/authorize.conf`). Standalone value on install; connect Drew for more. The optional `drew_status` lookup can call Drew for live thresholds but ships **disabled** and fails open. |
| MCP Server config | `mcp/` | Settings for the Splunk MCP Server app so Drew can run named searches with bounded rows and timeouts. |
| Lab | `lab/` | Docker Compose for a local Splunk with the MCP Server app and a bootstrapped `drew_ro` user. |
| Tooling | `pyproject.toml`, `tools/` | uv-managed root tooling: tests, lint, package, AppInspect, GitHub Release publish. Not shipped inside the app. |

```
drew_health/          Splunk app package (id: drew_health)
  default/            app.conf, authorize.conf (drew_ro), savedsearches, macros, views
  lookups/            lookup CSVs shipped with the app
  bin/                lookup command scripts
  metadata/           default.meta (permissions)
mcp/                  MCP Server configuration
lab/                  docker-compose.yml, .env.example, bootstrap scripts
tools/                package / appinspect / publish helpers
tests/                offline unit tests
dist/                 local build output (gitignored)
```

## How Drew uses this app

Install `drew_health` and you get dashboards plus the `drew_ro` role. Connect Drew (optional) through the official Splunk MCP Server, signed in as a user with `drew_ro`. Drew runs only saved searches named `drew_hc_*` and reads the compact result tables they return — the same numbers the admin sees in Splunk Web. Drew never writes to Splunk. Any change it proposes needs the admin's approval.

## Dev tooling

```sh
uv sync
uv run python -m tools.install_git_hooks   # once per clone — Conventional Commits
uv run pytest
uv run ruff check drew_health/bin tests tools
uv run python -m tools.package             # → dist/drew_health-<version>.tgz
uv sync --group cert                       # optional AppInspect
uv run --group cert python -m tools.appinspect
uv run python -m tools.publish --draft     # GitHub Release + notes from commits
```

### Conventional Commits

Commit messages and PR titles must follow [Conventional Commits](https://www.conventionalcommits.org/) so release notes can be generated automatically:

```text
feat(search): add drew_hc_search_kpis saved search
fix(lookup): fail open when Drew status API times out
ci: enforce conventional commits in CI
```

- Local: `.githooks/commit-msg` (enable with `uv run python -m tools.install_git_hooks`)
- CI: PR titles are validated; pushes to `main` validate each commit subject
- Prefer **squash merge** with a conventional PR title so `main` stays a clean changelog
- `tools.publish` builds GitHub Release notes from `feat` / `fix` / … since the last `v*` tag

Versioned installs for reference live on **[GitHub Releases](https://github.com/nachiketmistry/drew-splunk-app/releases)** (`vX.Y.Z` + `.tgz`), not in the tree.

## Run the lab

You need Docker. The Splunk MCP Server app is **not** bundled and is **not** downloaded by Compose — copy your Splunkbase download into `lab/vendor/` once. The lab pins **Splunk 10.6.2** by default (`SPLUNK_IMAGE` in `.env`; MCP-forward line — see `lab/README.md`).

```sh
# e.g. lab/vendor/splunk-mcp-server_220.tgz  (MCP Server 2.2.0)
cd lab
cp .env.example .env      # set SPLUNK_PASSWORD and DREW_RO_PASSWORD; keep SPLUNK_IMAGE=10.6.2
docker compose up -d
./scripts/bootstrap.sh    # creates the drew_ro *user* (role ships in the app), then prints MCP token next steps
```

Splunk Web: http://localhost:8001, management port: https://localhost:8089 (both bound to localhost only).

## Status

Slice 1 of search reliability is in progress: on-demand `drew_hc_search_kpis`, a standalone Search Reliability dashboard, and a disabled fail-open `drew_status` lookup for future colour.

## License

[AGPL-3.0](LICENSE) (GNU Affero General Public License v3.0).
