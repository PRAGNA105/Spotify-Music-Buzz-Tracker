"""Page 1: Top 10 trending artists by tweet volume in the last 24 hours."""
import streamlit as st
import plotly.express as px
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from dashboard.components.data_loader import load_gold_table

st.title("Trending Right Now!")

df = load_gold_table("trending_now")

if df is not None and not df.empty:
    fig = px.bar(
        df.sort_values("tweet_volume_24h"),
        x="tweet_volume_24h",
        y="artist",
        orientation="h",
        color="tweet_volume_24h",
        color_continuous_scale="Oranges",
        labels={"tweet_volume_24h": "Tweet Volume (24h)", "artist": "Artist"},
        title="Top 10 Artists by Twitter Buzz (last 24h)",
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("No data yet — run the ingestion and processing pipeline first.")