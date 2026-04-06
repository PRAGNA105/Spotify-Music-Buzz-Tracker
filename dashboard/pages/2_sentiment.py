"""Page 2: Sentiment trend over time per artist."""
import streamlit as st
import plotly.express as px
from dashboard.components.data_loader import load_gold_table

st.title("Sentiment Analysis")

df = load_gold_table("artist_daily_buzz")

if df is not None and not df.empty:
    artist = st.selectbox("Select artist", sorted(df["artist"].unique()))
    fdf = df[df["artist"] == artist].sort_values("date")

    fig = px.line(
        fdf,
        x="date",
        y="avg_sentiment",
        title=f"Sentiment trend: {artist}",
        labels={"avg_sentiment": "Average Sentiment Score", "date": "Date"},
    )
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    col1.metric("Positive tweets", int(fdf["positive_count"].sum()))
    col2.metric("Negative tweets", int(fdf["negative_count"].sum()))
else:
    st.warning("Run the pipeline first.")