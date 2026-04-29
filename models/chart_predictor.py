"""Temporal buzz forecasting pipeline for artist ranking."""
import json
import logging
import os
import sys
from pathlib import Path

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error
from config.pipeline_status import append_feature_importance_snapshot, utc_now_iso

try:
    from loguru import logger
except ImportError:  # pragma: no cover - depends on environment
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)

DELTA_PATH = os.getenv("DELTA_LAKE_PATH", "./data/delta_lake")
MODEL_PATH = Path("./models/chart_predictor.pkl")
METADATA_PATH = Path("./models/chart_predictor_metrics.json")
PANEL_PATH = Path(DELTA_PATH) / "gold" / "artist_forecast_panel" / "data.parquet"

FORECAST_HORIZON_DAYS = 7
MIN_HISTORY_DAYS = 28
BACKTEST_FOLDS = 3
BACKTEST_WINDOW_DAYS = 28

FEATURE_COLS = [
    "tweets_sum_3d",
    "tweets_sum_7d",
    "tweets_sum_14d",
    "tweets_sum_28d",
    "tweets_mean_7d",
    "tweets_mean_28d",
    "tweets_std_7d",
    "tweet_momentum_7v28",
    "likes_sum_7d",
    "likes_per_tweet_7d",
    "retweets_sum_7d",
    "retweets_per_tweet_7d",
    "sentiment_mean_7d",
    "sentiment_mean_28d",
    "sentiment_trend_7d",
    "day_of_week_sin",
    "day_of_week_cos",
    "energy",
    "danceability",
    "valence",
    "tempo",
    "artist_streams_log",
    "artist_avg_streams_per_track_log",
    "track_count",
]
TARGET = "future_7d_tweets"


def _load_gold_table(table_name: str) -> pd.DataFrame:
    path = Path(DELTA_PATH) / "gold" / table_name / "data.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"Missing Gold table: {path}. Run processing/silver_to_gold/tweets_metrics.py first."
        )
    return pd.read_parquet(path)


def _build_artist_static_features() -> pd.DataFrame:
    audio_sentiment = _load_gold_table("audio_sentiment")
    buzz_vs_streams = _load_gold_table("buzz_vs_streams")

    artist_audio = (
        audio_sentiment.groupby("artist")
        .agg(
            energy=("energy_%", "mean"),
            danceability=("danceability_%", "mean"),
            valence=("valence_%", "mean"),
            tempo=("bpm", "mean"),
        )
        .reset_index()
    )

    artist_scale = buzz_vs_streams[["artist", "total_streams", "track_count"]].copy()
    artist_scale["total_streams"] = pd.to_numeric(
        artist_scale["total_streams"], errors="coerce"
    ).fillna(0)
    artist_scale["track_count"] = pd.to_numeric(
        artist_scale["track_count"], errors="coerce"
    ).fillna(0)
    artist_scale["artist_streams_log"] = np.log1p(artist_scale["total_streams"])
    artist_scale["artist_avg_streams_per_track_log"] = np.log1p(
        artist_scale["total_streams"] / artist_scale["track_count"].replace(0, np.nan)
    ).fillna(0)

    return (
        artist_audio.merge(artist_scale, on="artist", how="inner")
        .drop(columns=["total_streams"])
        .reset_index(drop=True)
    )


def _add_temporal_features(daily_df: pd.DataFrame) -> pd.DataFrame:
    frame = daily_df.copy()
    frame["snapshot_date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.sort_values(["artist", "snapshot_date"]).reset_index(drop=True)

    numeric_cols = ["tweet_count", "avg_sentiment", "total_likes", "total_retweets"]
    for col in numeric_cols:
        frame[col] = pd.to_numeric(frame[col], errors="coerce").fillna(0)

    grouped = frame.groupby("artist", group_keys=False)

    for window in (3, 7, 14, 28):
        frame[f"tweets_sum_{window}d"] = grouped["tweet_count"].transform(
            lambda values: values.rolling(window, min_periods=window).sum()
        )

    frame["tweets_mean_7d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(7, min_periods=7).mean()
    )
    frame["tweets_mean_28d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(28, min_periods=28).mean()
    )
    frame["tweets_std_7d"] = grouped["tweet_count"].transform(
        lambda values: values.rolling(7, min_periods=7).std()
    ).fillna(0)
    frame["likes_sum_7d"] = grouped["total_likes"].transform(
        lambda values: values.rolling(7, min_periods=7).sum()
    )
    frame["retweets_sum_7d"] = grouped["total_retweets"].transform(
        lambda values: values.rolling(7, min_periods=7).sum()
    )
    frame["sentiment_mean_7d"] = grouped["avg_sentiment"].transform(
        lambda values: values.rolling(7, min_periods=7).mean()
    )
    frame["sentiment_mean_28d"] = grouped["avg_sentiment"].transform(
        lambda values: values.rolling(28, min_periods=28).mean()
    )
    frame["sentiment_trend_7d"] = frame["sentiment_mean_7d"] - grouped[
        "avg_sentiment"
    ].transform(lambda values: values.rolling(28, min_periods=28).mean())

    frame["tweet_momentum_7v28"] = (
        frame["tweets_mean_7d"] / frame["tweets_mean_28d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)
    frame["likes_per_tweet_7d"] = (
        frame["likes_sum_7d"] / frame["tweets_sum_7d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)
    frame["retweets_per_tweet_7d"] = (
        frame["retweets_sum_7d"] / frame["tweets_sum_7d"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)

    day_of_week = frame["snapshot_date"].dt.dayofweek
    frame["day_of_week_sin"] = np.sin(2 * np.pi * day_of_week / 7)
    frame["day_of_week_cos"] = np.cos(2 * np.pi * day_of_week / 7)

    return frame


def _add_future_targets(frame: pd.DataFrame) -> pd.DataFrame:
    enriched = frame.copy()
    grouped = enriched.groupby("artist", group_keys=False)
    enriched[TARGET] = grouped["tweet_count"].transform(
        lambda values: values.shift(-1)
        .rolling(FORECAST_HORIZON_DAYS, min_periods=FORECAST_HORIZON_DAYS)
        .sum()
        .shift(-(FORECAST_HORIZON_DAYS - 1))
    )
    return enriched


def build_training_frame() -> pd.DataFrame:
    """
    Build a temporally correct supervised dataset.

    Each row represents the end of day `snapshot_date` for one artist.
    Features only use information available up to that day.
    Target is the tweet volume over the next 7 days.
    """
    if PANEL_PATH.exists():
        panel_df = pd.read_parquet(PANEL_PATH)
        model_df = panel_df[["artist", "snapshot_date", *FEATURE_COLS, TARGET]].copy()
        model_df["snapshot_date"] = pd.to_datetime(model_df["snapshot_date"], errors="coerce")
        return model_df.dropna(subset=FEATURE_COLS + [TARGET]).reset_index(drop=True)

    daily_artist_buzz = _load_gold_table("daily_artist_buzz")
    static_features = _build_artist_static_features()

    frame = _add_temporal_features(daily_artist_buzz)
    frame = _add_future_targets(frame)
    frame = frame.merge(static_features, on="artist", how="inner")

    model_df = frame[["artist", "snapshot_date", *FEATURE_COLS, TARGET]].copy()
    model_df = model_df.dropna(subset=FEATURE_COLS + [TARGET]).reset_index(drop=True)
    return model_df


def _time_based_split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    unique_dates = np.array(sorted(frame["snapshot_date"].dropna().unique()))
    if len(unique_dates) < 90:
        raise ValueError(
            "Need at least 90 snapshot dates for a statistically meaningful temporal split."
        )

    test_days = max(BACKTEST_WINDOW_DAYS, int(len(unique_dates) * 0.2))
    cutoff_date = pd.Timestamp(unique_dates[-test_days])

    train_df = frame[frame["snapshot_date"] < cutoff_date].copy()
    test_df = frame[frame["snapshot_date"] >= cutoff_date].copy()
    if train_df.empty or test_df.empty:
        raise ValueError("Temporal split produced an empty train or test partition.")
    return train_df, test_df


def _build_regressor():
    return HistGradientBoostingRegressor(
        loss="squared_error",
        learning_rate=0.05,
        max_depth=6,
        max_iter=300,
        min_samples_leaf=20,
        random_state=42,
    )


def _rank_mae(test_df: pd.DataFrame, predictions: np.ndarray) -> float:
    ranked = test_df[["snapshot_date", "artist", TARGET]].copy()
    ranked["prediction"] = predictions
    per_day = []
    for _, day_frame in ranked.groupby("snapshot_date"):
        actual_rank = day_frame[TARGET].rank(method="dense", ascending=False)
        predicted_rank = day_frame["prediction"].rank(method="dense", ascending=False)
        per_day.append(np.abs(actual_rank - predicted_rank).mean())
    return float(np.mean(per_day)) if per_day else float("nan")


def _evaluate(train_df: pd.DataFrame, test_df: pd.DataFrame) -> tuple[object, dict]:
    model = _build_regressor()
    model.fit(train_df[FEATURE_COLS], train_df[TARGET])
    predictions = model.predict(test_df[FEATURE_COLS])

    rmse = float(np.sqrt(mean_squared_error(test_df[TARGET], predictions)))
    mae = mean_absolute_error(test_df[TARGET], predictions)
    rank_mae = _rank_mae(test_df, predictions)

    metrics = {
        "rmse": rmse,
        "mae": float(mae),
        "rank_mae": float(rank_mae),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_start": str(train_df["snapshot_date"].min().date()),
        "train_end": str(train_df["snapshot_date"].max().date()),
        "test_start": str(test_df["snapshot_date"].min().date()),
        "test_end": str(test_df["snapshot_date"].max().date()),
    }
    return model, metrics


def _calculate_feature_importance(model, test_df: pd.DataFrame) -> pd.DataFrame:
    result = permutation_importance(
        model,
        test_df[FEATURE_COLS],
        test_df[TARGET],
        n_repeats=10,
        random_state=42,
        scoring="neg_root_mean_squared_error",
    )
    importance_df = pd.DataFrame(
        {
            "feature": FEATURE_COLS,
            "importance_mean": result.importances_mean,
            "importance_std": result.importances_std,
            "evaluation_rows": int(len(test_df)),
        }
    ).sort_values("importance_mean", ascending=False)
    return importance_df.reset_index(drop=True)


def _backtest(frame: pd.DataFrame) -> list[dict]:
    unique_dates = np.array(sorted(frame["snapshot_date"].dropna().unique()))
    if len(unique_dates) < MIN_HISTORY_DAYS + BACKTEST_WINDOW_DAYS * 2:
        return []

    fold_starts = []
    last_possible_start = len(unique_dates) - BACKTEST_WINDOW_DAYS
    first_start = max(MIN_HISTORY_DAYS, len(unique_dates) // 2)
    if first_start >= last_possible_start:
        return []

    start_positions = np.linspace(
        first_start, last_possible_start - 1, num=BACKTEST_FOLDS, dtype=int
    )
    for start_idx in sorted(set(start_positions.tolist())):
        fold_starts.append(start_idx)

    results = []
    for fold_number, start_idx in enumerate(fold_starts, start=1):
        test_start = pd.Timestamp(unique_dates[start_idx])
        test_end_idx = min(start_idx + BACKTEST_WINDOW_DAYS - 1, len(unique_dates) - 1)
        test_end = pd.Timestamp(unique_dates[test_end_idx])

        train_df = frame[frame["snapshot_date"] < test_start].copy()
        test_df = frame[
            (frame["snapshot_date"] >= test_start)
            & (frame["snapshot_date"] <= test_end)
        ].copy()
        if train_df.empty or test_df.empty:
            continue

        _, metrics = _evaluate(train_df, test_df)
        metrics["fold"] = fold_number
        results.append(metrics)

    return results


def train(frame: pd.DataFrame) -> tuple[object, dict]:
    train_df, test_df = _time_based_split(frame)
    model, holdout_metrics = _evaluate(train_df, test_df)
    importance_df = _calculate_feature_importance(model, test_df)
    backtest_results = _backtest(frame)
    captured_at = utc_now_iso()

    final_model = _build_regressor()
    final_model.fit(frame[FEATURE_COLS], frame[TARGET])

    bundle = {
        "model": final_model,
        "feature_columns": FEATURE_COLS,
        "target": TARGET,
        "forecast_horizon_days": FORECAST_HORIZON_DAYS,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    append_feature_importance_snapshot(importance_df, delta_path=DELTA_PATH, captured_at=captured_at)

    metrics = {
        "task": "predict_next_7d_tweet_volume",
        "target": TARGET,
        "feature_columns": FEATURE_COLS,
        "forecast_horizon_days": FORECAST_HORIZON_DAYS,
        "min_history_days": MIN_HISTORY_DAYS,
        "train_rows": int(len(frame)),
        "artist_count": int(frame["artist"].nunique()),
        "date_start": str(frame["snapshot_date"].min().date()),
        "date_end": str(frame["snapshot_date"].max().date()),
        "model_type": "hist_gradient_boosting",
        "holdout": holdout_metrics,
        "backtest_folds": backtest_results,
        "feature_importance_top": importance_df.head(10).to_dict(orient="records"),
        "statistical_note": (
            "Model is trained on lagged artist-day features and evaluated with temporal splits. "
            "Dashboard rankings are derived from predicted next-7-day buzz, not leaked current ranks."
        ),
    }
    METADATA_PATH.write_text(json.dumps(metrics, indent=2))

    logger.info(
        f"Temporal model trained — holdout RMSE: {holdout_metrics['rmse']:.2f}, "
        f"MAE: {holdout_metrics['mae']:.2f}, "
        f"rank MAE: {holdout_metrics['rank_mae']:.2f}"
    )
    logger.info(f"Saved model to {MODEL_PATH}")
    logger.info(f"Saved metrics to {METADATA_PATH}")
    return final_model, metrics


def load_model_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model artifact not found: {MODEL_PATH}. Run python models/chart_predictor.py first."
        )
    bundle = joblib.load(MODEL_PATH)
    if isinstance(bundle, dict):
        return bundle
    raise ValueError(
        "Model artifact is from an older incompatible pipeline version. "
        "Retrain with `python models/chart_predictor.py`."
    )


def predict(frame: pd.DataFrame) -> np.ndarray:
    bundle = load_model_bundle()
    feature_columns = bundle["feature_columns"]
    return bundle["model"].predict(frame[feature_columns])


def forecast_next_window() -> pd.DataFrame:
    frame = build_training_frame()
    latest = (
        frame.sort_values(["artist", "snapshot_date"])
        .groupby("artist", as_index=False)
        .tail(1)
        .copy()
    )
    latest["predicted_future_7d_tweets"] = predict(latest)
    latest["predicted_buzz_rank"] = latest["predicted_future_7d_tweets"].rank(
        method="dense", ascending=False
    )
    latest["forecast_start_date"] = latest["snapshot_date"] + pd.Timedelta(days=1)
    latest["forecast_end_date"] = latest["snapshot_date"] + pd.Timedelta(
        days=FORECAST_HORIZON_DAYS
    )
    return latest.sort_values("predicted_buzz_rank").reset_index(drop=True)


def load_metrics() -> dict | None:
    if not METADATA_PATH.exists():
        return None
    return json.loads(METADATA_PATH.read_text())


def main():
    try:
        frame = build_training_frame()
    except FileNotFoundError as exc:
        logger.error(str(exc))
        raise SystemExit(1) from exc

    _, metrics = train(frame)
    forecast = forecast_next_window()

    logger.info("Next 7-day buzz forecast:")
    for _, row in forecast.iterrows():
        logger.info(
            f"  {row['artist']}: {row['predicted_future_7d_tweets']:.1f} "
            f"predicted tweets (rank {row['predicted_buzz_rank']:.0f})"
        )

    return metrics


if __name__ == "__main__":
    main()
