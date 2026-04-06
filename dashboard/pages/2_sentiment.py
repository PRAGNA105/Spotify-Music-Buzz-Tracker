"""Page 2: Sentiment analysis per artist."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.title("Sentiment Analysis")

artist_buzz = pd.read_parquet("data/delta_lake/gold/artist_buzz/data.parquet")
daily       = pd.read_parquet("data/delta_lake/gold/daily_artist_buzz/data.parquet")

# Sentiment breakdown per artist
st.subheader("Sentiment breakdown per artist")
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
st.plotly_chart(fig, use_container_width=True)

# Daily sentiment timeline
st.subheader("Tweet volume over time")
artist = st.selectbox("Select artist", sorted(daily["artist"].unique()))
fdf = daily[daily["artist"] == artist].copy()
fdf["date"] = pd.to_datetime(fdf["date"].astype(str))
fdf = fdf.sort_values("date")
fig2 = px.line(
    fdf, x="date", y="tweet_count",
    title=f"Daily tweet volume — {artist}",
    labels={"tweet_count": "Tweets", "date": "Date"},
)
st.plotly_chart(fig2, use_container_width=True)

# Avg sentiment score per artist
st.subheader("Average sentiment score per artist")
fig3 = px.bar(
    artist_buzz.sort_values("avg_sentiment", ascending=False),
    x="artist", y="avg_sentiment",
    color="artist",
    title="Average sentiment score (higher = more positive)",
    labels={"avg_sentiment": "Avg sentiment score", "artist": "Artist"},
)
st.plotly_chart(fig3, use_container_width=True)

# Metrics row
st.subheader("Overall numbers")
col1, col2, col3 = st.columns(3)
col1.metric("Total positive tweets", f"{int(artist_buzz['positive_count'].sum()):,}")
col2.metric("Total neutral tweets",  f"{int(artist_buzz['neutral_count'].sum()):,}")
col3.metric("Total negative tweets", f"{int(artist_buzz['negative_count'].sum()):,}")