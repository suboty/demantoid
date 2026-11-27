PYTHON ?= python3
POETRY ?= poetry --directory ..

install-dependencies:
	$(POETRY) lock
	$(POETRY) install --extras research

run-generating-assets: install-dependencies
	@$(POETRY) run $(PYTHON) assets/generate_plot_for_presentation.py
	@$(POETRY) run $(PYTHON) assets/generate_logo.py
