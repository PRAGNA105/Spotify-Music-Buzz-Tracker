"""Tests for live buzz sentiment normalization."""
import pandas as pd

from nlp.sentiment_live_buzz import normalize_live_schema


def test_normalize_live_schema_maps_reddit_fields():
    df = pd.DataFrame(
        [
            {
                "id": "reddit_1",
                "artist": "Rihanna",
                "text": "Rihanna is trending again",
                "created_utc": 1704067200,
                "score": 42,
                "source": "reddit",
            }
        ]
    )

    result = normalize_live_schema(df)

    assert len(result) == 1
    assert result.loc[0, "like_count"] == 42
    assert result.loc[0, "retweet_count"] == 0
    assert result.loc[0, "source"] == "reddit"
    assert str(result.loc[0, "date"]) == "2024-01-01"
