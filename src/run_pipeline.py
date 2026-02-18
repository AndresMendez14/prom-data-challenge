"""Main entry point: runs the full ETL pipeline (extract -> load -> dbt run -> dbt test)."""

import logging
import subprocess
import sys
import time

from src.extract import extract
from src.load import load

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DBT_PROJECT_DIR = "dbt_ev"


def run_dbt(command: str):
    """Run a dbt command inside the dbt project directory."""
    logger.info(f"Running: dbt {command} ...")
    result = subprocess.run(
        ["dbt", command],
        cwd=DBT_PROJECT_DIR,
        capture_output=True,
        text=True,
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"dbt {command} failed with exit code {result.returncode}")


def main():
    pipeline_start = time.time()

    logger.info("=== Step 1/4: Extract ===")
    extract()

    logger.info("=== Step 2/4: Load ===")
    load()

    logger.info("=== Step 3/4: Transform (dbt run) ===")
    run_dbt("run")

    logger.info("=== Step 4/4: Test (dbt test) ===")
    run_dbt("test")

    elapsed = time.time() - pipeline_start
    logger.info(f"Pipeline completed in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
