"""Page 6: Prescriptive analytics — actionable insights."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "Prescriptive Analytics: From Insights to Actions",
)
render_page_header(
    "Prescriptive Analytics",
    "What Should We Do?",
    "This page bridges the gap between analytics and strategy. If you are managing an artist's campaign or allocating promotional spend, these prescriptive signals translate the data into concrete operational next steps."
)

try:
    artist_buzz = load_gold_table("artist_buzz")
    daily = load_gold_table("daily_artist_buzz")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------
# CARDS: PR Triage & Action Items
# ---------------------------------------------------------
st.markdown("### 📋 Campaign Triage Roster")
st.markdown("""
**Observation (Descriptive):** The cards below instantly identify the extreme outliers across positive sentiment, negative controversy, and total engagement.  
**Reason (Diagnostic):** Quick identification of the strongest signals allows the operational team to act immediately before deeper analysis is completed.  
**Action (Prescriptive):** Use the 'Most Loved' artist to lead brand-safe partnerships. Quarantine the 'Most Controversy' artist from ad campaigns until sentiment recovers.
""")

col1, col2 = st.columns(2)
most_positive = artist_buzz.sort_values("avg_sentiment", ascending=False).iloc[0]
col1.success(f"✅ **Brand Safe Leader**: {most_positive['artist']} "
             f"(Avg Sentiment Score: {most_positive['avg_sentiment']:.2f})")

most_buzz = artist_buzz.sort_values("tweet_count", ascending=False).iloc[0]
col2.info(f"🔥 **Hype Cycle Leader**: {most_buzz['artist']} "
          f"({int(most_buzz['tweet_count']):,} Total Tweets)")

most_controversy = artist_buzz.sort_values("negative_count", ascending=False).iloc[0]
col1.error(f"⚠️ **PR Risk (Quarantine)**: {most_controversy['artist']} "
           f"({int(most_controversy['negative_count']):,} Negative Tweets)")

most_engaging = artist_buzz.sort_values("total_likes", ascending=False).iloc[0]
col2.warning(f"❤️ **Highest ROI Potential**: {most_engaging['artist']} "
             f"({int(most_engaging['total_likes']):,} Total Likes)")

# ---------------------------------------------------------
# CHART 1: Optimal Release Scheduling
# ---------------------------------------------------------
st.markdown("### 📅 Scheduling Strategy: Tweet Engagement by Day")
st.markdown("""
**Observation (Descriptive):** The bar chart aggregates total likes and tweets across the days of the week, identifying peak engagement windows.  
**Reason (Diagnostic):** Social platforms exhibit clear daily traffic patterns; releasing content during low-traffic windows artificially suppresses viral potential.  
**Action (Prescriptive):** Schedule major track releases or promotional announcements specifically on the day with the highest average likes to maximize algorithmic distribution.
""")

daily["date"] = pd.to_datetime(daily["date"].astype(str))
daily["day_of_week"] = daily["date"].dt.day_name()
day_engagement = (daily.groupby("day_of_week")
    .agg(avg_tweets=("tweet_count", "mean"),
         avg_likes=("total_likes",  "mean"))
    .reset_index())
day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
day_engagement["day_of_week"] = pd.Categorical(
    day_engagement["day_of_week"], categories=day_order, ordered=True
)
day_engagement = day_engagement.sort_values("day_of_week")
best_day = day_engagement.sort_values("avg_likes", ascending=False).iloc[0]

fig = px.bar(
    day_engagement,
    x="day_of_week", y="avg_likes",
    color="avg_tweets",
    color_continuous_scale="Blues",
    title=f"Optimize Scheduling: {best_day['day_of_week']} Generates Highest Average Engagement",
    labels={"avg_likes": "Average Likes", "day_of_week": "Day of Release", "avg_tweets": "Average Tweets (Color)"},
    hover_data=["avg_tweets"]
)
render_chart(fig, height=430)
