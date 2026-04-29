"""
Twitter/X streaming producer.
Listens for music-related tweets and publishes to Kafka topic 'music-buzz'.
Keep this running as a background process while the pipeline is live.
"""
import json
import os
import tweepy
from kafka import KafkaProducer
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
TOPIC = os.getenv("MUSIC_BUZZ_TOPIC", "music-buzz")

# Keywords to track — aligned with the active music analytics pipeline.
MUSIC_KEYWORDS = [
    "\"Taylor Swift\"",
    "\"Ed Sheeran\"",
    "\"Justin Bieber\"",
    "\"Rihanna\"",
    "\"new music\"",
    "\"album drop\"",
    "\"concert\"",
    "\"streaming charts\"",
]

producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
)


class MusicStreamListener(tweepy.StreamingClient):
    def on_tweet(self, tweet):
        payload = {
            "id":         str(tweet.id),
            "text":       tweet.text,
            "created_at": str(tweet.created_at),
            "author_id":  str(tweet.author_id),
        }
        producer.send(TOPIC, value=payload)
        logger.debug(f"Sent tweet {tweet.id} to Kafka")

    def on_error(self, status):
        logger.error(f"Stream error: {status}")


def start_stream():
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if not bearer_token:
        raise RuntimeError("TWITTER_BEARER_TOKEN is required to start the Twitter/X producer.")

    stream = MusicStreamListener(bearer_token)

    # Clear old rules so we don't duplicate filters
    rules = stream.get_rules()
    if rules.data:
        stream.delete_rules([r.id for r in rules.data])

    rule_query = " OR ".join(MUSIC_KEYWORDS) + " lang:en -is:retweet"
    stream.add_rules(tweepy.StreamRule(rule_query))
    logger.info("Twitter stream started — publishing to Kafka")
    stream.filter(tweet_fields=["created_at", "author_id"])


if __name__ == "__main__":
    start_stream()
