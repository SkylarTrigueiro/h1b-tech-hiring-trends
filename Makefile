.PHONY: requirements data figures test lint format

## Install dependencies
requirements:
	uv sync

## Rebuild the dataset from the official files (downloads 3.5 GB the first time)
data:
	uv run python -m hiring_patterns.download
	uv run python -m hiring_patterns.extract
	uv run python -m hiring_patterns.filings

## Redraw every chart
figures:
	uv run python -m hiring_patterns.plots

test:
	uv run pytest

lint:
	uv run ruff format --check
	uv run ruff check

format:
	uv run ruff check --fix
	uv run ruff format
