.PHONY: install install-dev test lint format sample scan convert demo clean

install:
	pip install -e .

install-dev:
	pip install -e .[dev]

test:
	pytest

lint:
	ruff check src tests

format:
	ruff format src tests

sample:
	python scripts/generate_sample_workbook.py

scan:
	excel-html scan samples/input/sample_exam_workbook.xlsx --out output/scan/

convert:
	excel-html convert samples/input/sample_exam_workbook.xlsx --config configs/templates/exam-template-v1.yaml --out output/convert/

demo:
	python scripts/run_demo.py

clean:
	rm -rf output .pytest_cache
