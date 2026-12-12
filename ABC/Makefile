.PHONY: verify test reproduce compare
PYTHON ?= python
verify:
	$(PYTHON) scripts/workflow.py verify
test:
	$(PYTHON) -m unittest discover -s tests -v
reproduce:
	$(PYTHON) scripts/workflow.py run --workspace work/reproduce --use-frozen-alignments
compare:
	$(PYTHON) scripts/workflow.py compare --workspace work/reproduce
