# Promtior Data Challenge — EV Population Pipeline

ETL pipeline that ingests Washington State Electric Vehicle Population Data (~271K rows), transforms it using DBT with the Medallion Architecture (Bronze/Silver/Gold), stores it in PostgreSQL, and visualizes results through Metabase.

## Prerequisites

- Docker Desktop
- Python 3.9+

## Quick Start (without Airflow)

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

You can also run each step individually:

```bash
make extract      # Download CSV only
make load         # Load into bronze only
make transform    # Run DBT models only
make test         # Run DBT tests only
```

### Verify results

```bash
# Check row count in bronze
docker exec ev_postgres psql -U ev_user -d ev_database -c "SELECT COUNT(*) FROM bronze.ev_registrations;"

# Check gold tables
docker exec ev_postgres psql -U ev_user -d ev_database -c "SELECT * FROM gold.top_10_models;"
docker exec ev_postgres psql -U ev_user -d ev_database -c "SELECT * FROM gold.ev_registrations_per_year ORDER BY model_year;"
```

## Running with Airflow

Airflow provides orchestration, dependency tracking, retries, and logging for the same pipeline.

```bash
# 1. Make sure the main services are running
docker compose ps

# 2. Start Airflow (from the airflow/ directory)
cd airflow
docker compose -f docker-compose.airflow.yml up -d

# 3. Wait ~1-2 minutes for initialization (check progress with)
docker logs -f ev_airflow

# 4. Open the Airflow UI
# http://localhost:8080  (user: admin, password: admin)

# 5. Click on "ev_population_pipeline" DAG
# Click the play button (top right) → "Trigger DAG"
# Watch the 4 tasks turn green: extract_csv → load_bronze → dbt_run → dbt_test

# 6. Stop Airflow when done
docker compose -f docker-compose.airflow.yml down
```

The DAG chains 4 tasks in sequence:
- **extract_csv**: Downloads the CSV from data.wa.gov
- **load_bronze**: Bulk-loads CSV into bronze schema
- **dbt_run**: Transforms bronze → silver → gold
- **dbt_test**: Validates data quality

The results are the same as running without Airflow — data lands in PostgreSQL, viewable through Metabase or direct SQL queries.

## Project Structure

```
prom-data-challenge/
├── docker-compose.yml          # PostgreSQL + Metabase
├── docker/
│   └── init.sql                # Creates bronze, silver, gold schemas + airflow_metadata DB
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

## Visualization — Metabase

Metabase runs at **http://localhost:3000** and connects directly to PostgreSQL.

### Initial Setup

1. Open http://localhost:3000
2. Create an account (first time only)
3. Add PostgreSQL database:
   - **Host**: `postgres`
   - **Port**: `5432`
   - **Database**: `ev_database`
   - **User**: `ev_user`
   - **Password**: `ev_password`

### Creating the Dashboard

1. Click **+ New** → **Dashboard** → select **"Our analytics"** collection → name it **"EV Population Dashboard"**
2. For each chart, click **+** inside the dashboard → **New SQL query** → paste the query → pick the visualization type

**Q1 — EV Registrations per Model Year** (Bar chart, X: model_year, Y: total_registrations):
```sql
SELECT * FROM gold.ev_registrations_per_year ORDER BY model_year
```

**Q2 — Top 10 EV Models** (Bar chart, X: vehicle, Y: registration_count):
```sql
SELECT make || ' ' || model AS vehicle, registration_count
FROM gold.top_10_models ORDER BY registration_count DESC
```

**Q3 — CAFV Geographic Concentration** (Bar chart, X: county, Y: total):
```sql
SELECT county, SUM(cafv_vehicle_count) AS total
FROM gold.cafv_geographic_concentration
GROUP BY county ORDER BY total DESC LIMIT 20
```

**Q4 — Year-over-Year Change by County** (Line chart, X: model_year, Y: each county column):
```sql
SELECT
    model_year,
    MAX(CASE WHEN county = 'King' THEN pct_change END) AS "King",
    MAX(CASE WHEN county = 'Snohomish' THEN pct_change END) AS "Snohomish",
    MAX(CASE WHEN county = 'Pierce' THEN pct_change END) AS "Pierce",
    MAX(CASE WHEN county = 'Clark' THEN pct_change END) AS "Clark",
    MAX(CASE WHEN county = 'Thurston' THEN pct_change END) AS "Thurston"
FROM gold.yoy_change_by_county
WHERE model_year >= 2017
AND county IN ('King', 'Snohomish', 'Pierce', 'Clark', 'Thurston')
GROUP BY model_year ORDER BY model_year
```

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

## DBT Tests

| Test | Column | Severity |
|------|--------|----------|
| not_null | vin | error |
| not_null | model_year | error |
| not_null | county | warn (15 rows with null county in source) |
| unique | dol_vehicle_id | error |
| accepted_values | cafv_eligibility | error |
