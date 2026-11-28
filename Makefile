.PHONY: test run docs clean

test:
	python run_tests.py

run:
	python -m strata_agent.cli --task "Demo task" --workspace .

docs:
	python -c "from strata_agent.doc_generator import generate_docs_for_package; from pathlib import Path; generate_docs_for_package(Path('strata_agent'), Path('docs'))"

clean:
	rm -rf docs __pycache__ strata_agent/__pycache__
