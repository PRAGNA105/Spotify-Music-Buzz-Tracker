"""
Main Streamlit dashboard entry point.
Streamlit auto-discovers pages in dashboard/pages/.
Run: streamlit run dashboard/app.py
"""
import streamlit as st

st.set_page_config(
    page_title="Bollywood Buzz Tracker",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("🎬 Bollywood Buzz Tracker")
st.title("🎬 Bollywood Box Office + Twitter Buzz Tracker")
st.markdown(
    "Real-time Twitter buzz correlated with box office trends. "
    "Use the sidebar to explore trending artists, sentiment, and predictions."
)
st.info("Select a page from the sidebar to get started.")