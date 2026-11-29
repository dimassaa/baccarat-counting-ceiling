PY = .venv/bin/python
PYTEST = $(PY) -m pytest

.PHONY: setup test smoke full verify report bench explorer

setup:
	uv venv --python 3.12 --allow-existing
	uv pip install -e ".[dev]"

test:
	$(PYTEST)

smoke:
	$(PY) -m baccarat_ceiling.cli --smoke

full:
	$(PY) -m baccarat_ceiling.cli --full

verify:
	$(PY) scripts/verify_headline.py

report:
	$(PY) -m baccarat_ceiling.cli --report

bench:
	$(PY) scripts/bench_ev.py

explorer:
	$(PY) -m baccarat_ceiling.cli --explorer
