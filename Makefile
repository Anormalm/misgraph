PYTHON ?= python3

.PHONY: check
check:
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m misgraph verify
	$(PYTHON) -m experiments.reproduce
	$(PYTHON) studies/renaming/check.py
