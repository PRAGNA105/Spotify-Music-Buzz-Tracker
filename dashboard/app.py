"""Main Streamlit dashboard entry point."""
import streamlit as st

st.set_page_config(
    page_title="Spotify Buzz Tracker",
    page_icon="🎵",
    layout="wide",
)

st.sidebar.title("🎵 Spotify Buzz Tracker")
st.title("🎵 Spotify Music Trends + Twitter Buzz Tracker")
st.markdown(
    "Track which artists are going viral on Twitter and whether that drives Spotify streams. "
    "Predict chart toppers and analyse genre shifts over time."
)

col1, col2, col3 = st.columns(3)
col1.metric("Artists tracked", "4")
col2.metric("Total tweets analysed", "47,017")
col3.metric("Spotify tracks", "953")

st.info("Select a page from the sidebar to explore.")