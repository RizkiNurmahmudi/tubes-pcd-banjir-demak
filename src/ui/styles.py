"""Styling minimalis dark-mode selaras dengan tema native Streamlit."""

from __future__ import annotations

import streamlit as st


def inject_global_styles() -> None:
    """Menyuntikkan penyesuaian CSS ringan agar layout tetap bersih dan minimalis."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 5rem;
            padding-bottom: 2.5rem;
        }
        div[data-testid="stProgress"] {
            margin-top: 1.25rem;
            margin-bottom: 1.25rem;
        }
        .loading-card {
            margin-top: 1rem;
            margin-bottom: 1.25rem;
            padding: 1.25rem 1.5rem;
            background: rgba(255, 75, 75, 0.05);
            border: 1px solid rgba(255, 75, 75, 0.25);
            border-radius: 12px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.75rem;
            font-weight: 700;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.82rem;
            opacity: 0.78;
        }
        .config-pill {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background-color: rgba(255, 75, 75, 0.14);
            color: #FF6B6B;
            border: 1px solid rgba(255, 75, 75, 0.35);
            margin-bottom: 0.5rem;
        }
        .meta-line {
            font-size: 0.82rem;
            color: #94A3B8;
            margin-top: -0.35rem;
            margin-bottom: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
