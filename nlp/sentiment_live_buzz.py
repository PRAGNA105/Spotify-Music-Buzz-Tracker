"""
Sentiment analysis on live buzz records from Reddit/X streaming.
Reads bronze/live_buzz, writes silver/live_buzz_sentiment.
"""
import logging
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from transformers import pipeline

try:
    from loguru import logger
except ImportError:  # pragma: no cover - depends on environment
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
MODEL = os.getenv("HF_MODEL_SENTIMENT", "cardiffnlp/twitter-roberta-base-sentiment-latest")


def clean_text(text):
    if not isinstance(text, str):
        return ""
    import re

    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    return text.strip()


def load_live_buzz() -> pd.DataFrame | None:
    live_dir = Path(DELTA_PATH) / "bronze" / "live_buzz"
    if not live_dir.exists():
        logger.warning("bronze/live_buzz not found — skipping live sentiment backfill")
        return None

    parquet_files = sorted(live_dir.glob("*.parquet"))
    if not parquet_files:
        logger.warning("bronze/live_buzz exists but contains no parquet files")
        return None

    return pd.read_parquet(live_dir)


def normalize_live_schema(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()

    if "created_utc" in normalized.columns:
        normalized["created_at"] = pd.to_datetime(
            normalized["created_utc"], unit="s", errors="coerce"
        )
        normalized["date"] = normalized["created_at"].dt.date
    elif "created_at" in normalized.columns:
        normalized["created_at"] = pd.to_datetime(normalized["created_at"], errors="coerce")
        normalized["date"] = normalized["created_at"].dt.date
    elif "date" in normalized.columns:
        normalized["created_at"] = pd.to_datetime(normalized["date"], errors="coerce")
        normalized["date"] = normalized["created_at"].dt.date
    else:
        normalized["created_at"] = pd.Timestamp.utcnow()
        normalized["date"] = normalized["created_at"].dt.date

    if "like_count" not in normalized.columns:
        normalized["like_count"] = normalized.get("score", 0)
    if "retweet_count" not in normalized.columns:
        normalized["retweet_count"] = 0
    if "artist" not in normalized.columns:
        normalized["artist"] = "Unknown"
    if "source" not in normalized.columns:
        normalized["source"] = "live_buzz"

    normalized["text_clean"] = normalized["text"].apply(clean_text)
    normalized = normalized[normalized["text_clean"].str.len() > 5].copy()
    return normalized

def build_classifier():
    logger.info(f"Loading sentiment model: {MODEL}")
    return pipeline("sentiment-analysis", model=MODEL, truncation=True, max_length=128)

def run(classifier=None) -> int:
    df = load_live_buzz()
    if df is None:
        return 0

    df = normalize_live_schema(df)
    if df.empty:
        logger.warning("No valid live buzz records after cleaning — skipping")
        return 0

    if classifier is None:
        classifier = build_classifier()

    logger.info(f"Running live sentiment on {len(df)} records across {df['artist'].nunique()} artists...")
    results = classifier(df["text_clean"].tolist(), batch_size=64)

    df["sentiment_label"] = [r["label"].lower() for r in results]
    df["sentiment_score"] = [r["score"] for r in results]

    output_path = Path(DELTA_PATH) / "silver" / "live_buzz_sentiment"
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "data.parquet", index=False)
    logger.info(f"Live sentiment written: {len(df)} rows")
    return len(df)


if __name__ == "__main__":
    run()
