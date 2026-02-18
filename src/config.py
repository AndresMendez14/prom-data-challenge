import os
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", 5432)),
    "dbname": os.getenv("POSTGRES_DB", "ev_database"),
    "user": os.getenv("POSTGRES_USER", "ev_user"),
    "password": os.getenv("POSTGRES_PASSWORD", "ev_password"),
}

DATA_URL = "https://data.wa.gov/api/views/f6w7-q2d2/rows.csv?accessType=DOWNLOAD"
RAW_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw")
RAW_CSV_PATH = os.path.join(RAW_DATA_DIR, "ev_population.csv")
