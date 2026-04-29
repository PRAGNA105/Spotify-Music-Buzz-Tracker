"""
Replay local Twitter CSV files into Kafka as a simulated live stream.

This replaces the Twitter/X API producer. It does not need bearer tokens or
developer credentials; it reads rows from data/raw/twitter_music/*.csv and
publishes them to the same music-buzz topic used by live Reddit.
"""
import json
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from kafka import KafkaProducer
from loguru import logger

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
TOPIC = os.getenv("MUSIC_BUZZ_TOPIC", "music-buzz")
CSV_DIR = Path(os.getenv("TWITTER_CSV_DIR", "./data/raw/twitter_music"))
DELTA_PATH = Path(os.getenv("DELTA_LAKE_PATH", "./data/delta_lake"))
STATE_PATH = DELTA_PATH / "monitoring" / "twitter_csv_replay_state.json"

BATCH_PER_ARTIST = int(os.getenv("TWITTER_CSV_BATCH_PER_ARTIST", 25))
POLL_INTERVAL = int(os.getenv("TWITTER_CSV_POLL_INTERVAL", 60))
ROW_DELAY_SECONDS = float(os.getenv("TWITTER_CSV_ROW_DELAY_SECONDS", 0.02))
LOOP_WHEN_DONE = os.getenv("TWITTER_CSV_LOOP", "true").lower() == "true"

ARTIST_FILES = {
    "Taylor Swift": "TaylorSwift13.csv",
    "Ed Sheeran": "edsheeran.csv",
    "Justin Bieber": "justinbieber.csv",
    "Rihanna": "Rihanna.csv",
}


def _load_state() -> dict[str, int]:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text())
    except json.JSONDecodeError:
        logger.warning(f"Could not parse replay state at {STATE_PATH}; starting from row 0")
        return {}


def _save_state(state: dict[str, int]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2))


def _load_artist_csv(artist: str, filename: str) -> pd.DataFrame:
    path = CSV_DIR / filename
    if not path.exists():
        logger.warning(f"Twitter CSV missing for {artist}: {path}")
        return pd.DataFrame()

    df = pd.read_csv(path)
    df["artist"] = artist
    df["parsed_date"] = pd.to_datetime(
        df.get("date", df.get("created_at")), errors="coerce", utc=True
    )
    df = df.dropna(subset=["parsed_date"]).sort_values("parsed_date").reset_index(drop=True)
    return df


def _number(row: pd.Series, column: str, default: int = 0) -> int:
    value = pd.to_numeric(row.get(column, default), errors="coerce")
    if pd.isna(value):
        return default
    return int(value)


def _record_from_row(artist: str, row: pd.Series) -> dict:
    tweet_id = str(row.get("id", "")).strip()
    if not tweet_id or tweet_id.lower() == "nan":
        tweet_id = f"{artist.lower().replace(' ', '_')}_{int(row.name)}"

    parsed_date = row["parsed_date"]
    text = str(row.get("content", "")).strip()
    like_count = _number(row, "likeCount")
    retweet_count = _number(row, "retweetCount")

    return {
        "id": f"twitter_csv_{tweet_id}",
        "artist": artist,
        "source": "twitter_csv",
        "text": text[:1000],
        "created_at": parsed_date.isoformat(),
        "created_utc": int(parsed_date.timestamp()),
        "like_count": like_count,
        "retweet_count": retweet_count,
        "reply_count": _number(row, "replyCount"),
        "quote_count": _number(row, "quoteCount"),
        "score": like_count + retweet_count,
        "url": "" if pd.isna(row.get("url", "")) else str(row.get("url", "")),
    }


def _next_batch(df: pd.DataFrame, offset: int) -> tuple[pd.DataFrame, int]:
    if df.empty:
        return df, offset

    if offset >= len(df):
        if not LOOP_WHEN_DONE:
            return df.iloc[0:0], offset
        offset = 0

    end = min(offset + BATCH_PER_ARTIST, len(df))
    return df.iloc[offset:end], end


def run() -> None:
    logger.info("Starting Twitter CSV replay producer - no Twitter/X API credentials required")
    logger.info(f"Reading CSV files from {CSV_DIR}")

    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )
    state = _load_state()
    datasets = {
        artist: _load_artist_csv(artist, filename)
        for artist, filename in ARTIST_FILES.items()
    }

    while True:
        total_sent = 0
        for artist, df in datasets.items():
            if df.empty:
                continue

            offset_key = ARTIST_FILES[artist]
            offset = int(state.get(offset_key, 0))
            batch, next_offset = _next_batch(df, offset)

            for _, row in batch.iterrows():
                record = _record_from_row(artist, row)
                if record["text"]:
                    producer.send(TOPIC, value=record)
                    total_sent += 1
                if ROW_DELAY_SECONDS > 0:
                    time.sleep(ROW_DELAY_SECONDS)

            state[offset_key] = int(next_offset)
            _save_state(state)
            logger.info(f"Sent {len(batch)} CSV tweets for {artist}; next row offset={next_offset}")

        producer.flush()
        logger.success(f"Twitter CSV replay cycle complete - {total_sent} records sent")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run()
