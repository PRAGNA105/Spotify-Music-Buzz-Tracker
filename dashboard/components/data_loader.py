"""
Shared data loader for all dashboard pages.
Reads Gold Delta tables as pandas DataFrames.
All dashboard pages import from here — never read files directly in pages.
"""
import os
import pandas as pd
from pathlib import Path
from loguru import logger

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")

class PipelineNotRunError(Exception):
    pass

def _read_parquet_path(path: Path) -> pd.DataFrame:
    try:
        return pd.read_parquet(path)
    except Exception as e:
        logger.error(f"Failed to load parquet data from {path}: {e}")
        raise PipelineNotRunError(f"Failed to load parquet data from {path}: {e}")

def load_gold_table(table_name: str) -> pd.DataFrame:
    """
    Load a Gold table as a pandas DataFrame.
    Raises PipelineNotRunError if the table hasn't been created yet.
    """
    path = Path(DELTA_PATH) / "gold" / table_name / "data.parquet"
    if not path.exists():
        raise PipelineNotRunError(
            f"Gold table not found: {path} — please run python processing/silver_to_gold/tweets_metrics.py first"
        )
    return _read_parquet_path(path)

def load_optional_gold_table(table_name: str) -> pd.DataFrame | None:
    path = Path(DELTA_PATH) / "gold" / table_name / "data.parquet"
    if not path.exists():
        return None
    return _read_parquet_path(path)

def load_dataset(relative_path: str) -> pd.DataFrame:
    """
    Load a parquet file or a directory of parquet files relative to DELTA_PATH.
    Useful for non-Gold datasets like bronze/live_buzz.
    """
    path = Path(DELTA_PATH) / relative_path
    if path.is_file():
        return _read_parquet_path(path)
    if path.is_dir():
        parquet_files = sorted(path.glob("*.parquet"))
        if parquet_files:
            return _read_parquet_path(path)
    raise PipelineNotRunError(
        f"Dataset not found: {path} — please run the required ingestion step first"
    )
