"""Page 2: Sentiment analysis per artist."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd
from dashboard.components.data_loader import PipelineNotRunError, load_dataset, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "A consistent dark command-center theme is applied across every page for faster scanning.",
)
render_page_header(
    "Audience Tone",
    "Sentiment Analysis",
    "This page answers a different question from raw buzz: is the conversation healthy, neutral, or risky? Volume tells us whether people are talking. Sentiment tells us whether that attention is likely to help the artist, simply keep them visible, or signal backlash that needs monitoring.",
)

try:
    artist_buzz = load_gold_table("artist_buzz")
    daily = load_gold_table("daily_artist_buzz")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

try:
    live_df = load_dataset("bronze/live_buzz")
except PipelineNotRunError:
    live_df = None

try:
    live_scored_df = load_dataset("silver/live_buzz_sentiment")
except PipelineNotRunError:
    live_scored_df = None

if live_df is not None:
    total_live = len(live_df)
    scored_live = 0 if live_scored_df is None else live_scored_df["id"].nunique()
    pending_live = max(total_live - scored_live, 0)
    if pending_live > 0:
        st.caption(f"⚠️ Pending sentiment backfill: {pending_live} live records")
    elif total_live > 0:
        st.caption(f"✅ Live sentiment backfill complete: {scored_live} records enriched")

most_positive_artist = artist_buzz.sort_values("avg_sentiment", ascending=False).iloc[0]
most_negative_artist = artist_buzz.sort_values("negative_count", ascending=False).iloc[0]
overall_positive = int(artist_buzz["positive_count"].sum())
overall_negative = int(artist_buzz["negative_count"].sum())
render_narrative_summary(
    "Narrative Summary",
    [
        f"{most_positive_artist['artist']} has the strongest average audience approval in the monitored conversation.",
        f"{most_negative_artist['artist']} has the largest negative-sentiment footprint, so their buzz should be interpreted more carefully.",
        f"The dataset currently contains {overall_positive:,} positive posts versus {overall_negative:,} negative posts, which gives a quick sense of whether the conversation is broadly supportive or more polarized.",
    ],
)
st.success(
    f"Current takeaway: **{most_positive_artist['artist']}** has the most favorable average sentiment, "
    f"while **{most_negative_artist['artist']}** shows the largest negative-sentiment footprint and may need closer review."
)

# Sentiment breakdown per artist
st.subheader("Sentiment breakdown per artist")
st.caption(
    "How to read this: a large green section suggests broad approval, gray implies mixed or informational chatter, "
    "and red indicates criticism, controversy, or dissatisfaction."
)
sentiment_df = artist_buzz[["artist", "positive_count", "neutral_count", "negative_count"]].melt(
    id_vars="artist", var_name="sentiment", value_name="count"
)
sentiment_df["sentiment"] = sentiment_df["sentiment"].str.replace("_count", "")
fig = px.bar(
    sentiment_df,
    x="artist", y="count",
    color="sentiment",
    color_discrete_map={
        "positive": "#2ecc71",
        "neutral":  "#95a5a6",
        "negative": "#e74c3c",
    },
    barmode="stack",
    title="Positive / Neutral / Negative tweets per artist",
    labels={"count": "Tweet count", "artist": "Artist"},
)
render_chart(fig, height=430)

# Daily sentiment timeline
st.subheader("Tweet volume over time")
st.caption(
    "How to read this: spikes usually correspond to releases, news, performances, viral clips, or controversy. "
    "The key question is whether spikes are sustained and whether they coincide with positive sentiment."
)
artist = st.selectbox("Select artist", sorted(daily["artist"].unique()))
fdf = daily[daily["artist"] == artist].copy()
fdf["date"] = pd.to_datetime(fdf["date"].astype(str))
fdf = fdf.sort_values("date")
fig2 = px.line(
    fdf, x="date", y="tweet_count",
    title=f"Daily tweet volume — {artist}",
    labels={"tweet_count": "Tweets", "date": "Date"},
)
render_chart(fig2, height=420)

# Avg sentiment score per artist
st.subheader("Average sentiment score per artist")
st.caption(
    "Interpretation: this summarizes tone into one number. Higher values suggest stronger overall audience approval, "
    "but averages can hide sudden negative events, so use this with the stacked sentiment chart above."
)
fig3 = px.bar(
    artist_buzz.sort_values("avg_sentiment", ascending=False),
    x="artist", y="avg_sentiment",
    color="artist",
    title="Average sentiment score (higher = more positive)",
    labels={"avg_sentiment": "Avg sentiment score", "artist": "Artist"},
)
render_chart(fig3, height=420)

# Metrics row
st.subheader("Overall numbers")
st.caption(
    "These totals give the sentiment mix for the whole dataset and help answer whether the monitored music conversation "
    "is mostly supportive, mostly neutral, or meaningfully polarized."
)
col1, col2, col3 = st.columns(3)
col1.metric("Total positive tweets", f"{int(artist_buzz['positive_count'].sum()):,}")
col2.metric("Total neutral tweets",  f"{int(artist_buzz['neutral_count'].sum()):,}")
col3.metric("Total negative tweets", f"{int(artist_buzz['negative_count'].sum()):,}")
