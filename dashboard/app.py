"""Main Streamlit dashboard entry point."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config.pipeline_status import load_prediction_history, read_pipeline_status
from dashboard.components.data_loader import (
    PipelineNotRunError,
    load_gold_table,
    load_optional_gold_table,
)

st.set_page_config(
    page_title="Spotify Buzz Tracker",
    page_icon="🎵",
    layout="wide",
)


def inject_styles() -> None:
    """Apply a cinematic dark theme to the overview page."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Rajdhani:wght@500;700&display=swap');

        :root {
            --bg-main: #070b14;
            --bg-panel: rgba(13, 17, 28, 0.86);
            --bg-panel-soft: rgba(18, 24, 39, 0.72);
            --line: rgba(255, 255, 255, 0.08);
            --line-strong: rgba(255, 95, 109, 0.35);
            --text-main: #f8f8fb;
            --text-soft: #a8b0c2;
            --text-dim: #70788b;
            --accent: #ff4d6d;
            --accent-soft: #ff8fa3;
            --accent-blue: #53d8fb;
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(83, 216, 251, 0.16), transparent 28%),
                radial-gradient(circle at top right, rgba(255, 77, 109, 0.18), transparent 32%),
                linear-gradient(135deg, #060910 0%, #0b1020 48%, #080a12 100%);
            color: var(--text-main);
            font-family: 'Space Grotesk', sans-serif;
        }

        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
            max-width: 1500px;
        }

        [data-testid="stHeader"] {
            background: rgba(7, 11, 20, 0.92);
            border-bottom: 1px solid var(--line);
        }

        [data-testid="stToolbar"] {
            visibility: hidden;
            height: 0;
            position: fixed;
        }

        [data-testid="stDecoration"] {
            display: none;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0d1424 0%, #090d17 100%);
            border-right: 1px solid var(--line);
        }

        [data-testid="stSidebar"] * {
            color: var(--text-main);
            font-family: 'Space Grotesk', sans-serif;
        }

        .hero-shell {
            background:
                linear-gradient(120deg, rgba(255, 77, 109, 0.16), rgba(83, 216, 251, 0.10)),
                rgba(11, 15, 25, 0.92);
            border: 1px solid var(--line);
            border-radius: 24px;
            padding: 1.35rem 1.5rem 1.4rem 1.5rem;
            box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
            position: relative;
            overflow: hidden;
        }

        .hero-shell::after {
            content: "";
            position: absolute;
            inset: auto -10% -40% auto;
            width: 260px;
            height: 260px;
            background: radial-gradient(circle, rgba(255, 77, 109, 0.26), transparent 65%);
            filter: blur(4px);
        }

        .eyebrow {
            font-family: 'Rajdhani', sans-serif;
            letter-spacing: 0.22rem;
            text-transform: uppercase;
            color: var(--accent-blue);
            font-size: 0.82rem;
            margin-bottom: 0.45rem;
        }

        .hero-title {
            font-family: 'Rajdhani', sans-serif;
            font-size: 3rem;
            line-height: 0.94;
            font-weight: 700;
            margin: 0;
            color: #ffffff;
        }

        .hero-title .accent {
            color: var(--accent);
            text-shadow: 0 0 18px rgba(255, 77, 109, 0.28);
        }

        .hero-copy {
            color: var(--text-soft);
            font-size: 1rem;
            line-height: 1.65;
            max-width: 900px;
            margin-top: 0.85rem;
            margin-bottom: 0;
        }

        .section-title {
            font-family: 'Rajdhani', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.14rem;
            font-size: 1.28rem;
            margin: 0 0 0.25rem 0;
            color: #ffffff;
        }

        .section-copy {
            color: var(--text-soft);
            font-size: 0.95rem;
            margin: 0 0 1rem 0;
        }

        .metric-card {
            background: var(--bg-panel);
            border: 1px solid var(--line);
            border-radius: 20px;
            padding: 1rem 1rem 0.9rem 1rem;
            min-height: 132px;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.03);
        }

        .metric-label {
            color: var(--text-soft);
            text-transform: uppercase;
            letter-spacing: 0.12rem;
            font-size: 0.75rem;
            margin-bottom: 0.65rem;
        }

        .metric-value {
            color: #ffffff;
            font-family: 'Rajdhani', sans-serif;
            font-size: 2.1rem;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 0.45rem;
        }

        .metric-note {
            color: var(--accent-soft);
            font-size: 0.88rem;
            line-height: 1.35;
        }

        .panel-card {
            background: var(--bg-panel-soft);
            border: 1px solid var(--line);
            border-radius: 22px;
            padding: 1rem 1rem 0.4rem 1rem;
            margin-bottom: 1rem;
            box-shadow: 0 16px 40px rgba(0, 0, 0, 0.18);
        }

        .panel-heading {
            font-family: 'Rajdhani', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.12rem;
            font-size: 1.02rem;
            color: #ffffff;
            margin-bottom: 0.2rem;
        }

        .panel-subheading {
            color: var(--text-soft);
            font-size: 0.9rem;
            line-height: 1.45;
            margin-bottom: 0.8rem;
        }

        div[data-testid="stMetric"] {
            background: var(--bg-panel);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 0.85rem 1rem;
        }

        div[data-testid="stMetricLabel"] {
            color: var(--text-soft);
        }

        div[data-testid="stMetricLabel"] p {
            color: var(--text-soft) !important;
            font-size: 0.82rem;
            letter-spacing: 0.05rem;
            text-transform: uppercase;
        }

        div[data-testid="stMetricValue"] {
            color: var(--text-main);
        }

        div[data-testid="stMetricValue"] > div {
            color: var(--text-main) !important;
            font-family: 'Rajdhani', sans-serif;
            font-weight: 700;
        }

        div[data-testid="stMetricDelta"] {
            color: var(--accent-blue);
        }

        div[data-testid="stMetricDelta"] * {
            color: var(--accent-blue) !important;
        }

        .stAlert {
            background: rgba(12, 17, 28, 0.82);
            border: 1px solid var(--line-strong);
            color: var(--text-main);
            border-radius: 16px;
        }

        .stPlotlyChart > div {
            border-radius: 16px;
            overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_big_number(value: float) -> str:
    """Format large values for compact dashboard cards."""
    if pd.isna(value):
        return "0"
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:.0f}"


def render_metric_card(label: str, value: str, note: str) -> None:
    """Render a custom stat card."""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_panel_header(title: str, subtitle: str) -> None:
    """Render a panel heading with supporting text."""
    st.markdown(
        f"""
        <div class="panel-heading">{title}</div>
        <div class="panel-subheading">{subtitle}</div>
        """,
        unsafe_allow_html=True,
    )


inject_styles()

st.sidebar.title("🎵 Spotify Buzz Tracker")
st.sidebar.caption("A multi-panel overview of streaming momentum, social volume, sentiment, and forecast readiness.")

status = read_pipeline_status()
history = load_prediction_history()
drift_daily = load_optional_gold_table("model_drift_daily")

try:
    trending = load_gold_table("trending_tracks")
    artist_buzz = load_gold_table("artist_buzz")
    daily_artist_buzz = load_gold_table("daily_artist_buzz")
    genre_breakdown = load_gold_table("genre_breakdown")
    buzz_vs_streams = load_gold_table("buzz_vs_streams")
except PipelineNotRunError as exc:
    st.error(str(exc))
    st.stop()

top_track = trending.sort_values("streams", ascending=False).iloc[0]
top_buzz_artist = artist_buzz.sort_values("tweet_count", ascending=False).iloc[0]
top_sentiment_artist = artist_buzz.sort_values("avg_sentiment", ascending=False).iloc[0]
overview_artist_count = artist_buzz["artist"].nunique()
overview_track_count = trending["track"].nunique()
overview_streams = trending["streams"].sum()
overview_tweets = artist_buzz["tweet_count"].sum()

st.markdown(
    f"""
    <div class="hero-shell">
        <div class="eyebrow">Overview Command Center</div>
        <h1 class="hero-title"><span class="accent">Spotify</span> Music Buzz Tracker</h1>
        <p class="hero-copy">
            A cinematic overview of which artists own attention, which tracks already convert that attention into streams,
            and where sentiment is creating either tailwinds or risk. Use this page as the quick-read briefing before
            diving into the deeper story pages in the sidebar.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

metric_cols = st.columns(4)
with metric_cols[0]:
    render_metric_card(
        "Artists Tracked",
        str(overview_artist_count),
        f"{format_big_number(overview_tweets)} total social mentions in the current gold snapshot",
    )
with metric_cols[1]:
    render_metric_card(
        "Tracks In View",
        str(overview_track_count),
        f"{format_big_number(overview_streams)} cumulative Spotify streams across the tracked catalog",
    )
with metric_cols[2]:
    render_metric_card(
        "Top Buzz Leader",
        top_buzz_artist["artist"],
        f"{int(top_buzz_artist['tweet_count']):,} tweets with avg sentiment {top_buzz_artist['avg_sentiment']:.2f}",
    )
with metric_cols[3]:
    render_metric_card(
        "Top Streaming Asset",
        top_track["track"],
        f"{format_big_number(top_track['streams'])} streams by {top_track['artist']}",
    )

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

section_left, section_right = st.columns([2.2, 1.2])
with section_left:
    st.markdown('<div class="section-title">Market Snapshot</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-copy">Read the main battlefield first: where streaming scale, artist conversation, and genre gravity are clustering right now.</div>',
        unsafe_allow_html=True,
    )
with section_right:
    st.markdown('<div class="section-title">Current Story</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="section-copy">{top_buzz_artist["artist"]} owns the loudest social footprint, while {top_track["track"]} remains the strongest single conversion asset in the catalog.</div>',
        unsafe_allow_html=True,
    )

plotly_theme = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#f8f8fb", family="Space Grotesk"),
)

artist_bar = px.bar(
    artist_buzz.sort_values("tweet_count", ascending=True),
    x="tweet_count",
    y="artist",
    orientation="h",
    color="avg_sentiment",
    color_continuous_scale=["#7a1f2b", "#ff4d6d", "#53d8fb"],
    labels={"tweet_count": "Tweet count", "artist": "Artist", "avg_sentiment": "Sentiment"},
)
artist_bar.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    coloraxis_showscale=False,
    xaxis_title=None,
    yaxis_title=None,
)

streams_scatter = px.scatter(
    buzz_vs_streams,
    x="tweet_count",
    y="total_streams",
    size="track_count",
    color="avg_sentiment",
    hover_name="artist",
    color_continuous_scale=["#53d8fb", "#ff4d6d"],
    labels={
        "tweet_count": "Social buzz",
        "total_streams": "Spotify streams",
        "track_count": "Tracks tracked",
        "avg_sentiment": "Sentiment",
    },
)
streams_scatter.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    coloraxis_colorbar=dict(title="Sentiment"),
)
streams_scatter.update_traces(marker=dict(line=dict(width=1, color="rgba(255,255,255,0.2)")))

genre_chart = px.bar(
    genre_breakdown.sort_values("total_streams", ascending=True),
    x="total_streams",
    y="genre",
    orientation="h",
    color="avg_energy",
    color_continuous_scale=["#1a7f9c", "#53d8fb", "#ff4d6d"],
    labels={"total_streams": "Total streams", "genre": "Genre", "avg_energy": "Avg energy"},
)
genre_chart.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    coloraxis_showscale=False,
    xaxis_title=None,
    yaxis_title=None,
)

tweet_mix = go.Figure(
    data=[
        go.Pie(
            labels=artist_buzz["artist"],
            values=artist_buzz["tweet_count"],
            hole=0.62,
            marker=dict(colors=["#ff4d6d", "#ff7b89", "#53d8fb", "#cdd6f4"]),
            textinfo="label+percent",
        )
    ]
)
tweet_mix.update_layout(**plotly_theme, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)

timeline = px.line(
    daily_artist_buzz.sort_values("date"),
    x="date",
    y="tweet_count",
    color="artist",
    labels={"date": "Date", "tweet_count": "Tweet count", "artist": "Artist"},
    color_discrete_sequence=["#ff4d6d", "#53d8fb", "#ff9f68", "#b694ff"],
)
timeline.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    legend_title_text="Artist",
)

top_tracks = trending.sort_values("streams", ascending=False).head(8).copy()
top_tracks["track_label"] = top_tracks["track"].str.slice(0, 26)
track_chart = px.bar(
    top_tracks.sort_values("streams", ascending=True),
    x="streams",
    y="track_label",
    orientation="h",
    color="artist",
    labels={"streams": "Streams", "track_label": "Track", "artist": "Artist"},
    color_discrete_sequence=["#ff4d6d", "#53d8fb", "#ff9f68", "#b694ff", "#91f2c3"],
)
track_chart.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis_title=None,
    yaxis_title=None,
)

sentiment_rank = artist_buzz.copy()
sentiment_rank["positive_share"] = sentiment_rank["positive_count"] / sentiment_rank["tweet_count"]
sentiment_chart = px.bar(
    sentiment_rank.sort_values("positive_share", ascending=True),
    x="positive_share",
    y="artist",
    orientation="h",
    color="positive_share",
    color_continuous_scale=["#7a1f2b", "#ff4d6d", "#53d8fb"],
    labels={"positive_share": "Positive share", "artist": "Artist"},
)
sentiment_chart.update_layout(
    **plotly_theme,
    margin=dict(l=10, r=10, t=10, b=10),
    coloraxis_showscale=False,
    xaxis_tickformat=".0%",
    xaxis_title=None,
    yaxis_title=None,
)

left_col, right_col = st.columns([1.25, 1])

with left_col:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Artist Buzz Leaderboard",
        "Conversation volume ranked by artist, with color intensity reflecting sentiment strength rather than raw hype alone.",
    )
    st.plotly_chart(artist_bar, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Buzz Timeline",
        "A long-range time view that helps separate consistent fandom from isolated spikes or campaign-driven bursts.",
    )
    st.plotly_chart(timeline, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Genre Gravity",
        "Which genres hold the most stream share in this snapshot, with color weighted by average track energy.",
    )
    st.plotly_chart(genre_chart, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

with right_col:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Buzz Vs Streams",
        "Artists in the upper-right are converting social attention into catalog-scale streaming presence most effectively.",
    )
    st.plotly_chart(streams_scatter, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Share Of Conversation",
        "A fast split of how concentrated the social conversation is across the artists currently in view.",
    )
    st.plotly_chart(tweet_mix, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Top Streaming Tracks",
        "The strongest existing demand signals across the tracked catalog, useful for comparing awareness with conversion.",
    )
    st.plotly_chart(track_chart, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    render_panel_header(
        "Positive Sentiment Rank",
        "A cleaner quality check on attention: who is winning approval, not just visibility.",
    )
    st.plotly_chart(sentiment_chart, width="stretch", theme=None)
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown('<div class="section-title">Operational Readiness</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-copy">The dashboard story is stronger when the pipeline heartbeat, gold refreshes, and model monitors are healthy.</div>',
    unsafe_allow_html=True,
)

ops_cols = st.columns(4)
worker_status = status.get("worker_status", "not_started").replace("_", " ").title()
ops_cols[0].metric("Worker State", worker_status)
ops_cols[1].metric("Bronze Batches", int(status.get("latest_bronze_file_count", 0)))
ops_cols[2].metric("Last Sentiment Rows", int(status.get("last_sentiment_rows", 0)))
ops_cols[3].metric("Forecast Snapshots", f"{len(history):,}")

last_gold = pd.to_datetime(status.get("last_gold_refresh_at"), errors="coerce", utc=True)
last_model = pd.to_datetime(status.get("last_model_retrain_at"), errors="coerce", utc=True)
status_lines = []
if pd.notna(last_gold):
    status_lines.append(f"Gold refreshed `{last_gold.strftime('%Y-%m-%d %H:%M UTC')}`")
if pd.notna(last_model):
    status_lines.append(f"Model retrained `{last_model.strftime('%Y-%m-%d %H:%M UTC')}`")
if status.get("last_error"):
    status_lines.append(f"Latest worker error `{status['last_error']}`")
if not status_lines:
    status_lines.append("No live worker heartbeat detected yet. Start `python scripts/live_gold_refresh.py` or the Docker stack.")
st.info(" | ".join(status_lines))

if drift_daily is not None and not drift_daily.empty:
    latest_drift = drift_daily.sort_values("evaluation_date").iloc[-1]
    if latest_drift["alert_status"] != "Stable":
        st.warning(latest_drift["alert_status"])
    else:
        st.success(
            f"Strongest sentiment belongs to {top_sentiment_artist['artist']} at {top_sentiment_artist['avg_sentiment']:.2f}. "
            "The latest model drift snapshot is stable."
        )
