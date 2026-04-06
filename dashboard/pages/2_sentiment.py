"""Page 2: Sentiment analysis across all tweets."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd

st.title("Sentiment Analysis")

# Load data
tweets    = pd.read_parquet("data/delta_lake/silver/tweets/data.parquet")
sentiment = pd.read_parquet("data/delta_lake/silver/sentiment/data.parquet")
df        = tweets.merge(sentiment, on="id", how="left")

# Overall sentiment pie chart
st.subheader("Overall sentiment breakdown")
counts = df["sentiment_label"].value_counts().reset_index()
counts.columns = ["sentiment", "count"]
fig = px.pie(
    counts,
    names="sentiment",
    values="count",
    color="sentiment",
    color_discrete_map={
        "positive": "#2ecc71",
        "neutral":  "#95a5a6",
        "negative": "#e74c3c",
    },
    title="Sentiment distribution across all Kabir Singh tweets"
)
st.plotly_chart(fig, use_container_width=True)

# Top 20 most active tweeters and their sentiment
st.subheader("Top 20 most active users — sentiment breakdown")
top_users = df["artist"].value_counts().head(20).index
top_df = df[df["artist"].isin(top_users)]
user_sentiment = (top_df.groupby(["artist", "sentiment_label"])
                         .size()
                         .reset_index(name="count"))
fig2 = px.bar(
    user_sentiment,
    x="artist",
    y="count",
    color="sentiment_label",
    color_discrete_map={
        "positive": "#2ecc71",
        "neutral":  "#95a5a6",
        "negative": "#e74c3c",
    },
    title="Sentiment breakdown for top 20 most active users",
    labels={"count": "Tweet count", "artist": "User", "sentiment_label": "Sentiment"},
    barmode="stack",
)
fig2.update_xaxes(tickangle=45)
st.plotly_chart(fig2, use_container_width=True)

# Sentiment score distribution
st.subheader("Sentiment confidence score distribution")
fig3 = px.histogram(
    df,
    x="sentiment_score",
    color="sentiment_label",
    color_discrete_map={
        "positive": "#2ecc71",
        "neutral":  "#95a5a6",
        "negative": "#e74c3c",
    },
    nbins=50,
    title="How confident is the model in its predictions?",
    labels={"sentiment_score": "Confidence score", "sentiment_label": "Sentiment"},
)
st.plotly_chart(fig3, use_container_width=True)

# Metrics
col1, col2, col3 = st.columns(3)
col1.metric("Positive tweets", int((df["sentiment_label"] == "positive").sum()))
col2.metric("Neutral tweets",  int((df["sentiment_label"] == "neutral").sum()))
col3.metric("Negative tweets", int((df["sentiment_label"] == "negative").sum()))