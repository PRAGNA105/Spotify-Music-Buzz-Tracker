"""
Streams Reddit comments mentioning music artists into Kafka.
"""
from loguru import logger
from infra.kafka.reddit_producer import (
    SUBREDDITS,
    extract_artist,
    get_producer,
    get_reddit,
)

def run():
    reddit    = get_reddit()
    producer  = get_producer()
    subreddit = reddit.subreddit(SUBREDDITS)
    
    logger.info(f"Streaming comments from r/{SUBREDDITS}")

    for comment in subreddit.stream.comments(skip_existing=True):
        artist = extract_artist(comment.body)
        if not artist:
            continue

        record = {
            "id":          f"reddit_comment_{comment.id}",
            "artist":      artist,
            "source":      "reddit_comment",
            "text":        comment.body[:1000],
            "created_utc": comment.created_utc,
            "score":       comment.score,
            "subreddit":   comment.subreddit.display_name,
        }
        producer.send("music-buzz", value=record)
        logger.info(f"[Reddit Comment] {artist} — {comment.body[:60]}")

if __name__ == "__main__":
    run()
