"""Extract: Download the EV Population CSV from data.wa.gov (streaming)."""

import logging
import os
import time

import requests

from src.config import DATA_URL, RAW_CSV_PATH, RAW_DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def extract():
    """Download the CSV dataset using streaming to avoid loading it all in memory."""
    os.makedirs(RAW_DATA_DIR, exist_ok=True)

    logger.info("Downloading EV Population data from data.wa.gov ...")
    start = time.time()

    response = requests.get(DATA_URL, stream=True, timeout=300)
    response.raise_for_status()

    with open(RAW_CSV_PATH, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    elapsed = time.time() - start
    size_mb = os.path.getsize(RAW_CSV_PATH) / (1024 * 1024)
    logger.info(f"Download complete: {size_mb:.1f} MB in {elapsed:.1f}s -> {RAW_CSV_PATH}")


if __name__ == "__main__":
    extract()
