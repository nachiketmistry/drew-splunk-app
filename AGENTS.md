# Agent instructions — drew-splunk-app

How to work in this repository. Cursor also loads `.cursor/rules/`; keep this file in sync when boundaries change.

## What this repo is

Open-source **Splunk app + lab + root tooling** for Drew. The AI agent product (triage, scoring, knowledge graph, Slack, approvals) is **private and must not be added here**.

Customer path:

1. Install `drew_health` → dashboards and `drew_ro` (standalone value).
2. Optionally connect Drew via Splunk MCP Server as `drew_ro` → runs only `drew_hc_*`.

## Layout

| Path | Role |
|---|---|
| `drew_health/` | App package (`default/`, `bin/`, `lookups/`, `metadata/`) |
| `lab/` | Docker Compose lab IaC (outside the app) |
| `mcp/` | MCP guardrail examples |
| `tools/` + `pyproject.toml` | uv-managed packaging, tests, AppInspect, publish |
| `tests/` | Offline unit tests |
| `dist/` | Build output (gitignored) |

Do **not** invent a parallel layout. Do **not** put IaC or release tarballs inside `drew_health/`.

## Hard rules

- No secrets, MCP tokens, or hardcoded Drew API endpoints in the repo.
- **Never ship internal discussions or planning in the product.** Customer-visible strings in `drew_health/` (dashboards, nav, `app.conf`, saved-search descriptions) must not mention slices, WIP, Slack/agent internals, or repo pointers like `macros.conf`. Conf comments may document how to enable a feature; they must not read like a roadmap.
- `drew_hc_*` searches: no `collect`, `outputlookup`, `sendemail`, `savedsearch`, `loadjob`, `delete`; not scheduled by default.
- KPI column order: `metric, value, trend, status, score, max_score, measured_at, object, fixable`.
- `drew_ro` ships in `drew_health/default/authorize.conf` (role with the app).
- `drew_status` lookup: fail-open, disabled by default; do not wire colour into dashboards until proven (keep that constraint in agent/docs, not in UI copy).
- **GitHub `main` is the source of truth.** Never release uncommitted work or a dirty tree. Package/publish only from the tip of `origin/main` (prefer Actions → **Release**). Local `make publish` refuses unless you are on a clean `main` matching `origin/main`.
- Versioned releases → **GitHub Releases** (workflow or guarded `tools.publish`), not a `releases/` tree in git. Notes come from Conventional Commits since the last `v*` tag.

## Commands

Prefer **Make** from the repo root (`make help`):

```sh
make sync hooks    # once per clone
make check         # lint + tests
make package
make publish       # only from clean origin/main tip; prefer Actions → Release
make lab-env       # create lab/.env — set passwords
make lab           # up + drew_ro user + Cursor MCP wiring
make lab-mcp       # re-mint token / refresh .cursor/mcp.json
make lab-logs
make lab-down
```

Lab: MCP `.tgz` in `lab/vendor/` (gitignored; default `splunk-mcp-server_220.tgz`). No Splunkbase credentials in Compose. Keep `SPLUNK_IMAGE` pinned (default `splunk/splunk:10.6.2`). Never use `:latest`.

After `make lab-mcp`, Cursor loads `drew-health-lab` from gitignored `.cursor/mcp.json` → `https://localhost:8089/services/mcp` as `drew_ro`. Do not commit tokens.

## Commits and PRs

Use [Conventional Commits](https://www.conventionalcommits.org/), e.g. `feat(search): …`, `fix(lookup): …`, `ci: …`. Prefer squash merge with a conventional PR title so release notes stay clean.

## Verification honesty

If you cannot run the Splunk lab or hit a live instance, say so. Do not fabricate SPL results, AppInspect, or dashboard screenshots.
