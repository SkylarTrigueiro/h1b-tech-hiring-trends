.PHONY: requirements data test lint format

## Install dependencies
requirements:
	uv sync

## Rebuild data/processed from data/raw
data:
	uv run python -m hiring_patterns.dataset

test:
	uv run pytest

lint:
	uv run ruff format --check
	uv run ruff check

format:
	uv run ruff check --fix
	uv run ruff format
