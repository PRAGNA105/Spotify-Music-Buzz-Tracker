"""Shared helpers for persisting live pipeline status and forecast history."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")


def _monitoring_dir(delta_path: str | None = None) -> Path:
    return Path(delta_path or DELTA_PATH) / "monitoring"


def status_path(delta_path: str | None = None) -> Path:
    return _monitoring_dir(delta_path) / "pipeline_status.json"


def prediction_history_path(delta_path: str | None = None) -> Path:
    return _monitoring_dir(delta_path) / "prediction_history" / "data.parquet"


def feature_importance_history_path(delta_path: str | None = None) -> Path:
    return _monitoring_dir(delta_path) / "feature_importance_history" / "data.parquet"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_pipeline_status(delta_path: str | None = None) -> dict:
    path = status_path(delta_path)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}


def write_pipeline_status(updates: dict, delta_path: str | None = None) -> dict:
    path = status_path(delta_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    current = read_pipeline_status(delta_path)
    merged = {**current, **updates, "updated_at": utc_now_iso()}
    path.write_text(json.dumps(merged, indent=2))
    return merged


def load_prediction_history(delta_path: str | None = None) -> pd.DataFrame:
    path = prediction_history_path(delta_path)
    if not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path)


def load_feature_importance_history(delta_path: str | None = None) -> pd.DataFrame:
    path = feature_importance_history_path(delta_path)
    if not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path)


def append_prediction_snapshot(
    forecast_df: pd.DataFrame,
    model_metrics: dict | None = None,
    delta_path: str | None = None,
    captured_at: str | None = None,
) -> pd.DataFrame:
    if forecast_df.empty:
        return pd.DataFrame()

    path = prediction_history_path(delta_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    captured_at = captured_at or utc_now_iso()
    snapshot = forecast_df.copy()
    snapshot["captured_at"] = captured_at

    if model_metrics and model_metrics.get("holdout"):
        holdout = model_metrics["holdout"]
        snapshot["holdout_rmse"] = holdout.get("rmse")
        snapshot["holdout_mae"] = holdout.get("mae")
        snapshot["holdout_rank_mae"] = holdout.get("rank_mae")

    existing = load_prediction_history(delta_path)
    combined = pd.concat([existing, snapshot], ignore_index=True)
    dedupe_cols = ["captured_at", "artist", "snapshot_date"]
    combined = combined.drop_duplicates(subset=dedupe_cols, keep="last")
    combined.to_parquet(path, index=False)
    return snapshot


def append_feature_importance_snapshot(
    importance_df: pd.DataFrame,
    delta_path: str | None = None,
    captured_at: str | None = None,
) -> pd.DataFrame:
    if importance_df.empty:
        return pd.DataFrame()

    path = feature_importance_history_path(delta_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    captured_at = captured_at or utc_now_iso()
    snapshot = importance_df.copy()
    snapshot["captured_at"] = captured_at

    existing = load_feature_importance_history(delta_path)
    combined = pd.concat([existing, snapshot], ignore_index=True)
    dedupe_cols = ["captured_at", "feature"]
    combined = combined.drop_duplicates(subset=dedupe_cols, keep="last")
    combined.to_parquet(path, index=False)
    return snapshot
