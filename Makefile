PYTHON ?= python3.11
VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: install migrate seed run test eval stub lint

install:
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --upgrade pip
	$(PIP) install -e '.[dev]'

migrate:
	$(PY) -m app.migrate

seed:
	$(PY) -m app.migrate --seed

run:
	$(VENV)/bin/uvicorn app.main:app --host 0.0.0.0 --port 8080

test:
	$(VENV)/bin/pytest

eval:
	$(PY) eval/run_eval.py

stub:
	$(VENV)/bin/uvicorn stub.app:app --host 0.0.0.0 --port 8080

lint:
	$(VENV)/bin/ruff check app tests scripts eval
