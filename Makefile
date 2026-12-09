# Drew Health — developer shortcuts (repo root).
# Run `make` or `make help` for targets.

.DEFAULT_GOAL := help
.PHONY: help sync hooks test lint check package appinspect publish \
	lab-env lab-up lab-down lab-logs lab-bootstrap lab-mcp lab-ps lab-shell lab \
	clean

UV ?= uv
COMPOSE := docker compose -f lab/docker-compose.yml --env-file lab/.env

# Prefer MCP_SERVER_PACKAGE from lab/.env, else .env.example, else default.
MCP_PACKAGE := $(shell \
	(test -f lab/.env && sed -n 's/^MCP_SERVER_PACKAGE=//p' lab/.env; \
	 sed -n 's/^MCP_SERVER_PACKAGE=//p' lab/.env.example) 2>/dev/null \
	| awk 'NF{print; exit}')
MCP_PACKAGE := $(if $(MCP_PACKAGE),$(MCP_PACKAGE),splunk-mcp-server_220.tgz)

help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage: make <target>\n\n"} /^[a-zA-Z0-9_-]+:.*?##/ { printf "  %-16s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@printf "\nLab: put MCP .tgz at lab/vendor/%s, then: make lab\n\n" "$(MCP_PACKAGE)"

sync: ## Install uv dev deps (pytest, ruff)
	$(UV) sync

hooks: ## Enable Conventional Commits git hooks for this clone
	$(UV) run python -m tools.install_git_hooks

test: ## Run offline unit tests
	$(UV) run pytest

lint: ## Ruff check on bin/tests/tools
	$(UV) run ruff check drew_health/bin tests tools

check: sync lint test ## sync + lint + test

package: ## Build dist/<app>-<version>.tgz
	$(UV) run python -m tools.package

appinspect: ## Run Splunk AppInspect (uv cert group)
	$(UV) sync --group cert
	$(UV) run --group cert python -m tools.appinspect

publish: package ## Draft GitHub Release from clean origin/main (prefer Actions → Release)
	$(UV) run python -m tools.publish --draft

lab-env: ## Create lab/.env from example if missing
	@test -f lab/.env || (cp lab/.env.example lab/.env && echo "Created lab/.env — set SPLUNK_PASSWORD and DREW_RO_PASSWORD")
	@echo "lab/.env OK"

lab-up: lab-env ## Start Splunk lab (docker compose)
	@test -f "lab/vendor/$(MCP_PACKAGE)" \
		|| (echo "Missing lab/vendor/$(MCP_PACKAGE)" >&2; \
		    echo "Copy your MCP Server archive there (or set MCP_SERVER_PACKAGE in lab/.env)." >&2; \
		    exit 1)
	$(COMPOSE) up -d
	@echo "Splunk Web: http://localhost:8001  mgmt: https://localhost:8089"

lab-down: ## Stop Splunk lab
	$(COMPOSE) down

lab-logs: ## Tail Splunk container logs
	$(COMPOSE) logs -f splunk

lab-ps: ## Show lab container status
	$(COMPOSE) ps

lab-bootstrap: ## Create drew_ro user once Splunk is up
	@test -f lab/.env || (echo "Run make lab-env first" >&2; exit 1)
	./lab/scripts/bootstrap.sh

lab-mcp: ## Configure MCP guardrails, mint drew_ro token, write .cursor/mcp.json
	@test -f lab/.env || (echo "Run make lab-env first" >&2; exit 1)
	chmod +x lab/scripts/setup_mcp.sh
	./lab/scripts/setup_mcp.sh

lab-shell: ## Shell into the Splunk container
	$(COMPOSE) exec splunk bash

lab: lab-up lab-bootstrap lab-mcp ## Bring up lab, drew_ro user, and Cursor MCP wiring

clean: ## Remove local build artifacts
	rm -rf dist .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -not -path './.venv/*' -exec rm -rf {} + 2>/dev/null || true
