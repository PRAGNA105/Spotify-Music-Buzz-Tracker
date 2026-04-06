"""
Sentiment analysis using HuggingFace.
Reads Silver tweets, writes Silver sentiment table.
"""
import os
import pandas as pd
from pathlib import Path
from transformers import pipeline
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
MODEL = os.getenv("HF_MODEL_SENTIMENT", "cardiffnlp/twitter-roberta-base-sentiment-latest")


def run():
    silver_path = Path(DELTA_PATH) / "silver" / "tweets" / "data.parquet"
    if not silver_path.exists():
        logger.error("Silver tweets not found — run tweets_cleaner.py first")
        return

    logger.info(f"Loading sentiment model: {MODEL}")
    classifier = pipeline("sentiment-analysis", model=MODEL, truncation=True, max_length=128)

    df = pd.read_parquet(silver_path)
    texts = df["text_clean"].tolist()

    logger.info(f"Running sentiment on {len(texts)} tweets...")
    results = classifier(texts, batch_size=64)

    df["sentiment_label"] = [r["label"].lower() for r in results]
    df["sentiment_score"] = [r["score"] for r in results]

    output_path = Path(DELTA_PATH) / "silver" / "sentiment"
    output_path.mkdir(parents=True, exist_ok=True)
    df[["id", "sentiment_label", "sentiment_score"]].to_parquet(
        output_path / "data.parquet", index=False
    )
    logger.success(f"Sentiment written: {len(df)} rows")


if __name__ == "__main__":
    run()