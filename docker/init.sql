-- Initialize schemas for the Medallion Architecture
-- Bronze: raw data as-is from source
-- Silver: cleaned, typed, normalized
-- Gold: analytical models / aggregations

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- Separate database for Airflow metadata
CREATE DATABASE airflow_metadata;
