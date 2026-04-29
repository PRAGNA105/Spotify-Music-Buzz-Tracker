"""Page 5: Predictive analytics — chart rank predictor."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table, load_optional_gold_table
from models.chart_predictor import forecast_next_window, load_metrics
from dashboard.components.narrative import render_narrative_summary
from config.pipeline_status import load_prediction_history
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header, render_table

st.title("🔮 Predictive Analytics")
st.markdown(
    """
    This page moves from explanation to estimation. The core question is:
    **based on historical patterns, who is likely to attract the most attention next?**

    The main forecast shown here is a temporal model that predicts each artist's next 7 days of social buzz.
    That makes this page useful for planning and monitoring, but it should be read as an early signal rather than a guarantee.
    """
)
apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Prediction, monitoring, and decision pages now sit inside the same visual system as the overview.",
)
render_page_header(
    "What Happens Next",
    "Predictive Analytics",
    "This page moves from explanation to estimation. Based on historical patterns, it asks who is likely to attract the most attention next. The main forecast predicts each artist's next 7 days of social buzz, so it should be read as an early signal rather than a guarantee.",
)

try:
    buzz_streams = load_gold_table("buzz_vs_streams")
    daily = load_gold_table("daily_artist_buzz")
    audio = load_gold_table("audio_sentiment")
    forecast_panel = load_gold_table("artist_forecast_panel")
    performance_daily = load_optional_gold_table("model_performance_daily")
    drift_daily = load_optional_gold_table("model_drift_daily")
    feature_importance_daily = load_optional_gold_table("feature_importance_daily")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# Saved temporal forecast model
st.subheader("🏆 Next 7-Day Buzz Forecast")
try:
    forecast_df = forecast_next_window()

    model_metrics = load_metrics()
    if model_metrics:
        holdout = model_metrics["holdout"]
        st.caption(
            "Saved temporal forecast model loaded. "
            f"Holdout RMSE: {holdout['rmse']:.2f}, "
            f"MAE: {holdout['mae']:.2f}, "
            f"rank MAE: {holdout['rank_mae']:.2f}. "
            "Forecasts are based on next-7-day tweet volume."
        )
    else:
        st.caption("Saved temporal forecast model loaded.")

    top_forecast = forecast_df.iloc[0]
    second_forecast = forecast_df.iloc[1] if len(forecast_df) > 1 else None
    summary_points = [
        f"{top_forecast['artist']} is projected to lead next-week buzz with about {top_forecast['predicted_future_7d_tweets']:.1f} predicted posts.",
        "This forecast is based on lagged buzz, engagement, sentiment, and artist-level music context rather than leaked current rankings.",
    ]
    if second_forecast is not None:
        summary_points.append(
            f"{second_forecast['artist']} is the next strongest forecast, which helps define the near-term competitive set instead of focusing only on the top artist."
        )
    render_narrative_summary("Narrative Summary", summary_points)
    st.success(
        f"Current takeaway: the model expects **{top_forecast['artist']}** to lead conversation over the next 7 days, "
        f"with about **{top_forecast['predicted_future_7d_tweets']:.1f}** predicted posts."
    )

    fig0 = px.bar(
        forecast_df,
        x="artist",
        y="predicted_future_7d_tweets",
        color="artist",
        title="Predicted tweet volume over the next 7 days",
        labels={
            "predicted_future_7d_tweets": "Predicted 7-day tweets",
            "artist": "Artist",
        },
    )
    render_chart(fig0, height=430)

    st.caption(
        "How to read this: higher predicted values mean stronger expected conversation volume in the next week. "
        "This forecast is best used for prioritization and monitoring, not as a precise traffic commitment."
    )

    render_table(
        forecast_df[
            [
                "artist",
                "snapshot_date",
                "forecast_start_date",
                "forecast_end_date",
                "predicted_future_7d_tweets",
                "predicted_buzz_rank",
            ]
        ],
        height=260,
    )
except FileNotFoundError:
    st.info(
        "Train the temporal forecast model with `python models/chart_predictor.py` "
        "to see next-week buzz forecasts here."
    )
except Exception as e:
    st.warning(f"Could not load saved temporal forecast model: {e}")

st.subheader("🛰️ Prediction tracking")
st.caption(
    "This view tracks how the saved forecast has changed over time and, when enough time has passed, compares those historical predictions against the realized next-7-day buzz."
)
prediction_history = load_prediction_history()
if prediction_history.empty:
    st.info("No tracked forecast snapshots yet. Start the live refresh worker to capture prediction history.")
else:
    prediction_history["captured_at"] = pd.to_datetime(
        prediction_history["captured_at"], errors="coerce", utc=True
    )
    prediction_history["snapshot_date"] = pd.to_datetime(
        prediction_history["snapshot_date"], errors="coerce"
    )
    prediction_history = prediction_history.sort_values("captured_at")

    fig_tracking = px.line(
        prediction_history,
        x="captured_at",
        y="predicted_future_7d_tweets",
        color="artist",
        markers=True,
        title="Tracked next-7-day buzz prediction by capture time",
        labels={
            "captured_at": "Forecast captured at",
            "predicted_future_7d_tweets": "Predicted next-7-day tweets",
        },
    )
    render_chart(fig_tracking, height=430)

    latest_snapshot_time = prediction_history["captured_at"].max()
    latest_snapshot = prediction_history[
        prediction_history["captured_at"] == latest_snapshot_time
    ].sort_values("predicted_buzz_rank")
    render_table(
        latest_snapshot[
            [
                "captured_at",
                "artist",
                "snapshot_date",
                "forecast_start_date",
                "forecast_end_date",
                "predicted_future_7d_tweets",
                "predicted_buzz_rank",
            ]
        ],
        height=280,
    )

    actual_tracking = forecast_panel[
        ["artist", "snapshot_date", "future_7d_tweets"]
    ].copy().rename(columns={"future_7d_tweets": "actual_future_7d_tweets"})
    actual_tracking["snapshot_date"] = pd.to_datetime(actual_tracking["snapshot_date"], errors="coerce")
    actual_tracking = actual_tracking.dropna(subset=["actual_future_7d_tweets"])
    tracked_vs_actual = prediction_history.merge(
        actual_tracking,
        on=["artist", "snapshot_date"],
        how="inner",
    )
    if not tracked_vs_actual.empty:
        tracked_vs_actual["absolute_error"] = (
            tracked_vs_actual["predicted_future_7d_tweets"]
            - tracked_vs_actual["actual_future_7d_tweets"]
        ).abs()
        fig_accuracy = px.scatter(
            tracked_vs_actual,
            x="actual_future_7d_tweets",
            y="predicted_future_7d_tweets",
            color="artist",
            hover_data=["captured_at", "snapshot_date", "absolute_error"],
            title="Tracked forecast vs realized next-7-day buzz",
            labels={
                "actual_future_7d_tweets": "Actual next-7-day tweets",
                "predicted_future_7d_tweets": "Predicted next-7-day tweets",
            },
        )
        max_val = max(
            tracked_vs_actual["actual_future_7d_tweets"].max(),
            tracked_vs_actual["predicted_future_7d_tweets"].max(),
        )
        fig_accuracy.add_scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode="lines",
            name="Perfect prediction",
            line=dict(dash="dash", color="white"),
        )
        render_chart(fig_accuracy, height=440)

        accuracy_summary = tracked_vs_actual["absolute_error"].mean()
        st.caption(
            f"Average absolute error across tracked snapshots with realized outcomes: {accuracy_summary:.2f} tweets."
        )

if performance_daily is not None and not performance_daily.empty:
    st.subheader("📏 Daily model evaluation")
    st.caption(
        "This is the formalized daily evaluation layer for the forecast system, using tracked predictions against realized next-7-day buzz."
    )
    performance_daily["evaluation_date"] = pd.to_datetime(
        performance_daily["evaluation_date"], errors="coerce"
    )
    latest_perf = performance_daily.sort_values("evaluation_date").iloc[-1]
    perf_col1, perf_col2, perf_col3, perf_col4 = st.columns(4)
    perf_col1.metric("MAE", f"{latest_perf['mae']:.2f}")
    perf_col2.metric("RMSE", f"{latest_perf['rmse']:.2f}")
    perf_col3.metric("Spearman", f"{latest_perf['spearman_rank_corr']:.2f}")
    perf_col4.metric("Directional accuracy", f"{latest_perf['directional_accuracy']:.0%}")

    if pd.notna(latest_perf.get("mae_change_vs_prior_week_pct")):
        direction = "improved" if latest_perf["mae_change_vs_prior_week_pct"] > 0 else "worsened"
        st.caption(
            f"MAE has {direction} by {abs(latest_perf['mae_change_vs_prior_week_pct']):.1f}% versus the prior 7-day average."
        )

    perf_long = performance_daily.melt(
        id_vars="evaluation_date",
        value_vars=["mae", "rmse", "directional_accuracy", "spearman_rank_corr"],
        var_name="metric",
        value_name="value",
    )
    fig_perf = px.line(
        perf_long,
        x="evaluation_date",
        y="value",
        color="metric",
        markers=True,
        title="Daily forecast evaluation metrics",
        labels={"evaluation_date": "Evaluation date", "value": "Metric value"},
    )
    render_chart(fig_perf, height=430)

if drift_daily is not None and not drift_daily.empty:
    st.subheader("🧪 Drift detection")
    st.caption(
        "This monitoring layer watches both data drift and model drift so the system can flag degrading performance or a sudden change in audience behavior."
    )
    drift_daily["evaluation_date"] = pd.to_datetime(drift_daily["evaluation_date"], errors="coerce")
    latest_drift = drift_daily.sort_values("evaluation_date").iloc[-1]
    if latest_drift["alert_status"] != "Stable":
        st.warning(f"{latest_drift['alert_status']} ⚠️")
    else:
        st.success("Stable monitoring state: no material model degradation or new trend shock detected.")

    drift_fig = px.line(
        drift_daily,
        x="evaluation_date",
        y=["mae", "mae_prior_7d_avg", "tweet_count_shift_pct", "sentiment_distribution_shift"],
        markers=True,
        title="Drift monitoring over time",
        labels={"value": "Metric value", "evaluation_date": "Evaluation date"},
    )
    render_chart(drift_fig, height=430)

    render_table(
        drift_daily[
            [
                "evaluation_date",
                "forecast_snapshot_date",
                "mae",
                "mae_prior_7d_avg",
                "tweet_count_shift_pct",
                "sentiment_distribution_shift",
                "alert_status",
            ]
        ],
        height=260,
    )

if feature_importance_daily is not None and not feature_importance_daily.empty:
    st.subheader("🧠 Feature importance over time")
    st.caption(
        "This explainability view shows which signals are driving buzz forecasts today versus earlier model retrains."
    )
    feature_importance_daily["evaluation_date"] = pd.to_datetime(
        feature_importance_daily["evaluation_date"], errors="coerce"
    )
    latest_date = feature_importance_daily["evaluation_date"].max()
    latest_importance = feature_importance_daily[
        feature_importance_daily["evaluation_date"] == latest_date
    ].sort_values("importance_rank")
    fig_importance = px.bar(
        latest_importance.head(10),
        x="importance_mean",
        y="feature",
        orientation="h",
        title="Top feature drivers in the latest evaluation window",
        labels={"importance_mean": "Permutation importance", "feature": "Feature"},
    )
    fig_importance.update_layout(yaxis={"categoryorder": "total ascending"})
    render_chart(fig_importance, height=420)

    top_features = (
        feature_importance_daily[feature_importance_daily["importance_rank"] <= 5]
        .sort_values(["evaluation_date", "importance_rank"])
    )
    fig_importance_trend = px.line(
        top_features,
        x="evaluation_date",
        y="importance_mean",
        color="feature",
        markers=True,
        title="What drives buzz today vs last week",
        labels={"evaluation_date": "Evaluation date", "importance_mean": "Permutation importance"},
    )
    render_chart(fig_importance_trend, height=430)

# Artists to watch — tweet velocity
st.subheader("📈 Artists to watch — tweet velocity")
st.caption(
    "Interpretation: this is a momentum view, not a forecast. It summarizes recent average daily chatter to show who is already accelerating."
)
daily["date"] = pd.to_datetime(daily["date"].astype(str))
recent = daily[daily["date"] >= daily["date"].max() - pd.Timedelta(days=30)]
velocity = (recent.groupby("artist")
    .agg(avg_daily_tweets=("tweet_count", "mean"),
         total_likes=("total_likes", "sum"))
    .reset_index()
    .sort_values("avg_daily_tweets", ascending=False))
fig = px.bar(
    velocity,
    x="artist", y="avg_daily_tweets",
    color="artist",
    title="Average daily tweets (last 30 days) — higher = more momentum",
    labels={"avg_daily_tweets": "Avg tweets/day", "artist": "Artist"},
)
render_chart(fig, height=420)

# Simple stream predictor
st.subheader("🎯 Stream count predictor")
st.markdown("Predict Spotify streams from audio features using linear regression.")
st.caption(
    "Interpretation: this is an explanatory sandbox rather than the main production model. "
    "It helps show whether simple audio traits line up with stream counts, but it should not be treated as a full market forecast."
)
model_data = audio.dropna(subset=["streams", "energy_%", "danceability_%", "valence_%"]).copy()
if len(model_data) > 10:
    X = model_data[["energy_%", "danceability_%", "valence_%", "bpm"]].fillna(0)
    y = model_data["streams"]
    model = LinearRegression().fit(X, y)
    model_data["predicted_streams"] = model.predict(X)
    fig2 = px.scatter(
        model_data,
        x="streams",
        y="predicted_streams",
        color="artist",
        hover_data=["track"],
        title="Actual vs predicted streams from audio features",
        labels={
            "streams":           "Actual streams",
            "predicted_streams": "Predicted streams",
        },
    )
    # Perfect prediction line
    max_val = model_data["streams"].max()
    fig2.add_scatter(
        x=[0, max_val], y=[0, max_val],
        mode="lines", name="Perfect prediction",
        line=dict(dash="dash", color="white")
    )
    render_chart(fig2, height=430)

    # Feature importance
    importance = pd.DataFrame({
        "feature":   ["Energy", "Danceability", "Valence", "BPM"],
        "importance": np.abs(model.coef_),
    }).sort_values("importance", ascending=False)
    top_feature = importance.iloc[0]["feature"]
    st.info(
        f"In this simple regression, **{top_feature}** has the largest coefficient magnitude, "
        "so it is the strongest linear signal among the audio features included here."
    )
    fig3 = px.bar(
        importance,
        x="feature", y="importance",
        title="Which audio features best predict streams?",
        labels={"importance": "Coefficient magnitude", "feature": "Feature"},
    )
    render_chart(fig3, height=400)
