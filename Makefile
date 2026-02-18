.PHONY: setup extract load transform test visualize run clean

setup:
	docker compose up -d
	pip install -r requirements.txt

extract:
	python -m src.extract

load:
	python -m src.load

transform:
	cd dbt_ev && dbt run

test:
	cd dbt_ev && dbt test

visualize:
	python visualizations/generate_charts.py

run: extract load transform test visualize
	@echo "Pipeline completed successfully."

clean:
	docker compose down -v
	rm -rf data/raw/
