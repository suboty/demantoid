PYTHON ?= python3
POETRY ?= poetry --directory ..

install-dependencies:
	$(POETRY) lock
	$(POETRY) install --extras research

run-research: install-dependencies
	$(POETRY) run $(PYTHON) research/research.py
