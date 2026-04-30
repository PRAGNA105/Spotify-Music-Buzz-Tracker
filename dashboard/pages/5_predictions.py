"""Page 5: Predictive analytics — chart rank predictor."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header
from models.chart_predictor import forecast_next_window

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Predictive Analytics: Forecasting the Attention Economy",
)
render_page_header(
    "Predictive Analytics",
    "What Will Happen Next?",
    "We transition from diagnostic explanation to forward-looking estimation. By modeling historical buzz, engagement, and semantic context, we forecast which artists are primed to dominate social conversation over the coming week."
)

try:
    daily = load_gold_table("daily_artist_buzz")
    forecast_panel = load_gold_table("artist_forecast_panel")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------
# CHART 1: Next 7-Day Buzz Forecast
# ---------------------------------------------------------
st.markdown("### 🔮 The 7-Day Social Attention Forecast")
st.markdown("""
**Observation (Descriptive):** The predictive model outputs the exact volume of social posts each artist is forecasted to accumulate over the next 7 days.  
**Reason (Diagnostic):** Predictions are powered by recent momentum, historical lag features, and semantic tone rather than generic popularity.  
**Action (Prescriptive):** Proactively allocate community managers and targeted digital ad spend to the artist projected to have the highest volume.
""")

try:
    forecast_df = forecast_next_window()
    fig0 = px.bar(
        forecast_df,
        x="artist",
        y="predicted_future_7d_tweets",
        color="artist",
        title="Projected Next-Week Brand Engagement Volumes",
        labels={
            "predicted_future_7d_tweets": "Forecasted 7-Day Tweet Volume",
            "artist": "Artist",
        },
        hover_data=["predicted_buzz_rank"]
    )
    render_chart(fig0, height=430)
except Exception as e:
    st.error(f"Error rendering forecast: {e}")
    st.info("Train the temporal forecast model to view predictions.")

# ---------------------------------------------------------
# CHART 2: Velocity / Momentum
# ---------------------------------------------------------
st.markdown("### 🚀 Real-Time Acceleration (30-Day Velocity)")
st.markdown("""
**Observation (Descriptive):** This chart isolates average daily chatter over the trailing 30 days to measure recent acceleration.  
**Reason (Diagnostic):** Artists with surging 30-day velocity are currently in an active hype cycle, likely triggered by a recent release or viral catalyst.  
**Action (Prescriptive):** If 30-day velocity is exceptionally high but the 7-day predicted forecast (above) is low, the hype cycle is dying—pivot ad spend away from this artist immediately.
""")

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
    title="30-Day Conversation Velocity Identifies Immediate Surges",
    labels={"avg_daily_tweets": "Avg Daily Tweets (Trailing 30d)", "artist": "Artist"},
    hover_data=["total_likes"]
)
render_chart(fig, height=420)
