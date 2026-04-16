 .PHONY: clean clean-test setup venv test

VIRTUALENV := python -m venv
TEST := venv/bin/pytest
PIP := venv/bin/pip

setup: venv

venv:
	$(VIRTUALENV) venv
	$(PIP) install -r requirements.txt

clean: clean-test

clean-test:
	rm -rf .pytest_cache

test: setup 
	$(TEST) -v	
