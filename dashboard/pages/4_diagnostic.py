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
    "The pages now share one visual language so the dashboard feels like a single product.",
)
render_page_header(
    "Why It Is Happening",
    "Diagnostic Analytics",
    "This page is about explanation. We already know who is big and who is trending. Here we ask what relationships help explain those outcomes, especially mismatch between attention, conversion, and genre structure.",
)

try:
    buzz_streams = load_gold_table("buzz_vs_streams")
    genre = load_gold_table("genre_breakdown")
    audio = load_gold_table("audio_sentiment")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

hidden_signal = buzz_streams.copy()
hidden_signal["buzz_score"] = (
    hidden_signal["tweet_count"] / hidden_signal["tweet_count"].max()
    - hidden_signal["total_streams"] / hidden_signal["total_streams"].max()
)
top_hidden = hidden_signal.sort_values("buzz_score", ascending=False).iloc[0]
top_stream_conversion = buzz_streams.sort_values("total_streams", ascending=False).iloc[0]
render_narrative_summary(
    "Narrative Summary",
    [
        f"{top_hidden['artist']} is the clearest 'buzz ahead of streams' case in this dataset, which may indicate early breakout potential.",
        f"{top_stream_conversion['artist']} currently anchors the highest total streaming scale, so that artist can be treated as the benchmark for conversion.",
        "This page is most useful for spotting mismatch: where conversation is strong but listening has not yet caught up, or where streams are strong without equally visible buzz.",
    ],
)
st.success(
    f"Current takeaway: **{top_hidden['artist']}** currently looks the most like a 'buzz ahead of streams' case, "
    "which may indicate untapped conversion potential."
)

st.subheader("Does Twitter buzz drive Spotify streams?")
st.caption(
    "How to read this: artists toward the upper-right combine high social attention and high streaming scale. "
    "Artists high on buzz but lower on streams may be early breakout candidates or cases where attention is not yet converting."
)
fig = px.scatter(
    buzz_streams,
    x="tweet_count",
    y="total_streams",
    text="artist",
    size="tweet_count",
    color="artist",
    title="Twitter tweet count vs total Spotify streams",
    labels={
        "tweet_count": "Tweet count",
        "total_streams": "Total Spotify streams",
    },
)
fig.update_traces(textposition="top center")
render_chart(fig, height=480)

st.subheader("Genre popularity by total streams")
st.caption(
    "Interpretation: this shows where the largest share of listening volume sits. It helps frame whether artist success is happening inside "
    "a dominant genre segment or in a smaller niche with less overall market share."
)
fig2 = px.pie(
    genre,
    names="genre",
    values="total_streams",
    title="Share of total streams by genre",
)
render_chart(fig2, height=430)

st.subheader("Genre characteristics - energy vs danceability")
st.caption(
    "Interpretation: this shows whether successful genres in the dataset are clustered around specific sound characteristics. "
    "It is useful for positioning, not for rigid prescription."
)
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
        "avg_dance": "Avg danceability (%)",
    },
)
fig3.update_traces(textposition="top center")
render_chart(fig3, height=440)

st.subheader("Buzz without streams - hidden gems")
st.caption(
    "Interpretation: positive values mean an artist is over-indexing on conversation relative to current streams. "
    "That does not guarantee breakout success, but it is the clearest signal here for emerging momentum."
)
if len(buzz_streams) > 0:
    hidden = hidden_signal.sort_values("buzz_score", ascending=False)
    render_table(
        hidden[["artist", "tweet_count", "total_streams", "buzz_score"]],
        height=260,
    )
