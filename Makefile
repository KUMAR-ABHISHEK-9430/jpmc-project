PY := uv run python -m retention_lab
N ?=

.PHONY: all data marts eda model experiment uplift causal scorecard report test lint

all: data marts eda model experiment uplift causal scorecard

data:
	$(PY).simulate.run $(if $(N),--n $(N),)

marts:
	$(PY).warehouse
	$(PY).sql_perf

eda:
	$(PY).steps.eda_step

model:
	$(PY).steps.churn_step

experiment:
	$(PY).steps.experiment_step

uplift:
	$(PY).steps.uplift_step

causal:
	$(PY).steps.causal_step

# the only step that reads data/truth
scorecard:
	$(PY).steps.scorecard_step

report:
	for nb in notebooks/0*.py; do uv run marimo export html $$nb -o reports/html/$$(basename $$nb .py).html --force; done

test:
	uv run pytest -q

lint:
	uv run ruff check src tests
	uv run ruff format --check src tests
