.PHONY: install lint test demo fema tsa budget all clean

install:
	pip install -e ".[dev]"

lint:
	ruff check src tests
	ruff format --check src tests

test:
	pytest

# Runs every pipeline end to end on built-in synthetic samples (no network needed)
demo:
	hma demo

fema:
	hma fema

tsa:
	hma tsa

budget:
	hma budget

all: fema tsa budget

clean:
	rm -rf data .pytest_cache .ruff_cache
