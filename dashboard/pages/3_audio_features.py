"""Page 3: Audio features radar chart + energy vs sentiment."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Every page now uses the same hero, typography, and dark panel treatment.",
)
render_page_header(
    "Sonic Profile",
    "Audio Features Analysis",
    "This page connects what the music sounds like to how audiences respond. The goal is not to claim that audio traits alone cause success, but to show whether certain sound profiles repeatedly appear beside stronger streaming performance or more favorable audience reaction.",
)

try:
    audio = load_gold_table("audio_sentiment")
    trending = load_gold_table("trending_tracks")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

top_energy_artist = (
    audio.groupby("artist")["energy_%"].mean().sort_values(ascending=False).index[0]
)
top_bpm_track = trending.sort_values("bpm", ascending=False).iloc[0]
render_narrative_summary(
    "Narrative Summary",
    [
        f"{top_energy_artist} has the highest average energy profile in the catalog shown here.",
        f"{top_bpm_track['track']} sits at the fastest tempo among the currently highlighted tracks, which helps frame how pace may relate to visibility.",
        "Use this page to compare sonic profiles, not to assume that any one audio trait causes success on its own.",
    ],
)
st.success(
    f"Current takeaway: **{top_energy_artist}** has the highest average energy profile in the catalog shown here, "
    "which is useful context when comparing audio style to audience response."
)

# Audio feature radar chart
st.subheader("Audio feature radar — compare tracks")
st.caption(
    "How to read this: larger shapes indicate stronger values on danceability, energy, and valence. "
    "Use it to compare whether the most visible tracks share a similar sonic profile or win for different reasons."
)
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
    render_chart(fig, height=500)

# Energy vs sentiment scatter
st.subheader("Does high energy = more positive tweets?")
st.caption(
    "Interpretation: this is a relationship check, not proof of causation. Artists appearing high and to the right combine "
    "more energetic music with a stronger positive response, while points elsewhere suggest that audience tone depends on more than sound alone."
)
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
    render_chart(fig2, height=430)

# Genre breakdown
st.subheader("Top tracks by BPM")
st.caption(
    "Interpretation: BPM gives a rough sense of pace and intensity. If the most visible tracks cluster at similar BPM ranges, "
    "that can hint at the tempo profile currently resonating in the market."
)
fig3 = px.bar(
    trending.sort_values("bpm", ascending=False),
    x="track", y="bpm",
    color="artist",
    title="BPM across top tracks",
    labels={"bpm": "BPM", "track": "Track"},
)
fig3.update_xaxes(tickangle=45)
render_chart(fig3, height=470)
