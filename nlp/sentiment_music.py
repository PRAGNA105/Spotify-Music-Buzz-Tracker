"""
Sentiment analysis on combined music artist tweets.
Reads bronze/twitter_music, writes silver/twitter_music_sentiment.
"""
import os
import pandas as pd
from pathlib import Path
from transformers import pipeline
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
MODEL      = os.getenv("HF_MODEL_SENTIMENT", "cardiffnlp/twitter-roberta-base-sentiment-latest")


def clean_text(text):
    if not isinstance(text, str):
        return ""
    import re
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    return text.strip()


def run():
    bronze_path = Path(DELTA_PATH) / "bronze" / "twitter_music" / "data.parquet"
    if not bronze_path.exists():
        logger.error("bronze/twitter_music not found — run combine_twitter_artists.py first")
        return

    logger.info(f"Loading sentiment model: {MODEL}")
    classifier = pipeline("sentiment-analysis", model=MODEL, truncation=True, max_length=128)

    df = pd.read_parquet(bronze_path)
    df["text_clean"] = df["text"].apply(clean_text)
    df = df[df["text_clean"].str.len() > 5]

    logger.info(f"Running sentiment on {len(df)} tweets across {df['artist'].nunique()} artists...")
    results = classifier(df["text_clean"].tolist(), batch_size=64)

    df["sentiment_label"] = [r["label"].lower() for r in results]
    df["sentiment_score"] = [r["score"]          for r in results]

    output_path = Path(DELTA_PATH) / "silver" / "twitter_music_sentiment"
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path / "data.parquet", index=False)
    logger.success(f"Sentiment written: {len(df)} rows")


if __name__ == "__main__":
    run()