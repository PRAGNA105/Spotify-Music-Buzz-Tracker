"""
Silver → Gold: aggregate tweet metrics for dashboard using pandas.
"""
import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")


def load_parquet(table_path: str) -> pd.DataFrame | None:
    path = Path(DELTA_PATH) / table_path / "data.parquet"
    if not path.exists():
        logger.warning(f"Table not found: {path}")
        return None
    return pd.read_parquet(path)


def run():
    tweets    = load_parquet("silver/tweets")
    sentiment = load_parquet("silver/sentiment")

    if tweets is None:
        logger.error("Silver tweets not found — run tweets_cleaner.py first")
        return

    if sentiment is not None:
        enriched = tweets.merge(sentiment, on="id", how="left")
    else:
        enriched = tweets
        enriched["sentiment_score"] = None
        enriched["sentiment_label"] = None

    # artist column — use whatever column exists in your dataset
    artist_col = "artist" if "artist" in enriched.columns else enriched.columns[0]

    # Daily buzz per artist
    if "date" in enriched.columns:
        artist_daily = (enriched
            .groupby([artist_col, "date"])
            .agg(
                tweet_volume=("id", "count"),
                avg_sentiment=("sentiment_score", "mean"),
            )
            .reset_index()
        )
        output = Path(DELTA_PATH) / "gold" / "artist_daily_buzz"
        output.mkdir(parents=True, exist_ok=True)
        artist_daily.to_parquet(output / "data.parquet", index=False)

    # Top 10 trending
    trending = (enriched
        .groupby(artist_col)
        .agg(tweet_volume_24h=("id", "count"))
        .reset_index()
        .rename(columns={artist_col: "artist"})
        .sort_values("tweet_volume_24h", ascending=False)
        .head(10)
    )
    output = Path(DELTA_PATH) / "gold" / "trending_now"
    output.mkdir(parents=True, exist_ok=True)
    trending.to_parquet(output / "data.parquet", index=False)
    logger.success("Gold tables updated")


if __name__ == "__main__":
    run()