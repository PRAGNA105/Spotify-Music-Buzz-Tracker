"""
Silver → Gold: aggregate music tweet metrics + join with Spotify data.
Produces:
  - gold/artist_buzz          → tweet volume + sentiment per artist
  - gold/trending_tracks      → top 10 Spotify tracks by streams
  - gold/buzz_vs_streams      → Twitter buzz correlated with Spotify streams
  - gold/audio_sentiment      → audio features joined with sentiment scores
  - gold/daily_artist_buzz    → tweet volume per artist per day
  - gold/genre_breakdown      → genre popularity from Spotify
  - gold/artist_forecast_panel → artist-day temporal ML panel with future buzz targets
"""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

import numpy as np
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger
from config.genre_map import GENRE_MAP
from config.pipeline_status import (
    load_feature_importance_history,
    load_prediction_history,
)
from models.model_monitoring import (
    build_model_drift_daily,
    build_model_performance_daily,
    prepare_feature_importance_daily,
)

load_dotenv()
DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
FORECAST_HORIZON_DAYS = 7

def load_parquet(table_path: str) -> pd.DataFrame | None:
    path = Path(DELTA_PATH) / table_path / "data.parquet"
    if not path.exists():
        logger.warning(f"Table not found: {path}")
        return None
    return pd.read_parquet(path)

def load_parquet_dataset(table_path: str) -> pd.DataFrame | None:
    """Load either a single parquet file or a directory of batched parquet files."""
    dataset_dir = Path(DELTA_PATH) / table_path
    single_file = dataset_dir / "data.parquet"

    if single_file.exists():
        return pd.read_parquet(single_file)

    parquet_files = sorted(dataset_dir.glob("*.parquet"))
    if not parquet_files:
        logger.warning(f"Dataset not found: {dataset_dir}")
        return None

    return pd.read_parquet(dataset_dir)

def load_with_live(table_path: str) -> pd.DataFrame | None:
    """Load historical silver data, optionally merged with live Kafka data."""
    historical = load_parquet(table_path)
    if historical is None:
        return None

    live = load_parquet("silver/live_buzz_sentiment")
    if live is not None:
        combined = pd.concat([historical, live], ignore_index=True)
        if "id" in combined.columns:
            combined = combined.drop_duplicates(subset=["id"], keep="last")
        logger.info(f"Merged {len(historical)} historical + {len(live)} live sentiment records")
        return combined

    live = load_parquet_dataset("bronze/live_buzz")
    if live is not None:
        # Fallback when live sentiment backfill has not been run yet.
        live["sentiment_score"] = 0.0
        live["sentiment_label"] = "neutral"
        if "created_utc" in live.columns:
            live["date"] = pd.to_datetime(live["created_utc"], unit="s").dt.date
        elif "date" not in live.columns:
            live["date"] = pd.to_datetime("today").date()

        # Handle 'like_count', 'retweet_count' for live reddit data
        if "like_count" not in live.columns and "score" in live.columns:
            live["like_count"] = live["score"]
        if "retweet_count" not in live.columns:
            live["retweet_count"] = 0

        combined = pd.concat([historical, live], ignore_index=True)
        if "id" in combined.columns:
            combined = combined.drop_duplicates(subset=["id"])
        logger.info(f"Merged {len(historical)} historical + {len(live)} live records")
        return combined

    return historical

def build_artist_forecast_panel(
    daily: pd.DataFrame,
    buzz_vs_streams: pd.DataFrame,
    audio_sentiment: pd.DataFrame,
) -> pd.DataFrame:
    """Create an artist-day panel for temporal forecasting and ranking."""
    frame = daily.copy()
    frame["snapshot_date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.sort_values(["artist", "snapshot_date"]).reset_index(drop=True)

    grouped = frame.groupby("artist", group_keys=False)
    for window in (3, 7, 14, 28):
        frame[f"tweets_sum_{window}d"] = grouped["tweet_count"].transform(
            lambda values: values.rolling(window, min_periods=window).sum()
        )
    frame["tweets_mean_7d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(7, min_periods=7).mean()
    )
    frame["tweets_mean_28d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(28, min_periods=28).mean()
    )
    frame["tweets_std_7d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(7, min_periods=7).std()
    ).fillna(0)
    frame["likes_sum_7d"] = grouped["total_likes"].transform(
        lambda values: values.rolling(7, min_periods=7).sum()
    )
    frame["retweets_sum_7d"] = grouped["total_retweets"].transform(
        lambda values: values.rolling(7, min_periods=7).sum()
    )
    frame["sentiment_mean_7d"] = grouped["avg_sentiment"].transform(
        lambda values: values.rolling(7, min_periods=7).mean()
    )
    frame["sentiment_mean_28d"] = grouped["avg_sentiment"].transform(
        lambda values: values.rolling(28, min_periods=28).mean()
    )
    frame["sentiment_trend_7d"] = frame["sentiment_mean_7d"] - frame["sentiment_mean_28d"]
    frame["tweet_momentum_7v28"] = (
        frame["tweets_mean_7d"] / frame["tweets_mean_28d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)
    frame["likes_per_tweet_7d"] = (
        frame["likes_sum_7d"] / frame["tweets_sum_7d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)
    frame["retweets_per_tweet_7d"] = (
        frame["retweets_sum_7d"] / frame["tweets_sum_7d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)

    day_of_week = frame["snapshot_date"].dt.dayofweek
    frame["day_of_week_sin"] = np.sin(2 * np.pi * day_of_week / 7)
    frame["day_of_week_cos"] = np.cos(2 * np.pi * day_of_week / 7)

    frame["future_7d_tweets"] = grouped["tweet_count"].transform(
        lambda values: values.shift(-1)
        .rolling(FORECAST_HORIZON_DAYS, min_periods=FORECAST_HORIZON_DAYS)
        .sum()
        .shift(-(FORECAST_HORIZON_DAYS - 1))
    )

    audio_features = (
        audio_sentiment.groupby("artist")
        .agg(
            energy=("energy_%", "mean"),
            danceability=("danceability_%", "mean"),
            valence=("valence_%", "mean"),
            tempo=("bpm", "mean"),
        )
        .reset_index()
    )

    stream_features = buzz_vs_streams[["artist", "total_streams", "track_count"]].copy()
    stream_features["artist_streams_log"] = np.log1p(stream_features["total_streams"])
    stream_features["artist_avg_streams_per_track_log"] = np.log1p(
        stream_features["total_streams"] / stream_features["track_count"].replace(0, np.nan)
    ).fillna(0)

    frame = frame.merge(audio_features, on="artist", how="left")
    frame = frame.merge(
        stream_features[[
            "artist",
            "total_streams",
            "track_count",
            "artist_streams_log",
            "artist_avg_streams_per_track_log",
        ]],
        on="artist",
        how="left",
    )

    # Explicitly marked proxy targets for future stream-side modeling.
    artist_total_future_buzz = grouped["tweet_count"].transform(
        lambda values: values.shift(-1).iloc[::-1].cumsum().iloc[::-1]
    )
    future_buzz_share = (
        frame["future_7d_tweets"] / artist_total_future_buzz.replace(0, np.nan)
    ).clip(lower=0, upper=1)
    frame["future_7d_streams_proxy"] = (
        frame["total_streams"] * future_buzz_share
    ).fillna(0)
    frame["future_7d_streams_proxy_log"] = np.log1p(frame["future_7d_streams_proxy"])

    valid_target = frame["future_7d_tweets"].notna()
    frame.loc[valid_target, "future_7d_buzz_rank"] = (
        frame.loc[valid_target]
        .groupby("snapshot_date")["future_7d_tweets"]
        .rank(method="dense", ascending=False)
    )
    frame.loc[valid_target, "future_7d_streams_proxy_rank"] = (
        frame.loc[valid_target]
        .groupby("snapshot_date")["future_7d_streams_proxy"]
        .rank(method="dense", ascending=False)
    )

    frame["forecast_horizon_days"] = FORECAST_HORIZON_DAYS
    return frame


def refresh_monitoring_gold_tables(
    forecast_panel: pd.DataFrame,
    daily: pd.DataFrame,
    sentiment_df: pd.DataFrame,
) -> None:
    prediction_history = load_prediction_history(DELTA_PATH)
    if not prediction_history.empty:
        logger.info("Building gold/model_performance_daily")
        performance_daily = build_model_performance_daily(prediction_history, forecast_panel)
        if not performance_daily.empty:
            _save(performance_daily, "gold/model_performance_daily")

            logger.info("Building gold/model_drift_daily")
            drift_daily = build_model_drift_daily(performance_daily, daily, sentiment_df)
            if not drift_daily.empty:
                _save(drift_daily, "gold/model_drift_daily")

    feature_history = load_feature_importance_history(DELTA_PATH)
    if not feature_history.empty:
        logger.info("Building gold/feature_importance_daily")
        feature_importance_daily = prepare_feature_importance_daily(feature_history)
        if not feature_importance_daily.empty:
            _save(feature_importance_daily, "gold/feature_importance_daily")

def run():
    # Load data
    sentiment_df = load_with_live("silver/twitter_music_sentiment")
    spotify_df   = pd.read_parquet(Path(DELTA_PATH) / "bronze/spotify_charts/data.parquet")

    if sentiment_df is None:
        logger.error("Silver sentiment not found — run nlp/sentiment_music.py first")
        return

    # Fix Spotify columns
    spotify_df = spotify_df.rename(columns={
        "artist(s)_name": "artist",
        "track_name":     "track",
        "streams":        "streams",
    })
    spotify_df["streams"] = pd.to_numeric(spotify_df["streams"], errors="coerce")

    # Gold 1: artist buzz 
    logger.info("Building gold/artist_buzz")
    artist_buzz = (sentiment_df
        .groupby("artist")
        .agg(
            tweet_count     =("id",              "count"),
            avg_sentiment   =("sentiment_score", "mean"),
            positive_count  =("sentiment_label", lambda x: (x == "positive").sum()),
            negative_count  =("sentiment_label", lambda x: (x == "negative").sum()),
            neutral_count   =("sentiment_label", lambda x: (x == "neutral").sum()),
            total_likes     =("like_count",      "sum"),
            total_retweets  =("retweet_count",   "sum"),
        )
        .reset_index()
    )
    artist_buzz["genre"] = artist_buzz["artist"].map(GENRE_MAP).fillna("Other")

    # Add robust rolling 7-day velocity
    sentiment_df["parsed_date"] = (
        pd.to_datetime(sentiment_df["date"], errors="coerce", utc=True)
        .dt.tz_convert(None)
        .dt.normalize()
    )
    daily_counts = sentiment_df.groupby(["artist", "parsed_date"]).size().reset_index(name="daily_count")
    daily_counts = daily_counts.sort_values(["artist", "parsed_date"])
    
    daily_counts["tweet_velocity_7d"] = (
        daily_counts.groupby("artist")["daily_count"]
        .transform(lambda x: x.rolling(7, min_periods=1).sum())
    )
    # take the latest velocity for the artist buzz snapshot
    latest_velocity = daily_counts.groupby("artist").last().reset_index()[["artist", "tweet_velocity_7d"]]
    
    artist_buzz = artist_buzz.merge(latest_velocity, on="artist", how="left").fillna({"tweet_velocity_7d": 0})
    _save(artist_buzz, "gold/artist_buzz")

    # Gold 2: trending tracks 
    logger.info("Building gold/trending_tracks")
    trending = (spotify_df
        .sort_values("streams", ascending=False)
        .head(20)
        [["track", "artist", "streams", "in_spotify_charts",
          "danceability_%", "energy_%", "valence_%", "bpm"]]
    )
    _save(trending, "gold/trending_tracks")

    # Gold 3: buzz vs streams 
    logger.info("Building gold/buzz_vs_streams")
    twitter_artists = artist_buzz[["artist", "tweet_count", "avg_sentiment"]]
    spotify_artists = (spotify_df
        .groupby("artist")
        .agg(total_streams=("streams", "sum"), track_count=("track", "count"))
        .reset_index()
    )
    buzz_vs_streams = twitter_artists.merge(spotify_artists, on="artist", how="inner")
    buzz_vs_streams["stream_growth_7d"] = 0.05 # placeholder for model
    _save(buzz_vs_streams, "gold/buzz_vs_streams")

    # Gold 4: audio features + sentiment 
    logger.info("Building gold/audio_sentiment")
    spotify_clean = spotify_df[["artist", "track", "streams",
                                 "danceability_%", "energy_%",
                                 "valence_%", "bpm", "acousticness_%"]].copy()
    
    artist_sentiment = artist_buzz[["artist", "avg_sentiment"]].copy()
    artist_sentiment["positive_ratio"] = artist_buzz["positive_count"] / artist_buzz["tweet_count"]
    
    audio_sentiment = spotify_clean.merge(artist_sentiment, on="artist", how="left")
    _save(audio_sentiment, "gold/audio_sentiment")

    # Gold 5: daily artist buzz 
    logger.info("Building gold/daily_artist_buzz")
    sentiment_df["date_only"] = sentiment_df["parsed_date"].dt.date
    daily = (sentiment_df
        .groupby(["artist", "date_only"])
        .agg(
            tweet_count   =("id",              "count"),
            avg_sentiment =("sentiment_score", "mean"),
            total_likes   =("like_count",      "sum"),
            total_retweets=("retweet_count",   "sum"),
        )
        .reset_index()
        .rename(columns={"date_only": "date"})
    )
    _save(daily, "gold/daily_artist_buzz")

    # Gold 6: genre breakdown 
    logger.info("Building gold/genre_breakdown")
    spotify_df["genre"] = spotify_df["artist"].map(GENRE_MAP).fillna("Other")
    genre = (spotify_df
        .groupby("genre")
        .agg(
            total_streams=("streams", "sum"),
            track_count  =("track",   "count"),
            avg_energy   =("energy_%", "mean"),
            avg_dance    =("danceability_%", "mean"),
        )
        .reset_index()
        .sort_values("total_streams", ascending=False)
    )
    _save(genre, "gold/genre_breakdown")

    # Gold 7: temporal forecast panel
    logger.info("Building gold/artist_forecast_panel")
    forecast_panel = build_artist_forecast_panel(daily, buzz_vs_streams, audio_sentiment)
    _save(forecast_panel, "gold/artist_forecast_panel")

    refresh_monitoring_gold_tables(forecast_panel, daily, sentiment_df)

    logger.success("All Gold tables built successfully!")

def _save(df: pd.DataFrame, table_path: str):
    path = Path(DELTA_PATH) / table_path
    path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path / "data.parquet", index=False)
    logger.info(f"Saved {len(df)} rows to {table_path}")

if __name__ == "__main__":
    run()
