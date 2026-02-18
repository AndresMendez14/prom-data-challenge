# Promtior Data Challenge — EV Population Pipeline

ETL pipeline that ingests Washington State Electric Vehicle Population Data (~271K rows), transforms it using DBT with the Medallion Architecture (Bronze/Silver/Gold), stores it in PostgreSQL, and visualizes results through Metabase.

## Prerequisites

- Docker Desktop
- Python 3.9+

## Quick Start

```bash
# 1. Clone and enter the project
cd prom-data-challenge

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Create environment file
cp .env.example .env

# 4. Start infrastructure and install dependencies
make setup

# 5. Run the full pipeline
make run
```

This will:
1. Download the CSV from data.wa.gov (~80 MB)
2. Load it into PostgreSQL bronze schema (all TEXT columns)
3. Run DBT to transform bronze → silver → gold
4. Run DBT tests to validate data quality

## Project Structure

```
prom-data-challenge/
├── docker-compose.yml          # PostgreSQL + Metabase
├── docker/
│   └── init.sql                # Creates bronze, silver, gold schemas
├── Makefile                    # make setup / run / test / clean
├── .env.example                # DB credentials template
├── requirements.txt
│
├── src/                        # Python ETL code
│   ├── config.py               # DB connection settings from env vars
│   ├── extract.py              # Streaming CSV download from data.wa.gov
│   ├── load.py                 # COPY CSV into PostgreSQL bronze schema
│   └── run_pipeline.py         # Main entry point: extract → load → dbt
│
├── dbt_ev/                     # DBT project
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── macros/
│   │   └── generate_schema_name.sql
│   └── models/
│       ├── sources.yml
│       ├── silver/
│       │   ├── stg_ev_registrations.sql
│       │   └── _silver.yml
│       └── gold/
│           ├── ev_registrations_per_year.sql
│           ├── top_10_models.sql
│           ├── cafv_geographic_concentration.sql
│           ├── yoy_change_by_county.sql
│           └── _gold.yml
│
├── airflow/                    # Airflow orchestration
│   ├── docker-compose.airflow.yml
│   └── dags/
│       └── ev_pipeline_dag.py
│
└── doc/
    └── project_overview.md
```

## Medallion Architecture

| Layer | Schema | Purpose |
|-------|--------|---------|
| Bronze | `bronze.ev_registrations` | Raw data as-is, all TEXT columns |
| Silver | `silver.stg_ev_registrations` | Cleaned, typed, normalized |
| Gold | `gold.*` | Analytical aggregations (4 models) |

## Analytical Questions (Gold Layer)

| Model | Question |
|-------|----------|
| `ev_registrations_per_year` | How many EVs are registered each model year? |
| `top_10_models` | What are the top 10 most popular EV models? |
| `cafv_geographic_concentration` | Where are CAFV-eligible vehicles concentrated? |
| `yoy_change_by_county` | What is the year-over-year change by county? |

## Makefile Targets

| Target | Description |
|--------|-------------|
| `make setup` | Start Docker services and install Python dependencies |
| `make extract` | Download CSV from data.wa.gov |
| `make load` | Load CSV into bronze schema |
| `make transform` | Run DBT models (bronze → silver → gold) |
| `make test` | Run DBT data quality tests |
| `make run` | Run full pipeline (extract → load → transform → test) |
| `make clean` | Stop Docker and remove downloaded data |

## Visualization — Metabase

Metabase runs at **http://localhost:3000** and connects directly to PostgreSQL.

### Setup

1. Open http://localhost:3000
2. Create an account (first time only)
3. Add PostgreSQL database:
   - **Host**: `postgres`
   - **Port**: `5432`
   - **Database**: `ev_database`
   - **User**: `ev_user`
   - **Password**: `ev_password`
4. Use **+ New → Question → Native query** to run SQL against the gold tables

See [doc/project_overview.md](doc/project_overview.md) for the dashboard SQL queries and detailed design decisions.

## Airflow

To run the pipeline with Airflow orchestration:

```bash
# Start Airflow (requires the main docker-compose to be running)
cd airflow
docker compose -f docker-compose.airflow.yml up -d
```

Access the Airflow UI at **http://localhost:8080** (user: `admin`, password: `admin`).
The DAG `ev_population_pipeline` chains: extract → load → dbt run → dbt test.

## DBT Tests

| Test | Column | Severity |
|------|--------|----------|
| not_null | vin | error |
| not_null | model_year | error |
| not_null | county | warn (15 rows with null county in source) |
| unique | dol_vehicle_id | error |
| accepted_values | cafv_eligibility | error |
