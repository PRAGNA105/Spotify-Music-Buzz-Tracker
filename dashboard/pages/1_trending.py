"""Page 1: Trending tracks + artist leaderboard."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

import plotly.express as px
import streamlit as st
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Descriptive Analytics: The Current State of the Market",
)
render_page_header(
    "Descriptive Analytics",
    "Market Baseline & Attention Drivers",
    "This page answers 'What is happening right now?' by identifying which artists hold the majority of social attention and how that compares to streaming behavior."
)

try:
    trending = load_gold_table("trending_tracks")
    artist_buzz = load_gold_table("artist_buzz")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------
# CHART 1: Top Streams
# ---------------------------------------------------------
st.markdown("### 🎧 Top Streamed Assets Establish the Market Baseline")
st.markdown("""
**Observation (Descriptive):** The bar chart displays the current hierarchy of Spotify streams, highlighting the strongest performing tracks.  
**Reason (Diagnostic):** These tracks benefit from established algorithmic placement and sustained passive listening.  
**Action (Prescriptive):** Use this list as a benchmark. Artists targeting top-tier placement must meet or exceed these streaming velocity thresholds.
""")

fig = px.bar(
    trending.sort_values("streams"),
    x="streams", y="track",
    orientation="h",
    color="artist",
    title="Top 20 Spotify Tracks Highlight Market Dominance",
    labels={"streams": "Total Streams", "track": "Track Title"},
    hover_data=["streams", "bpm", "artist"]
)
render_chart(fig, height=460)

# ---------------------------------------------------------
# METRICS: Twitter Leaderboard
# ---------------------------------------------------------
st.markdown("### 🐦 Social Attention Concentration")
st.markdown("""
**Observation (Descriptive):** The metrics below show total conversation volume and engagement (likes) per artist.  
**Reason (Diagnostic):** High volume indicates active, engaged fanbases driving algorithmic trending topics on social platforms.  
**Action (Prescriptive):** Artists with high social engagement but missing from the top streamed tracks require immediate funnel optimization (e.g., direct track links in social campaigns).
""")

col1, col2, col3, col4 = st.columns(4)
for col, (_, row) in zip([col1, col2, col3, col4], artist_buzz.iterrows()):
    col.metric(
        label=row["artist"],
        value=f"{int(row['tweet_count']):,} tweets",
        delta=f"{int(row['total_likes']):,} likes"
    )

# ---------------------------------------------------------
# CHART 2: Buzz Concentration
# ---------------------------------------------------------
st.markdown("### 📊 Market Fragmentation in Social Channels")
st.markdown("""
**Observation (Descriptive):** This chart visualizes the distribution of total tweets among top artists.  
**Reason (Diagnostic):** A skewed chart indicates a monopoly on attention (hype cycle), whereas a flat chart indicates highly fragmented, competitive attention.  
**Action (Prescriptive):** If attention is monopolized by one competitor, hold off on major new releases until the hype cycle cools down.
""")

fig2 = px.bar(
    artist_buzz.sort_values("tweet_count", ascending=False),
    x="artist", y="tweet_count",
    color="artist",
    title="Social Volume is Heavily Concentrated Among Top Tier Artists",
    labels={"tweet_count": "Total Conversation Volume", "artist": "Artist"},
    hover_data=["tweet_count", "total_likes", "total_retweets"]
)
render_chart(fig2, height=420)
