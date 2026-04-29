"""Tests for live pipeline status persistence."""
import pandas as pd

from config.pipeline_status import (
    append_prediction_snapshot,
    load_prediction_history,
    read_pipeline_status,
    write_pipeline_status,
)


def test_write_pipeline_status_merges_updates(tmp_path):
    write_pipeline_status({"worker_status": "running"}, delta_path=str(tmp_path))
    result = write_pipeline_status({"last_sentiment_rows": 12}, delta_path=str(tmp_path))

    assert result["worker_status"] == "running"
    assert result["last_sentiment_rows"] == 12
    assert "updated_at" in read_pipeline_status(delta_path=str(tmp_path))


def test_append_prediction_snapshot_persists_and_deduplicates(tmp_path):
    forecast = pd.DataFrame(
        {
            "artist": ["A"],
            "snapshot_date": [pd.Timestamp("2024-01-07")],
            "forecast_start_date": [pd.Timestamp("2024-01-08")],
            "forecast_end_date": [pd.Timestamp("2024-01-14")],
            "predicted_future_7d_tweets": [42.0],
            "predicted_buzz_rank": [1.0],
        }
    )

    append_prediction_snapshot(forecast, delta_path=str(tmp_path), captured_at="2024-01-08T00:00:00+00:00")
    append_prediction_snapshot(forecast, delta_path=str(tmp_path), captured_at="2024-01-08T00:00:00+00:00")

    history = load_prediction_history(delta_path=str(tmp_path))
    assert len(history) == 1
    assert history.loc[0, "artist"] == "A"
