"""Page 2: Sentiment analysis per artist."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.components.data_loader import PipelineNotRunError, load_dataset, load_gold_table
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Understanding the Tone of the Conversation",
)
render_page_header(
    "Audience Tone",
    "Sentiment Diagnostics",
    "Volume tells us people are talking; sentiment tells us if that attention is helpful or harmful. We break down the semantic tone of the social conversation here."
)

try:
    artist_buzz = load_gold_table("artist_buzz")
    daily = load_gold_table("daily_artist_buzz")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------
# CHART 1: Sentiment Polarization
# ---------------------------------------------------------
st.markdown("### 🎭 Sentiment Polarization by Artist")
st.markdown("""
**Observation (Descriptive):** The stacked bar chart breaks down total tweet volume into positive, neutral, and negative semantic categories.  
**Reason (Diagnostic):** High conversation volume does not guarantee positive sentiment; certain artists may drive massive engagement through controversy rather than musical approval.  
**Action (Prescriptive):** Artists with high negative footprints require immediate PR triage and should be excluded from brand-safe playlisting campaigns until sentiment recovers.
""")

sentiment_df = artist_buzz[["artist", "positive_count", "neutral_count", "negative_count"]].copy()
sentiment_df = sentiment_df.melt(id_vars="artist", var_name="sentiment", value_name="count")
sentiment_df["sentiment"] = sentiment_df["sentiment"].str.replace("_count", "").str.title()

fig = px.bar(
    sentiment_df,
    x="artist", y="count",
    color="sentiment",
    color_discrete_map={
        "Positive": "#2ecc71",
        "Neutral":  "#95a5a6",
        "Negative": "#e74c3c",
    },
    barmode="stack",
    title="Brand Risk: Identifying High-Controversy Engagement",
    labels={"count": "Tweet Volume", "artist": "Artist", "sentiment": "Tone"},
    hover_data=["count"]
)
render_chart(fig, height=430)

# ---------------------------------------------------------
# CHART 2: Daily Sentiment Timeline
# ---------------------------------------------------------
st.markdown("### 📉 Viral Spikes vs Sustained Interest")
st.markdown("""
**Observation (Descriptive):** This time-series graph tracks daily social volume for specific artists, revealing sharp viral spikes.  
**Reason (Diagnostic):** Social spikes typically map to external events (album drops, scandals). Rapid drop-offs indicate poor retention of audience attention.  
**Action (Prescriptive):** Time marketing pushes to coincide with the upward curve of a viral spike, and reduce ad spend when the curve flattens.
""")

artist = st.selectbox("Select Artist to Drill Down", sorted(daily["artist"].unique()))
fdf = daily[daily["artist"] == artist].copy()
fdf["date"] = pd.to_datetime(fdf["date"].astype(str))
fdf = fdf.sort_values("date")

fig2 = px.line(
    fdf, x="date", y="tweet_count",
    title=f"Tweet Volume Momentum: {artist}",
    labels={"tweet_count": "Daily Tweets", "date": "Date"},
    hover_data=["tweet_count"]
)
fig2.add_scatter(x=fdf["date"], y=fdf["tweet_count"], mode="markers", showlegend=False, marker=dict(color="#53d8fb"))
render_chart(fig2, height=420)

# ---------------------------------------------------------
# METRICS: Broad Dataset Health
# ---------------------------------------------------------
st.markdown("### 🌐 Macro Sentiment Health")
st.markdown("""
**Observation (Descriptive):** Overall tallies of semantic labels across the entire tracked catalog.  
**Reason (Diagnostic):** Establishes the baseline mood of the platform. A heavily negative macro baseline implies a toxic social environment.  
**Action (Prescriptive):** If macro sentiment is heavily negative, shift advertising spend away from Twitter to more supportive platforms like TikTok.
""")

col1, col2, col3 = st.columns(3)
col1.metric("Total Positive Interactions", f"{int(artist_buzz['positive_count'].sum()):,}")
col2.metric("Total Neutral Interactions",  f"{int(artist_buzz['neutral_count'].sum()):,}")
col3.metric("Total Negative Interactions", f"{int(artist_buzz['negative_count'].sum()):,}")
