"""
Bronze → Silver: clean and deduplicate tweets using pandas.
"""
import os
import re
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")


def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    return text.strip()


def run():
    bronze_path = Path(DELTA_PATH) / "bronze" / "twitter_buzz" / "data.parquet"
    if not bronze_path.exists():
        logger.error("Bronze twitter_buzz not found — run ingest_kaggle.py first")
        return

    logger.info("Reading bronze/twitter_buzz")
    df = pd.read_parquet(bronze_path)

    # Use index as unique id since original id precision is lost in float
    df["id"] = "bw_" + df.index.astype(str)

    df = df.dropna(subset=["text"])
    df["text_clean"] = df["text"].apply(clean_text)
    df = df[df["text_clean"].str.len() > 10]
    df["created_at"] = pd.to_datetime(df["time"], unit="ms", errors="coerce")
    df["date"] = df["created_at"].dt.date
    df["artist"] = df["author"]

    output_path = Path(DELTA_PATH) / "silver" / "tweets"
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "data.parquet", index=False)
    logger.success(f"Silver tweets written: {len(df)} rows")

if __name__ == "__main__":
    run()