# Venv and caches live outside ~/Desktop (iCloud sync stalls file I/O there; see P01 ADR-005)
export UV_PROJECT_ENVIRONMENT ?= $(HOME)/.venvs/p02-licence-dashboard
export PYTHONPATH := src
PY := uv run python

.PHONY: setup fetch data dashboard export tableau tmdl measures memo screenshots all serve test lint typecheck clean
setup:
	uv sync
fetch:  ## ABS population + Melbourne footfall (one bulk export, 2 s between requests)
	$(PY) -m licence_dash.fetch
data:   ## dashboard dataset from P01 gold (set P01_GOLD_DIR if gold is elsewhere)
	$(PY) -m licence_dash.build_data
dashboard: data  ## single-file dist/index.html (works offline)
	$(PY) -m licence_dash.build_dashboard
export: ## star-schema Parquet for Power BI
	$(PY) -m licence_dash.export_model
tableau: data  ## flat CSVs for Tableau Public (see docs/TABLEAU_BUILD_SPEC.md)
	$(PY) -m licence_dash.export_tableau
measures:  ## docs/measures.md from the DAX registry
	$(PY) -m licence_dash.measures
tmdl: export measures  ## TMDL semantic model (not validated in Power BI Desktop)
	$(PY) -m licence_dash.tmdl
memo: data  ## docs/INSIGHTS_MEMO.md (+ HTML and PDF via Chrome)
	$(PY) -m licence_dash.memo
	$(PY) -m licence_dash.memo_pdf
	$(PY) -m licence_dash.readme_sync
screenshots: dashboard  ## PNG of every page (needs Google Chrome)
	./scripts/screenshots.sh
all: fetch dashboard tmdl memo screenshots
serve:
	cd dist && python3 -m http.server 8765 --bind 127.0.0.1
lint:
	uv run ruff check src tests && uv run ruff format --check src tests
typecheck:
	uv run mypy src
test:
	uv run pytest -q
