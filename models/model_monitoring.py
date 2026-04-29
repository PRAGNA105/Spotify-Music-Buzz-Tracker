"""Model monitoring tables derived from forecast tracking history."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _safe_pct_change(current: pd.Series, baseline: pd.Series) -> pd.Series:
    denominator = baseline.replace(0, np.nan)
    return ((current - baseline) / denominator) * 100


def build_model_performance_daily(
    prediction_history: pd.DataFrame,
    forecast_panel: pd.DataFrame,
) -> pd.DataFrame:
    if prediction_history.empty or forecast_panel.empty:
        return pd.DataFrame()

    history = prediction_history.copy()
    history["captured_at"] = pd.to_datetime(history["captured_at"], errors="coerce", utc=True)
    history["snapshot_date"] = pd.to_datetime(history["snapshot_date"], errors="coerce")
    history = history.dropna(subset=["captured_at", "snapshot_date", "artist"])
    if history.empty:
        return pd.DataFrame()

    actuals = forecast_panel[
        ["artist", "snapshot_date", "future_7d_tweets", "tweets_sum_7d"]
    ].copy().rename(
        columns={
            "future_7d_tweets": "actual_future_7d_tweets",
            "tweets_sum_7d": "baseline_tweets_sum_7d",
        }
    )
    actuals["snapshot_date"] = pd.to_datetime(actuals["snapshot_date"], errors="coerce")

    merged = history.merge(
        actuals,
        on=["artist", "snapshot_date"],
        how="inner",
    ).dropna(subset=["predicted_future_7d_tweets", "actual_future_7d_tweets"])
    if merged.empty:
        return pd.DataFrame()

    merged["evaluation_date"] = merged["captured_at"].dt.tz_convert("UTC").dt.normalize()
    merged["absolute_error"] = (
        merged["predicted_future_7d_tweets"] - merged["actual_future_7d_tweets"]
    ).abs()
    merged["squared_error"] = (
        merged["predicted_future_7d_tweets"] - merged["actual_future_7d_tweets"]
    ) ** 2
    merged["predicted_direction"] = np.sign(
        merged["predicted_future_7d_tweets"] - merged["baseline_tweets_sum_7d"].fillna(0)
    )
    merged["actual_direction"] = np.sign(
        merged["actual_future_7d_tweets"] - merged["baseline_tweets_sum_7d"].fillna(0)
    )
    merged["direction_correct"] = (
        merged["predicted_direction"] == merged["actual_direction"]
    ).astype(float)

    rows = []
    for evaluation_date, group in merged.groupby("evaluation_date"):
        rank_corr = group["predicted_future_7d_tweets"].corr(
            group["actual_future_7d_tweets"], method="spearman"
        )
        top_predicted = group.sort_values(
            "predicted_future_7d_tweets", ascending=False
        ).iloc[0]["artist"]
        top_actual = group.sort_values("actual_future_7d_tweets", ascending=False).iloc[0]["artist"]
        rows.append(
            {
                "evaluation_date": evaluation_date,
                "forecast_snapshot_date": group["snapshot_date"].max(),
                "forecast_rows": int(len(group)),
                "mae": float(group["absolute_error"].mean()),
                "rmse": float(np.sqrt(group["squared_error"].mean())),
                "spearman_rank_corr": float(rank_corr) if pd.notna(rank_corr) else np.nan,
                "directional_accuracy": float(group["direction_correct"].mean()),
                "avg_predicted_future_7d_tweets": float(
                    group["predicted_future_7d_tweets"].mean()
                ),
                "avg_actual_future_7d_tweets": float(group["actual_future_7d_tweets"].mean()),
                "top_predicted_artist": top_predicted,
                "top_actual_artist": top_actual,
            }
        )

    performance = pd.DataFrame(rows).sort_values("evaluation_date").reset_index(drop=True)
    performance["mae_7d_avg"] = performance["mae"].rolling(7, min_periods=1).mean()
    performance["rmse_7d_avg"] = performance["rmse"].rolling(7, min_periods=1).mean()
    performance["directional_accuracy_7d_avg"] = performance["directional_accuracy"].rolling(
        7, min_periods=1
    ).mean()
    performance["spearman_rank_corr_7d_avg"] = performance["spearman_rank_corr"].rolling(
        7, min_periods=1
    ).mean()
    performance["prior_week_mae_avg"] = performance["mae"].shift(1).rolling(7, min_periods=1).mean()
    performance["prior_week_rmse_avg"] = performance["rmse"].shift(1).rolling(7, min_periods=1).mean()
    performance["mae_change_vs_prior_week_pct"] = (
        (performance["prior_week_mae_avg"] - performance["mae"])
        / performance["prior_week_mae_avg"].replace(0, np.nan)
    ) * 100
    performance["rmse_change_vs_prior_week_pct"] = (
        (performance["prior_week_rmse_avg"] - performance["rmse"])
        / performance["prior_week_rmse_avg"].replace(0, np.nan)
    ) * 100
    return performance


def build_model_drift_daily(
    performance_daily: pd.DataFrame,
    daily_artist_buzz: pd.DataFrame,
    sentiment_history: pd.DataFrame,
    mae_alert_ratio: float = 0.15,
    tweet_shift_alert_pct: float = 25.0,
    sentiment_shift_alert: float = 0.20,
) -> pd.DataFrame:
    if performance_daily.empty or daily_artist_buzz.empty:
        return pd.DataFrame()

    performance = performance_daily.copy()
    performance["forecast_snapshot_date"] = (
        pd.to_datetime(performance["forecast_snapshot_date"], errors="coerce", utc=True)
        .dt.tz_convert(None)
        .dt.normalize()
    )

    daily = daily_artist_buzz.copy()
    daily["date"] = (
        pd.to_datetime(daily["date"], errors="coerce", utc=True)
        .dt.tz_convert(None)
        .dt.normalize()
    )
    daily_agg = (
        daily.groupby("date")
        .agg(
            mean_tweet_count=("tweet_count", "mean"),
            total_tweet_count=("tweet_count", "sum"),
            mean_sentiment=("avg_sentiment", "mean"),
        )
        .sort_index()
    )
    daily_agg["mean_tweet_count_7d_avg"] = daily_agg["mean_tweet_count"].rolling(
        7, min_periods=1
    ).mean()
    daily_agg["mean_sentiment_7d_avg"] = daily_agg["mean_sentiment"].rolling(
        7, min_periods=1
    ).mean()
    daily_agg["tweet_count_shift_pct"] = _safe_pct_change(
        daily_agg["mean_tweet_count"], daily_agg["mean_tweet_count_7d_avg"]
    )

    sentiment = sentiment_history.copy()
    if not sentiment.empty:
        sentiment["parsed_date"] = (
            pd.to_datetime(sentiment["date"], errors="coerce", utc=True)
            .dt.tz_convert(None)
            .dt.normalize()
        )
        label_share = (
            sentiment.dropna(subset=["parsed_date"])
            .groupby(["parsed_date", "sentiment_label"])
            .size()
            .unstack(fill_value=0)
            .reindex(columns=["positive", "neutral", "negative"], fill_value=0)
            .sort_index()
        )
        label_share = label_share.div(label_share.sum(axis=1), axis=0).fillna(0)
        baseline = label_share.shift(1).rolling(7, min_periods=1).mean()
        sentiment_shift = 0.5 * (label_share - baseline).abs().sum(axis=1)
        daily_agg["sentiment_distribution_shift"] = sentiment_shift.reindex(daily_agg.index)
    else:
        daily_agg["sentiment_distribution_shift"] = np.nan

    merged = performance.merge(
        daily_agg.reset_index(),
        left_on="forecast_snapshot_date",
        right_on="date",
        how="left",
    ).drop(columns=["date"])
    merged = merged.sort_values("evaluation_date").reset_index(drop=True)

    merged["mae_prior_7d_avg"] = merged["mae"].shift(1).rolling(7, min_periods=1).mean()
    merged["rmse_prior_7d_avg"] = merged["rmse"].shift(1).rolling(7, min_periods=1).mean()
    merged["model_drift_flag"] = (
        merged["mae_prior_7d_avg"].notna()
        & (merged["mae"] > merged["mae_prior_7d_avg"] * (1 + mae_alert_ratio))
    )
    merged["new_trend_flag"] = (
        merged["tweet_count_shift_pct"].abs() > tweet_shift_alert_pct
    ) | (merged["sentiment_distribution_shift"] > sentiment_shift_alert)

    alerts = []
    for _, row in merged.iterrows():
        row_alerts = []
        if bool(row["model_drift_flag"]):
            row_alerts.append("Model degrading")
        if bool(row["new_trend_flag"]):
            row_alerts.append("New trend detected")
        alerts.append(" | ".join(row_alerts) if row_alerts else "Stable")
    merged["alert_status"] = alerts
    return merged


def prepare_feature_importance_daily(feature_history: pd.DataFrame) -> pd.DataFrame:
    if feature_history.empty:
        return pd.DataFrame()

    importance = feature_history.copy()
    importance["captured_at"] = pd.to_datetime(importance["captured_at"], errors="coerce", utc=True)
    importance = importance.dropna(subset=["captured_at", "feature"])
    if importance.empty:
        return pd.DataFrame()

    importance["evaluation_date"] = importance["captured_at"].dt.tz_convert("UTC").dt.normalize()
    importance["importance_rank"] = importance.groupby("evaluation_date")[
        "importance_mean"
    ].rank(method="dense", ascending=False)
    importance = importance.sort_values(["evaluation_date", "importance_rank", "feature"])
    importance["importance_7d_avg"] = importance.groupby("feature")["importance_mean"].transform(
        lambda values: values.rolling(7, min_periods=1).mean()
    )
    importance["importance_change_vs_7d_avg"] = (
        importance["importance_mean"] - importance["importance_7d_avg"]
    )
    return importance.reset_index(drop=True)
