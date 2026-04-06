"""Page 6: Prescriptive analytics — actionable insights."""
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
import streamlit as st
import plotly.express as px
import pandas as pd

st.title("💡 Prescriptive Analytics")

artist_buzz  = pd.read_parquet("data/delta_lake/gold/artist_buzz/data.parquet")
buzz_streams = pd.read_parquet("data/delta_lake/gold/buzz_vs_streams/data.parquet")
daily        = pd.read_parquet("data/delta_lake/gold/daily_artist_buzz/data.parquet")
audio        = pd.read_parquet("data/delta_lake/gold/audio_sentiment/data.parquet")

# Insight cards
st.subheader("🃏 Insight cards")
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

# Best day to post
st.subheader("📅 Best day to release — by tweet engagement")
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
fig = px.bar(
    day_engagement,
    x="day_of_week", y="avg_likes",
    color="avg_tweets",
    color_continuous_scale="Blues",
    title="Best day of week for Twitter engagement",
    labels={"avg_likes": "Avg likes", "day_of_week": "Day", "avg_tweets": "Avg tweets"},
)
st.plotly_chart(fig, use_container_width=True)

# Audio feature targets
st.subheader("🎯 Audio feature targets for maximum streams")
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
st.plotly_chart(fig2, use_container_width=True)