.PHONY: install test lint type-check run clean

install:
	pip install -e ".[dev]"

test:
	pytest tests/ --cov=src --cov-report=xml -v

test-fast:
	pytest tests/ -v -x

lint:
	ruff check src tests

lint-fix:
	ruff check src tests --fix

type-check:
	mypy src

run:
	python -m src.main

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .coverage coverage.xml .pytest_cache .mypy_cache .ruff_cache
