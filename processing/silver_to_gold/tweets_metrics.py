"""
Silver → Gold: aggregate music tweet metrics + join with Spotify data.
Produces:
  - gold/artist_buzz          → tweet volume + sentiment per artist
  - gold/trending_tracks      → top 10 Spotify tracks by streams
  - gold/buzz_vs_streams      → Twitter buzz correlated with Spotify streams
  - gold/audio_sentiment      → audio features joined with sentiment scores
  - gold/daily_artist_buzz    → tweet volume per artist per day
  - gold/genre_breakdown      → genre popularity from Spotify
"""
import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

load_dotenv()
DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")

# Genre mapping — manual since Spotify CSV has no genre column
GENRE_MAP = {
    "Taylor Swift":   "Pop",
    "Ed Sheeran":     "Pop",
    "Justin Bieber":  "Pop",
    "Rihanna":        "R&B",
    "The Weeknd":     "R&B",
    "BTS":            "K-Pop",
    "Bad Bunny":      "Latin",
    "Harry Styles":   "Pop",
    "SZA":            "R&B",
    "Drake":          "Hip-Hop",
    "Kendrick Lamar": "Hip-Hop",
    "Doja Cat":       "Pop",
    "Billie Eilish":  "Alt-Pop",
    "Olivia Rodrigo": "Pop",
    "Morgan Wallen":  "Country",
    "Arctic Monkeys": "Indie Rock",
    "Eminem":         "Hip-Hop",
    "NewJeans":       "K-Pop",
    "Karol G":        "Latin",
    "Feid":           "Latin",
}


def load_parquet(table_path: str) -> pd.DataFrame | None:
    path = Path(DELTA_PATH) / table_path / "data.parquet"
    if not path.exists():
        logger.warning(f"Table not found: {path}")
        return None
    return pd.read_parquet(path)


def run():
    # Load data
    sentiment_df = load_parquet("silver/twitter_music_sentiment")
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
    twitter_artists = (sentiment_df
        .groupby("artist")
        .agg(tweet_count=("id", "count"), avg_sentiment=("sentiment_score", "mean"))
        .reset_index()
    )
    spotify_artists = (spotify_df
        .groupby("artist")
        .agg(total_streams=("streams", "sum"), track_count=("track", "count"))
        .reset_index()
    )
    buzz_vs_streams = twitter_artists.merge(spotify_artists, on="artist", how="inner")
    _save(buzz_vs_streams, "gold/buzz_vs_streams")

    # Gold 4: audio features + sentiment 
    logger.info("Building gold/audio_sentiment")
    spotify_clean = spotify_df[["artist", "track", "streams",
                                 "danceability_%", "energy_%",
                                 "valence_%", "bpm", "acousticness_%"]].copy()
    artist_sentiment = sentiment_df.groupby("artist").agg(
        avg_sentiment  =("sentiment_score", "mean"),
        positive_ratio =("sentiment_label", lambda x: (x == "positive").mean()),
    ).reset_index()
    audio_sentiment = spotify_clean.merge(artist_sentiment, on="artist", how="left")
    _save(audio_sentiment, "gold/audio_sentiment")

    # Gold 5: daily artist buzz 
    logger.info("Building gold/daily_artist_buzz")
    sentiment_df["date"] = pd.to_datetime(
        sentiment_df["date"], errors="coerce"
    ).dt.date
    daily = (sentiment_df
        .groupby(["artist", "date"])
        .agg(
            tweet_count   =("id",              "count"),
            avg_sentiment =("sentiment_score", "mean"),
            total_likes   =("like_count",      "sum"),
            total_retweets=("retweet_count",   "sum"),
        )
        .reset_index()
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

    logger.success("All Gold tables built successfully!")


def _save(df: pd.DataFrame, table_path: str):
    path = Path(DELTA_PATH) / table_path
    path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path / "data.parquet", index=False)
    logger.info(f"Saved {len(df)} rows to {table_path}")


if __name__ == "__main__":
    run()