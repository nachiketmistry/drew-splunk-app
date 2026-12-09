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
make help          # all targets
make sync hooks    # once per clone
make check         # lint + tests
make package       # → dist/drew_health-<version>.tgz
make appinspect    # optional Splunk AppInspect
make publish       # only from clean origin/main; prefer Actions → Release
```

CI on every PR/`main` push runs lint, tests, and package. Releases are a separate Action.

### Conventional Commits

Commit messages and PR titles must follow [Conventional Commits](https://www.conventionalcommits.org/) so release notes can be generated automatically:

```text
feat(search): add drew_hc_search_kpis saved search
fix(lookup): fail open when Drew status API times out
ci: enforce conventional commits in CI
```

- Local: `.githooks/commit-msg` (enable with `make hooks`)
- CI: PR titles are validated; pushes to `main` validate each commit subject
- Prefer **squash merge** with a conventional PR title so `main` stays a clean changelog
- **GitHub `main` is the source of truth** — never release uncommitted work
- Ship via **Actions → Release** (checks out `main`, packages, creates a GitHub Release; notes from Conventional Commits since the last `v*` tag). Draft first is the default.

Versioned installs for reference live on **[GitHub Releases](https://github.com/nachiketmistry/drew-splunk-app/releases)** (`vX.Y.Z` + `.tgz`), not in the tree.

## Run the lab

You need Docker. The Splunk MCP Server app is **not** bundled — copy your Splunkbase download into `lab/vendor/` once (default `splunk-mcp-server_220.tgz`). Lab pins **Splunk 10.6.2** (`SPLUNK_IMAGE` in `.env`; see `lab/README.md`).

```sh
make lab-env          # creates lab/.env — set SPLUNK_PASSWORD and DREW_RO_PASSWORD
make lab              # compose up + drew_ro user + Cursor MCP wiring
make lab-mcp          # re-mint token / refresh .cursor/mcp.json only
make lab-logs         # follow startup
make lab-down         # stop
```

Splunk Web: http://localhost:8001, management port: https://localhost:8089 (both bound to localhost only).

`make lab-mcp` mints a `drew_ro` MCP token and writes gitignored `.cursor/mcp.json` for `https://localhost:8089/services/mcp`. Reload MCP servers in Cursor afterward.

## Status

Slice 1 of search reliability is in progress: on-demand `drew_hc_search_kpis`, a standalone Search Reliability dashboard, and a disabled fail-open `drew_status` lookup for future colour.

## License

[AGPL-3.0](LICENSE) (GNU Affero General Public License v3.0).
