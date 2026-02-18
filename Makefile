.PHONY: setup extract load transform test run clean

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

run: extract load transform test
	@echo "Pipeline completed successfully."

clean:
	docker compose down -v
	rm -rf data/raw/
