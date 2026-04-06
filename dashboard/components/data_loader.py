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


def load_gold_table(table_name: str) -> pd.DataFrame | None:
    """
    Load a Gold table as a pandas DataFrame.
    Returns None (with a warning) if the table hasn't been created yet.
    """
    path = Path(DELTA_PATH) / "gold" / table_name
    if not path.exists():
        logger.warning(f"Gold table not found: {path}  — run the pipeline first")
        return None
    try:
        return pd.read_parquet(path)
    except Exception as e:
        logger.error(f"Failed to load {table_name}: {e}")
        return None