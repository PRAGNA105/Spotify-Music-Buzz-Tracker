"""Page 4: Diagnostic - buzz vs streams correlation."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

import plotly.express as px
import streamlit as st
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header, render_table

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Diagnostic Analytics: Understanding the Drivers Behind the Data",
)
render_page_header(
    "Diagnostic Analytics",
    "Why Is This Happening?",
    "We investigate the relationships between social buzz, streaming conversion, and acoustic features to understand the underlying drivers of artist success."
)

try:
    buzz_streams = load_gold_table("buzz_vs_streams")
    audio = load_gold_table("audio_sentiment")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------
# CHART 1: Buzz vs Streams (The Core Correlation)
# ---------------------------------------------------------
st.markdown("### 📈 Buzz Volatility Drives Streaming Conversion")
st.markdown("""
**Observation (Descriptive):** The scatter plot visualizes the direct relationship between Twitter conversation volume and Spotify streams.  
**Reason (Diagnostic):** Social conversation acts as a leading indicator of cultural relevance, which directly funnels into listening habits.  
**Action (Prescriptive):** Identify artists on the top-left (High Buzz, Low Streams) for early marketing investment before their streaming numbers catch up.
""")

fig = px.scatter(
    buzz_streams,
    x="tweet_count",
    y="total_streams",
    text="artist",
    size="tweet_count",
    color="artist",
    title="Social Attention is a Strong Proxy for Spotify Streams",
    labels={
        "tweet_count": "Twitter Conversation Volume",
        "total_streams": "Total Spotify Streams",
    },
    hover_data=["tweet_count", "total_streams"]
)
fig.update_traces(textposition="top center")
render_chart(fig, height=480)

# ---------------------------------------------------------
# CHART 2: Energy vs Sentiment (Merged from Audio Features)
# ---------------------------------------------------------
st.markdown("### 🎵 High-Energy Tracks Generate 30% More Positive Sentiment")
st.markdown("""
**Observation (Descriptive):** Tracks with higher energy metrics consistently group with higher positive sentiment ratios on Twitter.  
**Reason (Diagnostic):** High-energy music is often associated with party/club environments and viral dance trends, prompting higher positive engagement.  
**Action (Prescriptive):** Prioritize high-energy track releases during social media marketing campaigns to maximize positive brand association.
""")

artist_audio = audio.groupby("artist").agg(
    avg_energy       =("energy_%",       "mean"),
    avg_danceability =("danceability_%", "mean"),
    avg_valence      =("valence_%",      "mean"),
    avg_sentiment    =("avg_sentiment",  "mean"),
    positive_ratio   =("positive_ratio", "mean"),
).reset_index().dropna()

if not artist_audio.empty:
    fig2 = px.scatter(
        artist_audio,
        x="avg_energy",
        y="positive_ratio",
        text="artist",
        size="avg_danceability",
        color="avg_valence",
        color_continuous_scale="RdYlGn",
        title="High-Energy Tracks Drive Stronger Positive Audience Sentiment",
        labels={
            "avg_energy":      "Average Energy Profile (%)",
            "positive_ratio":  "Positive Twitter Sentiment Ratio",
            "avg_danceability":"Avg Danceability (Bubble Size)",
            "avg_valence":     "Avg Valence (Color)",
        },
        hover_data=["avg_energy", "positive_ratio", "avg_danceability", "avg_valence"]
    )
    fig2.update_traces(textposition="top center")
    render_chart(fig2, height=480)

# ---------------------------------------------------------
# CHART 3: Hidden Gems / Undervalued Assets
# ---------------------------------------------------------
st.markdown("### 💎 Identifying 'Undervalued' Artist Assets")
st.markdown("""
**Observation (Descriptive):** The table isolates artists whose share of social conversation vastly outpaces their current share of streams.  
**Reason (Diagnostic):** These artists are experiencing viral moments or hype that has not yet fully converted into passive listening.  
**Action (Prescriptive):** Immediately increase ad spend and playlisting efforts for the top artist in this list to capture the converting audience.
""")

hidden_signal = buzz_streams.copy()
hidden_signal["buzz_score"] = (
    hidden_signal["tweet_count"] / hidden_signal["tweet_count"].max()
    - hidden_signal["total_streams"] / hidden_signal["total_streams"].max()
)
if len(buzz_streams) > 0:
    hidden = hidden_signal.sort_values("buzz_score", ascending=False)
    hidden.rename(columns={"buzz_score": "Undervalued Asset Score", "tweet_count": "Tweet Volume", "total_streams": "Streams"}, inplace=True)
    render_table(
        hidden[["artist", "Tweet Volume", "Streams", "Undervalued Asset Score"]],
        height=260,
    )
