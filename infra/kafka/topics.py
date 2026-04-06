''' Creates all 5 Kafka topics '''
"""
Creates all Kafka topics needed by the pipeline.
Run once: python infra/kafka/topics.py
"""
from kafka.admin import KafkaAdminClient, NewTopic

KAFKA_BOOTSTRAP = "localhost:9092"

TOPICS = [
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