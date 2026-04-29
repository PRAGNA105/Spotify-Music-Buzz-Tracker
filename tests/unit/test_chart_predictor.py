"""Tests for the temporal chart predictor pipeline."""
import pandas as pd

from models.chart_predictor import (
    _add_future_targets,
    _time_based_split,
    TARGET,
)


def test_add_future_targets_uses_next_seven_days_only():
    df = pd.DataFrame(
        {
            "artist": ["A"] * 10,
            "date": pd.date_range("2024-01-01", periods=10, freq="D"),
            "tweet_count": list(range(1, 11)),
            "avg_sentiment": [0.5] * 10,
            "total_likes": [10] * 10,
            "total_retweets": [5] * 10,
        }
    )

    result = _add_future_targets(df)

    assert result.loc[0, TARGET] == sum(range(2, 9))
    assert result.loc[2, TARGET] == sum(range(4, 11))
    assert pd.isna(result.loc[3, TARGET])


def test_time_based_split_has_strict_temporal_order():
    dates = pd.date_range("2024-01-01", periods=120, freq="D")
    frame = pd.DataFrame(
        {
            "artist": ["A"] * 120,
            "snapshot_date": dates,
            "feature": range(120),
            TARGET: range(120),
        }
    )

    train_df, test_df = _time_based_split(frame)

    assert train_df["snapshot_date"].max() < test_df["snapshot_date"].min()
