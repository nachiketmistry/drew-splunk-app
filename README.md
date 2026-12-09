# drew-splunk-app

The open-source half of **Drew**, an AI Splunk admin teammate that works alongside Splunk admins 24/7.

This repo holds everything that lives *inside* Splunk, plus a local lab to build and test it. Drew's agent (triage, scoring, knowledge graph, Slack messaging and approvals) is a separate, closed product and is **not** in this repo.

| Part | Where | What it is |
|---|---|---|
| Splunk app | `drew_health/` | Health dashboards and the saved searches behind them (`drew_hc_*`). No modular inputs. The optional `drew_status` lookup can call Drew for live thresholds but ships **disabled** and fails open. |
| Read-only role | `roles/` | The `drew_ro` role Drew uses. Read-only by design: no write, no `collect`, no `outputlookup`. |
| MCP Server config | `mcp/` | Settings for the Splunk MCP Server app so Drew can run named searches with bounded rows and timeouts. |
| Lab | `lab/` | Docker Compose for a local Splunk with the MCP Server app and a bootstrapped `drew_ro` user. |

```
drew_health/          Splunk app package (id: drew_health)
  default/            app.conf, savedsearches.conf, macros.conf, views
  lookups/            lookup CSVs shipped with the app
  bin/                lookup command scripts
  metadata/           default.meta (permissions)
roles/                drew_ro role definition (authorize.conf)
mcp/                  MCP Server configuration
lab/                  docker-compose.yml, .env.example, bootstrap scripts
```

## How Drew uses this app

Drew connects to Splunk through the official Splunk MCP Server, signed in as `drew_ro`. It runs only saved searches named `drew_hc_*` in the `drew_health` app and reads the compact result tables they return. The same searches power the dashboards in Splunk Web, so the admin sees the same numbers Drew talks about. Drew never writes to Splunk. Any change it proposes needs the admin's approval.

## Run the lab

You need Docker and a free [Splunkbase](https://splunkbase.splunk.com) account. The Splunk MCP Server app is downloaded from Splunkbase at setup time with your credentials; it is not bundled here.

```sh
cd lab
cp .env.example .env      # fill in SPLUNK_PASSWORD, SPLUNKBASE_USERNAME, SPLUNKBASE_PASSWORD, DREW_RO_PASSWORD
docker compose up -d
./scripts/bootstrap.sh    # creates the drew_ro role and user, then prints next steps for an MCP token
```

Splunk Web: http://localhost:8001, management port: https://localhost:8089 (both bound to localhost only).

## Status

Slice 1 of search reliability is in progress: on-demand `drew_hc_search_kpis`, a standalone Search Reliability dashboard, and a disabled fail-open `drew_status` lookup for future colour.

## License

[AGPL-3.0](LICENSE) (GNU Affero General Public License v3.0).
