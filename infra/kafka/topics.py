'''Creates Kafka topics for both legacy and active music pipelines.'''
"""
Creates all Kafka topics needed by the pipeline.
Run once: python infra/kafka/topics.py
"""
from kafka.admin import KafkaAdminClient, NewTopic

KAFKA_BOOTSTRAP = "localhost:9092"

TOPICS = [
    # Active unified buzz topic used by live Reddit/X producers and Bronze consumer.
    NewTopic(name="music-buzz",        num_partitions=3, replication_factor=1),
    # Legacy topics retained for backwards compatibility with earlier experiments.
    NewTopic(name="tweets-raw",         num_partitions=3, replication_factor=1),
    NewTopic(name="charts-raw",         num_partitions=1, replication_factor=1),
    NewTopic(name="reddit-raw",         num_partitions=1, replication_factor=1),
    NewTopic(name="sentiment-enriched", num_partitions=3, replication_factor=1),
    NewTopic(name="alerts",             num_partitions=1, replication_factor=1),
]

if __name__ == "__main__":
    admin = KafkaAdminClient(bootstrap_servers=KAFKA_BOOTSTRAP)
    admin.create_topics(new_topics=TOPICS, validate_only=False)
    print("Topics created:", [t.name for t in TOPICS])
