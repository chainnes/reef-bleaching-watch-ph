.PHONY: install sample pipeline test serve

install:
	python3 -m pip install -r requirements.txt

sample:
	python3 scripts/generate_sample_data.py

pipeline:
	python3 scripts/run_pipeline.py

test:
	python3 -m pytest

serve:
	python3 -m uvicorn rbw.api:app --host 0.0.0.0 --port 8000 --reload
