PYTHON ?= python3
.PHONY: all run test web verify
all: run web test verify
run:
	$(PYTHON) -B -m src.run
	$(PYTHON) -B -m src.v2
web:
	$(PYTHON) -B web/build.py
test:
	$(PYTHON) -B -m unittest discover -s tests -v
verify:
	$(PYTHON) -B qa/verify_release.py
	$(PYTHON) -B qa/verify_v2.py
