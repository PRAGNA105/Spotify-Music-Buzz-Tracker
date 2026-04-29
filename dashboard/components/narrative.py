"""Reusable narrative summary helpers for dashboard pages."""
from __future__ import annotations

import streamlit as st


def render_narrative_summary(title: str, points: list[str]) -> None:
    """Render a compact summary box with plain-language takeaways."""
    clean_points = [point.strip() for point in points if point and point.strip()]
    if not clean_points:
        return

    bullet_html = "".join(f"<li>{point}</li>" for point in clean_points)
    st.markdown(
        f"""
        <div style="
            background: rgba(12, 17, 28, 0.82);
            border: 1px solid rgba(255, 95, 109, 0.35);
            border-radius: 18px;
            padding: 1rem 1.1rem;
            margin: 0.5rem 0 1rem 0;
        ">
            <div style="
                font-family: 'Rajdhani', sans-serif;
                text-transform: uppercase;
                letter-spacing: 0.12rem;
                color: #ffffff;
                font-size: 1rem;
                margin-bottom: 0.45rem;
            ">{title}</div>
            <ul style="margin: 0; padding-left: 1.2rem; color: #a8b0c2; line-height: 1.65;">
                {bullet_html}
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
