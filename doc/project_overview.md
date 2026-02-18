# Project Overview

## Approach

This project implements an ETL data pipeline that ingests the Washington State Electric Vehicle Population Data (~271K rows), stores it in PostgreSQL, transforms it using DBT following the Medallion Architecture, and visualizes the results through Metabase.

## Architecture — Medallion Pattern

```
  data.wa.gov (CSV)
        │
        ▼  Extract (Python requests — streaming download)
  data/raw/ev_population.csv
        │
        ▼  Load (Python psycopg2 COPY — bulk load)
  ┌──────────────────────────┐
  │  PostgreSQL (Docker)     │
  │                          │
  │  bronze schema           │  ← Raw data as-is (all TEXT)
  │         │                │
  │         ▼ DBT            │
  │  silver schema           │  ← Cleaned, typed, normalized
  │         │                │
  │         ▼ DBT            │
  │  gold schema             │  ← Analytical models (4 questions)
  └──────────┬───────────────┘
             │
             ▼
          Metabase
       (localhost:3000)
```

### Bronze Layer
Raw data exactly as received from the source. All 16 columns stored as TEXT with no transformations. This preserves the original data as an audit trail and allows reprocessing if transformation logic changes.

### Silver Layer
Cleaned and typed version of the data:
- Proper data types: INTEGER, BIGINT, NUMERIC, VARCHAR
- Trimmed whitespace, uppercased manufacturer names
- Latitude/longitude extracted from POINT geometry strings
- Invalid rows filtered (null VIN or model_year)

### Gold Layer
Business-level aggregations answering the 4 analytical questions:
1. **ev_registrations_per_year** — Total registrations grouped by model year
2. **top_10_models** — Top 10 EV models by registration count
3. **cafv_geographic_concentration** — CAFV-eligible vehicles by county and city
4. **yoy_change_by_county** — Year-over-year change with absolute and percentage delta

## Design Decisions

### Why CSV over other available formats
The data.wa.gov endpoint offers five formats: CSV, JSON, XML, RDF, and a landing page. CSV was chosen because:
- **vs JSON**: The JSON endpoint wraps data in Socrata metadata with rows as arrays-of-arrays (no column names), making it harder to parse. JSON is also 2-3x larger in file size.
- **vs XML**: XML is verbose with heavy parsing overhead and not suited for flat tabular data ingestion.
- **vs RDF**: RDF is designed for linked data and semantic web use cases — overkill for loading tabular data into a relational database.
- **CSV advantages**: Lightweight, maps 1:1 to SQL columns, and supports PostgreSQL `COPY` bulk load — the industry standard for flat file ingestion.

### Why COPY for loading
PostgreSQL's `COPY` command is the fastest way to bulk-load CSV data. It bypasses the SQL parser and writes directly to the table, handling ~271K rows in seconds.

### Why DBT for transformations
I saw this challenge as an opportunity to pick up DBT, the industry standard for analytics engineering. It provides SQL-based transformations with dependency management, a built-in testing framework (not_null, unique, accepted_values), and schema documentation alongside the models. DBT enforces good practices like separating transformation layers and testing data quality, which aligned well with the medallion architecture approach.

### Why Metabase over Power BI
Power BI's desktop application is only available for Windows. Since I'm developing on macOS, I opted for Metabase — another tool I hadn't used before but wanted to explore. It runs as a Docker container, connects directly to PostgreSQL, and provides an interactive UI for building dashboards. It turned out to be a great fit: lightweight, easy to configure, and well-suited for exploring SQL-based gold layer tables.

### Why Medallion Architecture
The three-layer approach (bronze/silver/gold) provides:
- **Traceability**: raw data is always preserved in bronze
- **Reprocessing**: silver and gold can be rebuilt without re-extracting
- **Separation of concerns**: each layer has a clear purpose

### Why the ETL pipeline runs locally instead of inside a container
The Python ETL code (extract and load) runs on the host machine rather than inside a Docker container. This was a deliberate decision to keep the project simple and easy to debug during development. Containerizing the ETL would add a Dockerfile, volume mounts for the data directory, and network configuration between containers — complexity that doesn't add value for a single-run pipeline. PostgreSQL and Metabase run in Docker because they are long-lived services that benefit from isolated environments. The ETL scripts are short-lived tasks that are easier to iterate on locally.

### Credentials and environment configuration
For this challenge, database credentials (user, password, port) are provided as defaults in `.env.example` and Docker Compose. This keeps the setup simple — a reviewer can run the pipeline with `cp .env.example .env` and everything works out of the box.

In a production environment, this would be handled differently:
- **Secrets manager** (e.g., AWS Secrets Manager, HashiCorp Vault) to store and rotate credentials
- **Environment-specific configuration** managed through CI/CD pipelines, never committed to the repository
- **Role-based access control** with separate read/write users for each layer (bronze, silver, gold)
- **The `.env` file is gitignored** — even in this challenge, the actual `.env` is never committed, only the `.env.example` template

## Data Transformations

### Silver: stg_ev_registrations
- Casts all columns to proper types (TEXT → INTEGER, BIGINT, NUMERIC)
- Extracts latitude/longitude from `POINT (lng lat)` format
- Uppercases manufacturer names for consistency
- Filters rows with null VIN or model_year

### Gold: ev_registrations_per_year
- Groups registrations by model_year
- Shows the growth trend of EV adoption over time

### Gold: top_10_models
- Ranks make/model combinations by registration count
- Limited to top 10 for focused analysis

### Gold: cafv_geographic_concentration
- Filters to CAFV-eligible vehicles only
- Groups by county and city to identify geographic hotspots

### Gold: yoy_change_by_county
- Uses the `LAG()` window function to access the previous year's registration count for each county. `LAG()` looks at the row before the current one within a partition (grouped by county, ordered by year), which allows comparing consecutive years without a self-join.
- Calculates both absolute change and percentage change
- Filters out first-year entries (no previous year to compare)

## Note on Gold Tables vs. Metabase Queries

The gold tables contain the **complete answer** to each analytical question — all counties, all years, all data. The SQL queries used in the Metabase dashboard are **presentation filters** that select a readable subset for visualization. For example, the `yoy_change_by_county` gold table contains data for every county and every year, but the Metabase chart filters to the top 5 counties from 2017 onward so the line chart remains readable. The underlying gold table is always the full dataset, available for any further analysis.

## Challenges and Solutions

1. **DBT schema routing**: DBT's default behavior prepends the profile schema to custom schemas (e.g., `public_silver` instead of `silver`). Solved with a custom `generate_schema_name` macro that routes models directly to the intended schema.

2. **Docker networking between services**: Getting PostgreSQL, Metabase, and Airflow to communicate required understanding Docker Compose networking — service names as hostnames, health checks for startup ordering, and shared networks for separate compose files.

3. **Data quality — null counties**: 15 rows have null county values in the source data. Handled by setting the DBT test to `warn` severity rather than failing, documenting it as a known data quality observation.

## Metabase Dashboard

Metabase connects directly to PostgreSQL and provides interactive visualization of the gold layer tables. The dashboard includes 4 charts answering each analytical question.

### Dashboard SQL Queries

**Q1 — EV Registrations per Model Year** (Bar chart):
```sql
SELECT * FROM gold.ev_registrations_per_year ORDER BY model_year
```

**Q2 — Top 10 EV Models** (Bar chart):
```sql
SELECT make || ' ' || model AS vehicle, registration_count
FROM gold.top_10_models
ORDER BY registration_count DESC
```

**Q3 — CAFV Geographic Concentration** (Bar chart, top 20 counties):
```sql
SELECT county, SUM(cafv_vehicle_count) AS total
FROM gold.cafv_geographic_concentration
GROUP BY county ORDER BY total DESC LIMIT 20
```

**Q4 — Year-over-Year Change by County** (Line chart, top 5 counties):

The gold table has the complete data for all counties. This query pivots the top 5 counties into separate columns and filters to 2017+ for a readable chart:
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
GROUP BY model_year
ORDER BY model_year
```
