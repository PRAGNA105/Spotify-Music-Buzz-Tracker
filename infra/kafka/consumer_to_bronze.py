"""
Consumes the music-buzz Kafka topic and lands live records into Bronze parquet.
Batches every N records or T seconds, whichever comes first.
"""
import json
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from kafka import KafkaConsumer
from loguru import logger

load_dotenv()

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
BATCH_SIZE = int(os.getenv("KAFKA_BATCH_SIZE", 100))
FLUSH_INTERVAL = int(os.getenv("KAFKA_FLUSH_SECONDS", 30))


def run():
    consumer = KafkaConsumer(
        "music-buzz",
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        group_id="bronze-writer",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )

    buffer = []
    last_flush = time.time()

    logger.info("Consumer started - writing to bronze/live_buzz")

    while True:
        message_batches = consumer.poll(timeout_ms=1000)
        for messages in message_batches.values():
            for message in messages:
                buffer.append(message.value)

        time_elapsed = time.time() - last_flush
        if buffer and (len(buffer) >= BATCH_SIZE or time_elapsed >= FLUSH_INTERVAL):
            _flush(buffer)
            consumer.commit()
            buffer = []
            last_flush = time.time()


def _flush(records: list):
    if not records:
        return

    df = pd.DataFrame(records)
    path = Path(DELTA_PATH) / "bronze" / "live_buzz"
    path.mkdir(parents=True, exist_ok=True)

    filename = f"batch_{int(time.time())}.parquet"
    df.to_parquet(path / filename, index=False)
    logger.success(f"Flushed {len(records)} records to bronze/live_buzz/{filename}")


if __name__ == "__main__":
    run()
