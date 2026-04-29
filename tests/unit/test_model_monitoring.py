"""Tests for model monitoring tables."""
import pandas as pd

from models.model_monitoring import (
    build_model_drift_daily,
    build_model_performance_daily,
    prepare_feature_importance_daily,
)


def test_build_model_performance_daily_aggregates_metrics():
    prediction_history = pd.DataFrame(
        {
            "captured_at": ["2024-01-10T00:00:00+00:00", "2024-01-10T00:00:00+00:00"],
            "artist": ["A", "B"],
            "snapshot_date": [pd.Timestamp("2024-01-07"), pd.Timestamp("2024-01-07")],
            "predicted_future_7d_tweets": [12.0, 8.0],
        }
    )
    forecast_panel = pd.DataFrame(
        {
            "artist": ["A", "B"],
            "snapshot_date": [pd.Timestamp("2024-01-07"), pd.Timestamp("2024-01-07")],
            "future_7d_tweets": [10.0, 6.0],
            "tweets_sum_7d": [9.0, 7.0],
        }
    )

    result = build_model_performance_daily(prediction_history, forecast_panel)

    assert len(result) == 1
    assert result.loc[0, "mae"] == 2.0
    assert result.loc[0, "rmse"] == 2.0
    assert result.loc[0, "directional_accuracy"] == 0.5


def test_build_model_drift_daily_flags_degradation_and_new_trend():
    performance_daily = pd.DataFrame(
        {
            "evaluation_date": pd.to_datetime(["2024-01-09", "2024-01-10"], utc=True),
            "forecast_snapshot_date": pd.to_datetime(["2024-01-07", "2024-01-08"]),
            "mae": [2.0, 5.0],
            "rmse": [2.5, 5.5],
        }
    )
    daily_artist_buzz = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01"] * 2 + ["2024-01-08"] * 2),
            "tweet_count": [10, 12, 30, 35],
            "avg_sentiment": [0.2, 0.1, 0.8, 0.75],
        }
    )
    sentiment_history = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-01-01", "2024-01-08", "2024-01-08"],
            "sentiment_label": ["negative", "neutral", "positive", "positive"],
        }
    )

    result = build_model_drift_daily(performance_daily, daily_artist_buzz, sentiment_history)

    assert len(result) == 2
    assert bool(result.iloc[-1]["model_drift_flag"])
    assert bool(result.iloc[-1]["new_trend_flag"])
    assert "Model degrading" in result.iloc[-1]["alert_status"]


def test_prepare_feature_importance_daily_ranks_features():
    feature_history = pd.DataFrame(
        {
            "captured_at": ["2024-01-10T00:00:00+00:00", "2024-01-10T00:00:00+00:00"],
            "feature": ["tweets_sum_7d", "sentiment_mean_7d"],
            "importance_mean": [0.4, 0.2],
        }
    )

    result = prepare_feature_importance_daily(feature_history)

    assert list(result.sort_values("importance_rank")["feature"]) == [
        "tweets_sum_7d",
        "sentiment_mean_7d",
    ]
