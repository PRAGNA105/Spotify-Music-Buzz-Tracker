"""Page 6: Prescriptive analytics — actionable insights."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd
from dashboard.components.data_loader import PipelineNotRunError, load_gold_table
from dashboard.components.narrative import render_narrative_summary
from dashboard.components.theme import apply_dashboard_theme, render_chart, render_page_header

st.title("💡 Prescriptive Analytics")
st.markdown(
    """
    This page translates the analysis into action. The question is:
    **if you were managing releases, promotion, or artist monitoring, what would you do next?**

    These recommendations are not universal rules. They are practical signals derived from the patterns seen in this dataset.
    """
)
apply_dashboard_theme(
    "Spotify Buzz Tracker",
    "The action page now shares the same cinematic shell as the rest of the dashboard.",
)
render_page_header(
    "What To Do Next",
    "Prescriptive Analytics",
    "This page translates the analysis into action. If you were managing releases, promotion, or artist monitoring, this is where the patterns become next steps instead of just charts.",
)

try:
    artist_buzz = load_gold_table("artist_buzz")
    buzz_streams = load_gold_table("buzz_vs_streams")
    daily = load_gold_table("daily_artist_buzz")
    audio = load_gold_table("audio_sentiment")
except PipelineNotRunError as e:
    st.error(str(e))
    st.stop()

# Insight cards
st.subheader("🃏 Insight cards")
st.caption(
    "Interpretation: these cards summarize the most useful directional signals in one place so a stakeholder can quickly identify "
    "who has love, who has controversy, who has pure attention, and who generates engagement."
)
col1, col2 = st.columns(2)

most_positive = artist_buzz.sort_values("avg_sentiment", ascending=False).iloc[0]
col1.success(f"✅ **Most loved artist**: {most_positive['artist']} "
             f"(avg sentiment: {most_positive['avg_sentiment']:.2f})")

most_buzz = artist_buzz.sort_values("tweet_count", ascending=False).iloc[0]
col2.info(f"🔥 **Highest buzz**: {most_buzz['artist']} "
          f"({int(most_buzz['tweet_count']):,} tweets)")

most_controversy = artist_buzz.sort_values("negative_count", ascending=False).iloc[0]
col1.error(f"⚠️ **Most controversy**: {most_controversy['artist']} "
           f"({int(most_controversy['negative_count']):,} negative tweets)")

most_engaging = artist_buzz.sort_values("total_likes", ascending=False).iloc[0]
col2.warning(f"❤️ **Most engaging**: {most_engaging['artist']} "
             f"({int(most_engaging['total_likes']):,} total likes)")
render_narrative_summary(
    "Narrative Summary",
    [
        f"{most_positive['artist']} is the strongest reputation signal on this page because they combine audience approval with visibility.",
        f"{most_engaging['artist']} shows the strongest engagement depth, which can matter even more than raw post volume for campaign response.",
        "Use the prescriptive page to turn patterns into next steps: who to monitor, when to post, and what audio tendencies appear strongest in the current dataset.",
    ],
)

# Best day to post
st.subheader("📅 Best day to release — by tweet engagement")
st.caption(
    "How to read this: stronger days suggest better conditions for visibility and reaction in this dataset. "
    "This should inform scheduling tests, not replace campaign strategy."
)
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
st.success(
    f"Current takeaway: **{best_day['day_of_week']}** appears strongest for engagement in this dataset, "
    f"with about **{best_day['avg_likes']:.0f}** average likes."
)
fig = px.bar(
    day_engagement,
    x="day_of_week", y="avg_likes",
    color="avg_tweets",
    color_continuous_scale="Blues",
    title="Best day of week for Twitter engagement",
    labels={"avg_likes": "Avg likes", "day_of_week": "Day", "avg_tweets": "Avg tweets"},
)
render_chart(fig, height=430)

# Audio feature targets
st.subheader("🎯 Audio feature targets for maximum streams")
st.caption(
    "Interpretation: this compares the average sound profile of the strongest and weakest streamed tracks. "
    "The gap is useful for creative direction discussions, but it should be treated as a pattern to test rather than a formula to copy."
)
top_tracks = audio.nlargest(10, "streams")
bottom_tracks = audio.nsmallest(10, "streams")
features = ["energy_%", "danceability_%", "valence_%", "bpm"]
comparison = pd.DataFrame({
    "feature": features,
    "top_10_avg":    [top_tracks[f].mean()    for f in features],
    "bottom_10_avg": [bottom_tracks[f].mean() for f in features],
})
fig2 = px.bar(
    comparison.melt(id_vars="feature", var_name="group", value_name="avg_value"),
    x="feature", y="avg_value",
    color="group",
    barmode="group",
    title="Audio features: top 10 vs bottom 10 streamed tracks",
    labels={"avg_value": "Average value", "feature": "Feature", "group": "Group"},
    color_discrete_map={
        "top_10_avg":    "#2ecc71",
        "bottom_10_avg": "#e74c3c",
    },
)
render_chart(fig2, height=430)
