"""Shared dashboard theming helpers."""
from __future__ import annotations

import plotly.io as pio
import streamlit as st

CHART_COLORWAY = [
    "#ff4d6d",
    "#53d8fb",
    "#ffb86b",
    "#71e6a2",
    "#c7a4ff",
    "#f87171",
    "#94a3b8",
]


def apply_dashboard_theme(sidebar_title: str, sidebar_caption: str) -> None:
    """Apply a consistent cinematic theme across dashboard pages."""
    pio.templates.default = "plotly_dark"

    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Rajdhani:wght@500;700&display=swap');

        :root {
            --bg-main: #070b14;
            --bg-panel: rgba(13, 17, 28, 0.88);
            --bg-panel-soft: rgba(18, 24, 39, 0.76);
            --line: rgba(255, 255, 255, 0.08);
            --line-strong: rgba(255, 95, 109, 0.35);
            --text-main: #f8f8fb;
            --text-soft: #a8b0c2;
            --accent: #ff4d6d;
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
            padding-top: 1.2rem;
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

        h1, h2, h3, .stMarkdown, label, p, li, .stCaption {
            color: var(--text-main);
            font-family: 'Space Grotesk', sans-serif;
        }

        h2, h3 {
            font-family: 'Rajdhani', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.12rem;
        }

        .hero-shell {
            background:
                linear-gradient(120deg, rgba(255, 77, 109, 0.16), rgba(83, 216, 251, 0.10)),
                rgba(11, 15, 25, 0.92);
            border: 1px solid var(--line);
            border-radius: 24px;
            padding: 1.2rem 1.35rem;
            margin-bottom: 1rem;
            box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
        }

        .eyebrow {
            font-family: 'Rajdhani', sans-serif;
            letter-spacing: 0.2rem;
            text-transform: uppercase;
            color: var(--accent-blue);
            font-size: 0.8rem;
            margin-bottom: 0.4rem;
        }

        .hero-title {
            font-family: 'Rajdhani', sans-serif;
            font-size: 2.5rem;
            line-height: 0.98;
            font-weight: 700;
            margin: 0;
            color: #ffffff;
        }

        .hero-subtitle {
            color: var(--text-soft);
            font-size: 0.98rem;
            line-height: 1.65;
            max-width: 980px;
            margin-top: 0.85rem;
            margin-bottom: 0;
        }

        .section-title {
            font-family: 'Rajdhani', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.14rem;
            font-size: 1.15rem;
            color: #ffffff;
            margin: 0;
        }

        .section-copy {
            color: var(--text-soft);
            font-size: 0.94rem;
            margin-top: 0.15rem;
            margin-bottom: 0.95rem;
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

        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        .stMultiSelect div[data-baseweb="tag"] {
            background: rgba(16, 22, 35, 0.95);
            border-color: var(--line);
            color: var(--text-main);
        }

        .stDataFrame, div[data-testid="stTable"] {
            border: 1px solid var(--line);
            border-radius: 8px;
            overflow: hidden;
            background: rgba(11, 15, 25, 0.88);
        }

        .stDataFrame [role="grid"],
        .stDataFrame div {
            color: var(--text-main);
            border-color: rgba(255,255,255,0.08) !important;
        }

        .stPlotlyChart {
            background: rgba(11, 15, 25, 0.84);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 0.75rem;
            margin-bottom: 1.1rem;
        }

        .stPlotlyChart > div {
            border-radius: 6px;
            overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.title(sidebar_title)
    st.sidebar.caption(sidebar_caption)


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a shared dashboard hero header."""
    st.markdown(
        f"""
        <div class="hero-shell">
            <div class="eyebrow">{eyebrow}</div>
            <h1 class="hero-title">{title}</h1>
            <p class="hero-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str) -> None:
    """Render a styled section heading."""
    st.markdown(
        f"""
        <div class="section-title">{title}</div>
        <div class="section-copy">{subtitle}</div>
        """,
        unsafe_allow_html=True,
    )


def style_chart(fig, height: int = 430):
    """Apply the shared dark chart treatment."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=42, r=26, t=58, b=42),
        colorway=CHART_COLORWAY,
        font=dict(family="Space Grotesk", color="#dce3f4", size=13),
        title=dict(
            font=dict(family="Rajdhani", color="#ffffff", size=20),
            x=0.01,
            xanchor="left",
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            bordercolor="rgba(255,255,255,0.08)",
            font=dict(color="#dce3f4"),
            title=dict(font=dict(color="#a8b0c2")),
        ),
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="rgba(255,255,255,0.12)",
            font=dict(color="#f8f8fb", family="Space Grotesk"),
        ),
    )
    fig.update_xaxes(
        gridcolor="rgba(255,255,255,0.08)",
        zerolinecolor="rgba(255,255,255,0.16)",
        linecolor="rgba(255,255,255,0.12)",
        tickfont=dict(color="#a8b0c2"),
        title_font=dict(color="#cdd6f4"),
    )
    fig.update_yaxes(
        gridcolor="rgba(255,255,255,0.08)",
        zerolinecolor="rgba(255,255,255,0.16)",
        linecolor="rgba(255,255,255,0.12)",
        tickfont=dict(color="#a8b0c2"),
        title_font=dict(color="#cdd6f4"),
    )
    fig.update_polars(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(gridcolor="rgba(255,255,255,0.12)", tickfont=dict(color="#a8b0c2")),
        angularaxis=dict(gridcolor="rgba(255,255,255,0.10)", tickfont=dict(color="#dce3f4")),
    )
    return fig


def render_chart(fig, height: int = 430) -> None:
    """Render a Plotly chart using the shared dashboard UI."""
    st.plotly_chart(style_chart(fig, height=height), use_container_width=True, theme=None)


def render_table(data, height: int | None = None) -> None:
    """Render a dataframe with consistent width and dark surrounding chrome."""
    st.dataframe(data, use_container_width=True, height=height, hide_index=True)
