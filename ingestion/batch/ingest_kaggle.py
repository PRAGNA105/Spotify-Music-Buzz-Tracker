"""
Batch ingestion: Kaggle CSVs → local parquet files (Bronze layer).
Uses pandas instead of PySpark — no Java required.
"""
import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")


def ingest_csv_to_bronze(csv_path: str, table_name: str):
    logger.info(f"Ingesting {csv_path} → bronze/{table_name}")
    df = pd.read_csv(csv_path, encoding="latin-1")
    output_path = Path(DELTA_PATH) / "bronze" / table_name
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "data.parquet", index=False)
    logger.success(f"Written {len(df)} rows to bronze/{table_name}")


if __name__ == "__main__":
    datasets = {
        "bollywood_box_office": "./data/raw/movie_data.csv",
        "twitter_buzz":         "./data/raw/twitter_kabir_singh_bollywood_movie.csv",
        "spotify_charts":       "./data/raw/spotify-2023.csv",
    }
    for table, path in datasets.items():
        if Path(path).exists():
            ingest_csv_to_bronze(path, table)
        else:
            logger.warning(f"File not found: {path} — skipping")