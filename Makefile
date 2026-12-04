SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

VENV := venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
PYUIC := $(VENV)/bin/pyuic6
TEST_OUT := 2>&1 | tee test.out
# A widget tesztek kijelző nélkül is fussanak
PYTEST := QT_QPA_PLATFORM=offscreen $(PYTHON) -m pytest

UI_SOURCES := $(wildcard src/views/*/*.ui)
UI_MODULES := $(UI_SOURCES:.ui=.py)

.PHONY: venv install install-dev run test coverage ui translate-update translate-lrelease build

# A venv a rendszer Python verziójához kötött: Python-frissítés után újra kell építeni
venv:
	rm -rf $(VENV)
	python3 -m venv $(VENV)
	$(PIP) install -r requirements-dev.txt
install:
	$(PIP) install -r requirements.txt
install-dev:
	$(PIP) install -r requirements-dev.txt

run:
	$(PYTHON) main.py

# TESTS=tests/test_X.py vagy tests/test_X.py::test_nev csak a megadott teszteket futtatja
TESTS ?=
test:
	$(PYTEST) $(TESTS) $(TEST_OUT)
# Sorlefedettség: összesítő a test.out-ba, HTML a htmlcov/-ba (pytest.ini)
coverage:
	$(PYTEST) --cov-report=term $(TESTS) $(TEST_OUT)

# Csak a módosult .ui fájlokból generálja újra a Python modult
ui: $(UI_MODULES)
src/views/%.py: src/views/%.ui
	$(PYUIC) $< -o $@

translate-update:
	PATH=$(CURDIR)/$(VENV)/bin:$$PATH $(MAKE) -C src translate-update
translate-lrelease:
	$(MAKE) -C src translate-lrelease

# Windows futtatható / MSI (cx_Freeze)
build:
	$(PYTHON) setup.py build
