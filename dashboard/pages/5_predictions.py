"""Page 5: Predictive analytics — chart rank predictor."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

st.title("🔮 Predictive Analytics")

buzz_streams = pd.read_parquet("data/delta_lake/gold/buzz_vs_streams/data.parquet")
daily        = pd.read_parquet("data/delta_lake/gold/daily_artist_buzz/data.parquet")
audio        = pd.read_parquet("data/delta_lake/gold/audio_sentiment/data.parquet")

# Artists to watch — tweet velocity
st.subheader("📈 Artists to watch — tweet velocity")
daily["date"] = pd.to_datetime(daily["date"].astype(str))
recent = daily[daily["date"] >= daily["date"].max() - pd.Timedelta(days=30)]
velocity = (recent.groupby("artist")
    .agg(avg_daily_tweets=("tweet_count", "mean"),
         total_likes=("total_likes", "sum"))
    .reset_index()
    .sort_values("avg_daily_tweets", ascending=False))
fig = px.bar(
    velocity,
    x="artist", y="avg_daily_tweets",
    color="artist",
    title="Average daily tweets (last 30 days) — higher = more momentum",
    labels={"avg_daily_tweets": "Avg tweets/day", "artist": "Artist"},
)
st.plotly_chart(fig, use_container_width=True)

# Simple stream predictor
st.subheader("🎯 Stream count predictor")
st.markdown("Predict Spotify streams from audio features using linear regression.")
model_data = audio.dropna(subset=["streams", "energy_%", "danceability_%", "valence_%"])
if len(model_data) > 10:
    X = model_data[["energy_%", "danceability_%", "valence_%", "bpm"]].fillna(0)
    y = model_data["streams"]
    model = LinearRegression().fit(X, y)
    model_data["predicted_streams"] = model.predict(X)
    fig2 = px.scatter(
        model_data,
        x="streams",
        y="predicted_streams",
        color="artist",
        hover_data=["track"],
        title="Actual vs predicted streams from audio features",
        labels={
            "streams":           "Actual streams",
            "predicted_streams": "Predicted streams",
        },
    )
    # Perfect prediction line
    max_val = model_data["streams"].max()
    fig2.add_scatter(
        x=[0, max_val], y=[0, max_val],
        mode="lines", name="Perfect prediction",
        line=dict(dash="dash", color="white")
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Feature importance
    importance = pd.DataFrame({
        "feature":   ["Energy", "Danceability", "Valence", "BPM"],
        "importance": np.abs(model.coef_),
    }).sort_values("importance", ascending=False)
    fig3 = px.bar(
        importance,
        x="feature", y="importance",
        title="Which audio features best predict streams?",
        labels={"importance": "Coefficient magnitude", "feature": "Feature"},
    )
    st.plotly_chart(fig3, use_container_width=True)