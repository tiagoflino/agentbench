.PHONY: install test build run grade clean

install:
	python3 -m pip install -e ".[dev]"

test:
	python3 -m unittest discover -s tests -v

build:
	agentbench build

run:
	agentbench run --models "$${MODELS:?set MODELS}" --run-id "$${RUN_ID:-run}"

grade:
	agentbench grade "$${RUN_DIR:?set RUN_DIR}"

publish:
	python3 -m build
	twine check dist/*
	twine upload dist/*

clean:
	rm -rf build dist src/*.egg-info
