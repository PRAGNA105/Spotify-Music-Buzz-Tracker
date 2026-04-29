"""
Streams Reddit comments/posts mentioning music artists into Kafka.
Requires: REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT in .env
"""
import os
import json
import praw
from kafka import KafkaProducer
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

ARTISTS = ["Taylor Swift", "Ed Sheeran", "Justin Bieber", "Rihanna"]
SUBREDDITS = "music+hiphopheads+popheads+rnb+indieheads"

def get_reddit():
    return praw.Reddit(
        client_id=os.getenv("REDDIT_CLIENT_ID"),
        client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
        user_agent=os.getenv("REDDIT_USER_AGENT", "music-buzz-tracker/1.0"),
    )

def get_producer():
    return KafkaProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

def extract_artist(text: str) -> str | None:
    text_lower = text.lower()
    for artist in ARTISTS:
        if artist.lower() in text_lower:
            return artist
    return None

def run():
    reddit   = get_reddit()
    producer = get_producer()
    subreddit = reddit.subreddit(SUBREDDITS)

    logger.info(f"Streaming from r/{SUBREDDITS}")

    for post in subreddit.stream.submissions(skip_existing=True):
        artist = extract_artist(f"{post.title} {post.selftext}")
        if not artist:
            continue

        record = {
            "id":           f"reddit_{post.id}",
            "artist":       artist,
            "source":       "reddit",
            "text":         f"{post.title}. {post.selftext}"[:1000],
            "created_utc":  post.created_utc,
            "score":        post.score,          # upvotes
            "num_comments": post.num_comments,
            "subreddit":    post.subreddit.display_name,
            "url":          post.url,
        }

        producer.send("music-buzz", value=record)
        logger.info(f"[Reddit] {artist} — {post.title[:60]}")

    producer.flush()

if __name__ == "__main__":
    run()
