"""Page 3: Audio features radar chart + energy vs sentiment."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.title("Audio Features Analysis")

audio = pd.read_parquet("data/delta_lake/gold/audio_sentiment/data.parquet")
trending = pd.read_parquet("data/delta_lake/gold/trending_tracks/data.parquet")

# Audio feature radar chart
st.subheader("Audio feature radar — compare tracks")
tracks = st.multiselect(
    "Select tracks to compare",
    options=trending["track"].tolist(),
    default=trending["track"].head(3).tolist(),
)
if tracks:
    selected = trending[trending["track"].isin(tracks)]
    features = ["danceability_%", "energy_%", "valence_%"]
    fig = go.Figure()
    for _, row in selected.iterrows():
        fig.add_trace(go.Scatterpolar(
            r=[row["danceability_%"], row["energy_%"], row["valence_%"],
               row["danceability_%"]],
            theta=["Danceability", "Energy", "Valence", "Danceability"],
            fill="toself",
            name=row["track"][:30],
        ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        title="Audio feature radar chart",
    )
    st.plotly_chart(fig, use_container_width=True)

# Energy vs sentiment scatter
st.subheader("Does high energy = more positive tweets?")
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
        title="Average track energy vs positive tweet ratio",
        labels={
            "avg_energy":      "Avg energy (%)",
            "positive_ratio":  "Positive tweet ratio",
            "avg_danceability":"Avg danceability",
            "avg_valence":     "Avg valence",
        },
    )
    fig2.update_traces(textposition="top center")
    st.plotly_chart(fig2, use_container_width=True)

# Genre breakdown
st.subheader("Top tracks by BPM")
fig3 = px.bar(
    trending.sort_values("bpm", ascending=False),
    x="track", y="bpm",
    color="artist",
    title="BPM across top tracks",
    labels={"bpm": "BPM", "track": "Track"},
)
fig3.update_xaxes(tickangle=45)
st.plotly_chart(fig3, use_container_width=True)