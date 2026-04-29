"""Continuously refresh Gold tables from new live Reddit/X buzz batches."""
import logging
import os
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

try:
    from loguru import logger
except ImportError:  # pragma: no cover - depends on environment
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)

from nlp.sentiment_live_buzz import build_classifier, run as run_live_sentiment
from processing.silver_to_gold.tweets_metrics import (
    refresh_monitoring_gold_tables,
    run as rebuild_gold,
)
from config.pipeline_status import (
    append_prediction_snapshot,
    read_pipeline_status,
    utc_now_iso,
    write_pipeline_status,
)

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
REFRESH_INTERVAL = int(os.getenv("LIVE_REFRESH_SECONDS", 60))
RETRAIN_MODEL = os.getenv("LIVE_RETRAIN_MODEL", "true").lower() == "true"
RETRAIN_INTERVAL = int(os.getenv("MODEL_RETRAIN_SECONDS", 21600))


def bronze_live_state() -> tuple[int, float]:
    """Return a lightweight fingerprint of the live bronze directory."""
    live_dir = Path(DELTA_PATH) / "bronze" / "live_buzz"
    if not live_dir.exists():
        return (0, 0.0)

    parquet_files = sorted(live_dir.glob("*.parquet"))
    if not parquet_files:
        return (0, 0.0)

    latest_mtime = max(path.stat().st_mtime for path in parquet_files)
    return (len(parquet_files), latest_mtime)


def live_sentiment_mtime() -> float:
    """Return the live sentiment output modification time if it exists."""
    sentiment_path = Path(DELTA_PATH) / "silver" / "live_buzz_sentiment" / "data.parquet"
    if not sentiment_path.exists():
        return 0.0
    return sentiment_path.stat().st_mtime


def capture_prediction_snapshot() -> None:
    from models.chart_predictor import forecast_next_window, load_metrics
    from dashboard.components.data_loader import load_dataset, load_gold_table

    forecast_df = forecast_next_window()
    metrics = load_metrics()
    snapshot = append_prediction_snapshot(forecast_df, model_metrics=metrics, delta_path=DELTA_PATH)
    try:
        sentiment_df = load_dataset("silver/twitter_music_sentiment")
        try:
            live_sentiment_df = load_dataset("silver/live_buzz_sentiment")
            sentiment_df = pd.concat([sentiment_df, live_sentiment_df], ignore_index=True)
        except Exception:
            pass
        refresh_monitoring_gold_tables(
            load_gold_table("artist_forecast_panel"),
            load_gold_table("daily_artist_buzz"),
            sentiment_df,
        )
    except Exception:
        # Monitoring Gold refresh is best-effort here; the main loop status is still updated below.
        pass
    write_pipeline_status(
        {
            "last_forecast_capture_at": utc_now_iso(),
            "last_forecast_rows": int(len(snapshot)),
            "model_available": True,
        },
        delta_path=DELTA_PATH,
    )


def retrain_model() -> bool:
    from models.chart_predictor import main as train_model

    logger.info("Retraining temporal forecast model")
    train_model()
    capture_prediction_snapshot()
    write_pipeline_status(
        {
            "last_model_retrain_at": utc_now_iso(),
            "model_available": True,
            "retrain_enabled": RETRAIN_MODEL,
            "retrain_interval_seconds": RETRAIN_INTERVAL,
        },
        delta_path=DELTA_PATH,
    )
    return True


def maybe_retrain_model(force: bool = False) -> bool:
    if not RETRAIN_MODEL:
        return False

    status = read_pipeline_status(DELTA_PATH)
    last_retrain = pd.to_datetime(status.get("last_model_retrain_at"), utc=True, errors="coerce")
    if not force and pd.notna(last_retrain):
        elapsed = time.time() - last_retrain.timestamp()
        if elapsed < RETRAIN_INTERVAL:
            return False

    return retrain_model()


def main():
    logger.info(
        f"Starting live Gold refresh worker (interval={REFRESH_INTERVAL}s, "
        f"retrain_model={RETRAIN_MODEL}, retrain_interval={RETRAIN_INTERVAL}s)"
    )
    classifier = None
    initial_state = bronze_live_state()
    if initial_state != (0, 0.0) and live_sentiment_mtime() >= initial_state[1]:
        last_state = initial_state
    else:
        last_state = (0, 0.0)
    write_pipeline_status(
        {
            "worker_status": "running",
            "worker_started_at": utc_now_iso(),
            "retrain_enabled": RETRAIN_MODEL,
            "retrain_interval_seconds": RETRAIN_INTERVAL,
            "latest_bronze_file_count": initial_state[0],
            "last_error": None,
            "last_error_at": None,
        },
        delta_path=DELTA_PATH,
    )

    while True:
        try:
            current_state = bronze_live_state()
            write_pipeline_status(
                {
                    "worker_status": "running",
                    "last_checked_at": utc_now_iso(),
                    "latest_bronze_file_count": current_state[0],
                    "latest_bronze_mtime": current_state[1] or None,
                },
                delta_path=DELTA_PATH,
            )

            if current_state != last_state and current_state != (0, 0.0):
                logger.info("Detected new live buzz batches — refreshing live sentiment and Gold tables")
                write_pipeline_status(
                    {
                        "worker_status": "refreshing",
                        "last_bronze_change_at": utc_now_iso(),
                    },
                    delta_path=DELTA_PATH,
                )
                if classifier is None:
                    classifier = build_classifier()

                scored_rows = run_live_sentiment(classifier=classifier)
                write_pipeline_status(
                    {
                        "last_sentiment_refresh_at": utc_now_iso(),
                        "last_sentiment_rows": int(scored_rows),
                    },
                    delta_path=DELTA_PATH,
                )
                if scored_rows > 0:
                    rebuild_gold()
                    write_pipeline_status(
                        {
                            "last_gold_refresh_at": utc_now_iso(),
                            "worker_status": "tracking_forecasts",
                        },
                        delta_path=DELTA_PATH,
                    )
                    try:
                        capture_prediction_snapshot()
                    except Exception as exc:
                        logger.warning(f"Skipping forecast snapshot capture: {exc}")
                        write_pipeline_status(
                            {
                                "model_available": False,
                                "last_forecast_error": str(exc),
                            },
                            delta_path=DELTA_PATH,
                        )

                    maybe_retrain_model(force=True)
                    try:
                        from dashboard.components.data_loader import load_dataset, load_gold_table

                        sentiment_df = load_dataset("silver/twitter_music_sentiment")
                        try:
                            live_sentiment_df = load_dataset("silver/live_buzz_sentiment")
                            sentiment_df = pd.concat([sentiment_df, live_sentiment_df], ignore_index=True)
                        except Exception:
                            pass
                        refresh_monitoring_gold_tables(
                            load_gold_table("artist_forecast_panel"),
                            load_gold_table("daily_artist_buzz"),
                            sentiment_df,
                        )
                    except Exception:
                        pass
                    logger.info("Live Gold refresh complete")
                else:
                    logger.info("No live rows were eligible for sentiment scoring; skipping Gold rebuild")

                last_state = current_state
            else:
                last_state = current_state
                maybe_retrain_model(force=False)

            write_pipeline_status({"worker_status": "idle"}, delta_path=DELTA_PATH)
        except Exception as exc:  # pragma: no cover - long-running worker safety
            logger.exception("Live Gold refresh worker loop failed")
            write_pipeline_status(
                {
                    "worker_status": "error",
                    "last_error": str(exc),
                    "last_error_at": utc_now_iso(),
                },
                delta_path=DELTA_PATH,
            )

        time.sleep(REFRESH_INTERVAL)


if __name__ == "__main__":
    main()
