"""Load: Bulk-load the CSV into PostgreSQL bronze schema using COPY."""

import logging
import time

import psycopg2

from src.config import DB_CONFIG, RAW_CSV_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
DROP TABLE IF EXISTS bronze.ev_registrations;
CREATE TABLE bronze.ev_registrations (
    vin                     TEXT,
    county                  TEXT,
    city                    TEXT,
    state                   TEXT,
    postal_code             TEXT,
    model_year              TEXT,
    make                    TEXT,
    model                   TEXT,
    ev_type                 TEXT,
    cafv_eligibility        TEXT,
    electric_range          TEXT,
    base_msrp               TEXT,
    legislative_district    TEXT,
    dol_vehicle_id          TEXT,
    vehicle_location        TEXT,
    electric_utility        TEXT,
    census_tract_2020       TEXT
);
"""


def load():
    """Create the bronze table and bulk-load the CSV using COPY."""
    logger.info("Connecting to PostgreSQL ...")
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    cur = conn.cursor()

    logger.info("Creating bronze.ev_registrations table (all TEXT columns) ...")
    cur.execute(CREATE_TABLE_SQL)

    logger.info(f"Loading CSV into bronze schema via COPY: {RAW_CSV_PATH}")
    start = time.time()

    with open(RAW_CSV_PATH, "r") as f:
        cur.copy_expert(
            "COPY bronze.ev_registrations FROM STDIN WITH CSV HEADER",
            f,
        )

    cur.execute("SELECT COUNT(*) FROM bronze.ev_registrations;")
    row_count = cur.fetchone()[0]

    elapsed = time.time() - start
    logger.info(f"Loaded {row_count:,} rows in {elapsed:.1f}s")

    cur.close()
    conn.close()


if __name__ == "__main__":
    load()
