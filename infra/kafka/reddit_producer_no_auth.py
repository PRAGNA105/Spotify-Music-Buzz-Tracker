"""
Uses Arctic Shift public API to pull Reddit posts without API credentials.
Polls for dashboard artists and publishes new records to the music-buzz topic.
"""
import json
import os
import time

import requests
from kafka import KafkaProducer
from loguru import logger

ARTIST_SUBREDDITS = {
    "Taylor Swift": ["TaylorSwift", "popheads", "music", "popculturechat"],
    "Ed Sheeran": ["EdSheeran", "popheads", "music"],
    "Justin Bieber": ["JustinBieber", "popheads", "music"],
    "Rihanna": ["rihanna", "popheads", "music", "popculturechat"],
}

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
POLL_INTERVAL = int(os.getenv("REDDIT_POLL_INTERVAL", 300))
INITIAL_LOOKBACK_SECONDS = int(os.getenv("REDDIT_INITIAL_LOOKBACK_SECONDS", 2_592_000))
API_URL = "https://arctic-shift.photon-reddit.com/api/posts/search"


def run():
    logger.info("Initializing Arctic Shift Reddit poller...")
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    seen_ids = set()
    now = int(time.time())
    last_seen = {
        (artist, subreddit): now - INITIAL_LOOKBACK_SECONDS
        for artist, subreddits in ARTIST_SUBREDDITS.items()
        for subreddit in subreddits
    }

    while True:
        total_sent = 0

        for artist, subreddits in ARTIST_SUBREDDITS.items():
            for subreddit in subreddits:
                logger.info(f"Fetching posts for {artist} in r/{subreddit} via Arctic Shift...")
                try:
                    resp = requests.get(
                        API_URL,
                        params={
                            "query": artist,
                            "subreddit": subreddit,
                            "limit": 100,
                            "after": last_seen[(artist, subreddit)],
                            "sort": "desc",
                        },
                        timeout=15,
                    )

                    if resp.status_code != 200:
                        logger.warning(
                            f"Arctic Shift returned {resp.status_code} for {artist} in r/{subreddit}: "
                            f"{resp.text[:300]}"
                        )
                        continue

                    data = resp.json().get("data", [])
                    new_posts = 0

                    for post in data:
                        post_id = f"reddit_{post.get('id', '')}"
                        if post_id in seen_ids:
                            continue

                        seen_ids.add(post_id)
                        producer.send(
                            "music-buzz",
                            {
                                "id": post_id,
                                "artist": artist,
                                "source": "reddit",
                                "text": f"{post.get('title', '')} {post.get('selftext', '')}"[:1000],
                                "created_utc": post.get("created_utc", int(time.time())),
                                "score": post.get("score", 0),
                                "num_comments": post.get("num_comments", 0),
                                "subreddit": post.get("subreddit", subreddit),
                                "url": post.get("url", ""),
                            },
                        )
                        new_posts += 1

                    if data:
                        last_seen[(artist, subreddit)] = max(
                            p.get("created_utc", last_seen[(artist, subreddit)]) for p in data
                        )

                    total_sent += new_posts
                    logger.info(f"  -> {new_posts} new posts for {artist} in r/{subreddit}")

                except Exception as exc:
                    logger.error(f"Error calling Arctic Shift for {artist} in r/{subreddit}: {exc}")

                time.sleep(1)

        if len(seen_ids) > 10_000:
            seen_ids = set(list(seen_ids)[-5_000:])

        producer.flush()
        logger.success(f"Poll complete - {total_sent} new records sent. Sleeping {POLL_INTERVAL}s...")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run()
