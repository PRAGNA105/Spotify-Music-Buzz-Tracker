"""Page 1: Trending tracks + artist leaderboard."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Move through the pages as one connected story: overview, momentum, sentiment, explanation, forecast, and action.",
)
render_page_header(
    "Trending Overview",
    "Trending Now",
    "Start with the baseline market picture: who already has attention, whether that attention is coming from streams, social buzz, or both, and where momentum is already converting into consumption.",
)

try:
    trending = load_gold_table("trending_tracks")
    artist_buzz = load_gold_table("artist_buzz")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

top_streamed = trending.sort_values("streams", ascending=False).iloc[0]
top_buzzed = artist_buzz.sort_values("tweet_count", ascending=False).iloc[0]
stream_leader_artist = trending.groupby("artist")["streams"].sum().sort_values(ascending=False).index[0]
render_narrative_summary(
    "Narrative Summary",
    [
        f"{top_streamed['track']} is the strongest single streaming asset in the current snapshot.",
        f"{top_buzzed['artist']} leads social conversation volume, which marks them as the main attention driver right now.",
        f"{stream_leader_artist} currently leads on total tracked streaming volume, so compare that artist's stream dominance with social buzz to judge whether momentum is already converting.",
    ],
)
st.success(
    f"Current takeaway: **{top_streamed['track']}** is the strongest streaming track in this snapshot, "
    f"while **{top_buzzed['artist']}** has the biggest conversation footprint with "
    f"{int(top_buzzed['tweet_count']):,} social posts."
)

# Top tracks by streams
st.subheader("Top 20 Spotify tracks by streams")
st.caption(
    "Interpretation: tracks near the top already have proven demand. If an artist appears here and also leads social buzz, "
    "that suggests both discovery and conversion are working at the same time."
)
fig = px.bar(
    trending.sort_values("streams"),
    x="streams", y="track",
    orientation="h",
    color="artist",
    title="Most streamed tracks (Spotify 2023)",
    labels={"streams": "Total streams", "track": "Track"},
)
render_chart(fig, height=460)

# Artist Twitter leaderboard
st.subheader("🐦 Artist Twitter buzz leaderboard")
st.caption(
    "Interpretation: this is conversation volume, not necessarily audience approval. High buzz can mean hype, controversy, "
    "or intense fan engagement, so it should always be read alongside sentiment."
)
col1, col2, col3, col4 = st.columns(4)
for col, (_, row) in zip([col1, col2, col3, col4], artist_buzz.iterrows()):
    col.metric(
        label=row["artist"],
        value=f"{int(row['tweet_count']):,} tweets",
        delta=f"{int(row['total_likes']):,} likes"
    )

# Tweet volume bar
st.subheader("Buzz concentration by artist")
st.caption(
    "Interpretation: if one artist dominates this chart, attention in the social conversation is concentrated. "
    "If the bars are closer together, attention is more competitive and fragmented."
)
fig2 = px.bar(
    artist_buzz.sort_values("tweet_count", ascending=False),
    x="artist", y="tweet_count",
    color="artist",
    title="Total tweets per artist",
    labels={"tweet_count": "Tweet count", "artist": "Artist"},
)
render_chart(fig2, height=420)
