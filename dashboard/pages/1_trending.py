"""Page 1: Trending tracks + artist leaderboard."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd

st.title("Trending Now")

trending = pd.read_parquet("data/delta_lake/gold/trending_tracks/data.parquet")
artist_buzz = pd.read_parquet("data/delta_lake/gold/artist_buzz/data.parquet")

# Top tracks by streams
st.subheader("Top 20 Spotify tracks by streams")
fig = px.bar(
    trending.sort_values("streams"),
    x="streams", y="track",
    orientation="h",
    color="artist",
    title="Most streamed tracks (Spotify 2023)",
    labels={"streams": "Total streams", "track": "Track"},
)
st.plotly_chart(fig, use_container_width=True)

# Artist Twitter leaderboard
st.subheader("🐦 Artist Twitter buzz leaderboard")
col1, col2, col3, col4 = st.columns(4)
for col, (_, row) in zip([col1, col2, col3, col4], artist_buzz.iterrows()):
    col.metric(
        label=row["artist"],
        value=f"{int(row['tweet_count']):,} tweets",
        delta=f"{int(row['total_likes']):,} likes"
    )

# Tweet volume bar
fig2 = px.bar(
    artist_buzz.sort_values("tweet_count", ascending=False),
    x="artist", y="tweet_count",
    color="artist",
    title="Total tweets per artist",
    labels={"tweet_count": "Tweet count", "artist": "Artist"},
)
st.plotly_chart(fig2, use_container_width=True)