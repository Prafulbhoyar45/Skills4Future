# ─────────────────────────────────────────────────────────────
# Makefile — developer command surface (SIDA §15 developer experience).
# Cross-platform intent; on Windows use Git Bash or `make` via choco/scoop, or the
# equivalent PowerShell scripts under scripts/. One-command setup: `make setup`.
# ─────────────────────────────────────────────────────────────
.DEFAULT_GOAL := help
SHELL := bash

VENV := .venv
ifeq ($(OS),Windows_NT)
  PY := $(VENV)/Scripts/python.exe
  PIP := $(VENV)/Scripts/pip.exe
else
  PY := $(VENV)/bin/python
  PIP := $(VENV)/bin/pip
endif

.PHONY: help setup server-setup client-setup hooks dev dev-down check fix \
        server-check client-check test clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

setup: server-setup client-setup hooks ## One-command setup (server + client + hooks)
	@echo "✔ Setup complete. Run 'make dev' to start datastores, 'make check' to verify."

server-setup: ## Create venv and install server[dev]
	python -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e "server/.[dev]"

client-setup: ## Install client dependencies (deterministic)
	cd client && npm ci

hooks: ## Install pre-commit + commit-msg hooks
	$(PY) -m pre_commit install
	$(PY) -m pre_commit install --hook-type commit-msg

dev: ## Start local datastores (Postgres/pgvector + Redis)
	docker compose up -d db cache

dev-down: ## Stop local datastores
	docker compose down

check: server-check client-check ## Run ALL quality gates (lint, format, type, test)

server-check: ## Server: ruff + mypy + pytest
	cd server && $(CURDIR)/$(PY) -m ruff check . && \
	  $(CURDIR)/$(PY) -m ruff format --check . && \
	  $(CURDIR)/$(PY) -m mypy app && \
	  $(CURDIR)/$(PY) -m pytest

client-check: ## Client: lint + format + typecheck + test
	cd client && npm run check

fix: ## Auto-fix formatting/lint where possible
	cd server && $(CURDIR)/$(PY) -m ruff check --fix . && $(CURDIR)/$(PY) -m ruff format .
	cd client && npm run lint:fix && npm run format

test: ## Run unit tests only
	cd server && $(CURDIR)/$(PY) -m pytest
	cd client && npm test

clean: ## Remove caches and build artifacts
	rm -rf $(VENV) server/.ruff_cache server/.mypy_cache server/.pytest_cache \
	  client/node_modules client/.next
