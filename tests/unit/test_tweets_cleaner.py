"""
Unit tests for the Bronze → Silver tweet cleaning step.
Run: pytest tests/ -v
"""
import pytest
from pyspark.sql import SparkSession
from processing.bronze_to_silver.tweets_cleaner import clean_text

@pytest.fixture(scope="module")
def spark():
    return SparkSession.builder.master("local").appName("test").getOrCreate()

def test_clean_text_removes_urls(spark):
    from pyspark.sql import functions as F
    df = spark.createDataFrame([("Check this out https://t.co/abc123",)], ["text"])
    result = df.withColumn("clean", clean_text(F.col("text"))).collect()[0]["clean"]
    assert "http" not in result

def test_clean_text_removes_mentions(spark):
    from pyspark.sql import functions as F
    df = spark.createDataFrame([("@SRK is amazing!",)], ["text"])
    result = df.withColumn("clean", clean_text(F.col("text"))).collect()[0]["clean"]
    assert "@" not in result