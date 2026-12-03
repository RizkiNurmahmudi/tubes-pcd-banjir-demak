"""Tab ENL & Speckle: Perbandingan Equivalent Number of Looks pada skala linear."""

from __future__ import annotations

from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from src.config.constants import HOMOGENEOUS_ZONE_BOUNDS
from src.data.repository import (
    build_enl_dataframe,
    format_decimal_id,
    get_enl_for_filter,
)
from src.ui.sidebar import SidebarState


def render_tab_enl(data: dict[str, Any], state: SidebarState) -> None:
    """Merender Tab ENL & Speckle."""
    st.subheader("Equivalent Number of Looks (ENL)")

    enl_df = build_enl_dataframe(data)
    active_enl = get_enl_for_filter(data, state.speckle_filter)

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "ENL Filter Aktif",
        format_decimal_id(active_enl["enl"], 2) if active_enl else "—",
        delta=state.speckle_filter,
        delta_color="off",
    )
    c2.metric("Domain Filter", "Skala Linear", delta="I = 10^(σ_dB / 10)", delta_color="off")
    c3.metric(
        "Zona Homogen",
        "0,02° × 0,02°",
        delta=str(list(HOMOGENEOUS_ZONE_BOUNDS)),
        delta_color="off",
    )

    st.divider()

    def _highlight_active(row: pd.Series) -> list[str]:
        active_label = active_enl["label"] if active_enl else ""
        if row["Perlakuan Prapemrosesan"] == active_label:
            return ["background-color: rgba(255, 75, 75, 0.18); font-weight: 600;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        enl_df.style.apply(_highlight_active, axis=1).format(
            {"Nilai ENL": lambda v: f"{v:.2f}" if v is not None else "—"}
        ),
        width="stretch",
        hide_index=True,
    )

    valid_enl = enl_df.dropna(subset=["Nilai ENL"])
    if not valid_enl.empty:
        st.subheader("Perbandingan Nilai ENL")
        chart = (
            alt.Chart(valid_enl)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color="#FF4B4B")
            .encode(
                x=alt.X("Perlakuan Prapemrosesan:N", title="Perlakuan Filter", sort=None),
                y=alt.Y("Nilai ENL:Q", title="ENL (mean² / variance)"),
                tooltip=[
                    "Perlakuan Prapemrosesan",
                    "Ukuran Jendela",
                    alt.Tooltip("Nilai ENL:Q", format=".3f"),
                ],
            )
            .properties(height=250)
        )
        st.altair_chart(chart, width="stretch")

    st.caption(
        "Catatan: Implementasi Lee pada skrip `gee-v6` adalah filter Lee adaptif non-direksional "
        "dengan variansi speckle teoritis Sentinel-1 IW GRD σ_v² = 1 / 4,4."
    )

