VENV := .venv
# PYTHON := $(VENV)/bin/python
# PIP := $(VENV)/bin/pip

.PHONY: run test

run:
	python3 -m venv $(VENV)
	$(PIP) install -r requirements.txt
	$(VENV)/bin/uvicorn app:app --reload

test:
	python3 -m venv $(VENV)
	$(PIP) install -r requirements.txt
	$(VENV)/bin/pytest -q
