"""Page 4: Diagnostic — buzz vs streams correlation."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd

st.title("🔍 Diagnostic Analytics")

buzz_streams = pd.read_parquet("data/delta_lake/gold/buzz_vs_streams/data.parquet")
genre        = pd.read_parquet("data/delta_lake/gold/genre_breakdown/data.parquet")
audio        = pd.read_parquet("data/delta_lake/gold/audio_sentiment/data.parquet")

# Twitter buzz vs Spotify streams
st.subheader("Does Twitter buzz drive Spotify streams?")
fig = px.scatter(
    buzz_streams,
    x="tweet_count",
    y="total_streams",
    text="artist",
    size="tweet_count",
    color="artist",
    title="Twitter tweet count vs total Spotify streams",
    labels={
        "tweet_count":    "Tweet count",
        "total_streams":  "Total Spotify streams",
    },
)
fig.update_traces(textposition="top center")
st.plotly_chart(fig, use_container_width=True)

# Genre breakdown
st.subheader("Genre popularity by total streams")
fig2 = px.pie(
    genre,
    names="genre",
    values="total_streams",
    title="Share of total streams by genre",
)
st.plotly_chart(fig2, use_container_width=True)

# Genre audio features
st.subheader("Genre characteristics — energy vs danceability")
fig3 = px.scatter(
    genre,
    x="avg_energy",
    y="avg_dance",
    text="genre",
    size="total_streams",
    color="genre",
    title="Energy vs danceability by genre (bubble size = streams)",
    labels={
        "avg_energy": "Avg energy (%)",
        "avg_dance":  "Avg danceability (%)",
    },
)
fig3.update_traces(textposition="top center")
st.plotly_chart(fig3, use_container_width=True)

# Buzz without streams
st.subheader("🚨 Buzz without streams — hidden gems")
if len(buzz_streams) > 0:
    buzz_streams["buzz_score"] = (
        buzz_streams["tweet_count"] / buzz_streams["tweet_count"].max()
        - buzz_streams["total_streams"] / buzz_streams["total_streams"].max()
    )
    hidden = buzz_streams.sort_values("buzz_score", ascending=False)
    st.dataframe(
        hidden[["artist", "tweet_count", "total_streams", "buzz_score"]],
        use_container_width=True
    )