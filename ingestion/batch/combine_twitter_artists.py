"""
Combines individual artist Twitter CSVs into one unified dataset.
Adds an 'artist' column to each before combining.
"""
import pandas as pd
from pathlib import Path
from loguru import logger

RAW_PATH    = Path("data/raw/twitter_music")
OUTPUT_PATH = Path("data/delta_lake/bronze/twitter_music")
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

ARTISTS = {
    "TaylorSwift13.csv": "Taylor Swift",
    "justinbieber.csv":  "Justin Bieber",
    "Rihanna.csv":       "Rihanna",
    "edsheeran.csv":     "Ed Sheeran",
}

dfs = []
for filename, artist_name in ARTISTS.items():
    path = RAW_PATH / filename
    if not path.exists():
        logger.warning(f"{filename} not found — skipping")
        continue
    df = pd.read_csv(path, encoding="latin-1")
    df["artist"] = artist_name
    # Standardise columns we care about
    df = df.rename(columns={
        "content":      "text",
        "created_at":   "created_at",
        "likeCount":    "like_count",
        "retweetCount": "retweet_count",
        "quoteCount":   "quote_count",
        "replyCount":   "reply_count",
    })
    df = df[["id", "artist", "text", "created_at", "date",
             "like_count", "retweet_count", "quote_count", "reply_count"]]
    dfs.append(df)
    logger.info(f"Loaded {len(df)} tweets for {artist_name}")

combined = pd.concat(dfs, ignore_index=True)
combined["id"] = combined["artist"].str.replace(" ", "") + "_" + combined.index.astype(str)
combined.to_parquet(OUTPUT_PATH / "data.parquet", index=False)
logger.success(f"Combined dataset: {len(combined)} tweets across {len(dfs)} artists")