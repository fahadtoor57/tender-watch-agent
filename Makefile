.PHONY: setup run test lint format

setup:
	python -m pip install -e ".[dev]"
	pre-commit install

run:
	tender-watch check

test:
	pytest

lint:
	ruff check .
	ruff format --check .
	mypy

format:
	ruff check --fix .
	ruff format .