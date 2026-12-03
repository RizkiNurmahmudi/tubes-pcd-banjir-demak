"""Tab Thresholding: Nilai ambang Global Otsu dan distribusi histogram VV (dB)."""

from __future__ import annotations

from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from src.config.constants import H_BUCKET, H_MAX, H_MIN
from src.data.repository import (
    build_otsu_dataframe,
    format_decimal_id,
    get_otsu_for_filter,
)
from src.ui.sidebar import SidebarState


def render_tab_thresholding(data: dict[str, Any], state: SidebarState) -> None:
    """Merender Tab Thresholding Global Otsu."""
    st.subheader("Global Otsu Thresholding")

    active_otsu = get_otsu_for_filter(data, state.speckle_filter)
    meta = data.get("metadata", {})
    water_prop = float(meta.get("mndwi_water_proportion", 0.3338))

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Ambang Otsu Aktif",
        f"{format_decimal_id(active_otsu['threshold_db'], 2)} dB"
        if active_otsu and active_otsu.get("threshold_db") is not None
        else "—",
        delta=state.speckle_filter,
        delta_color="off",
    )
    c2.metric(
        "Proporsi Air MNDWI",
        f"{format_decimal_id(water_prop * 100.0, 2)}%",
        delta="Syarat bimodal ≥ 10% valid" if water_prop >= 0.10 else "Tidak valid",
    )
    c3.metric(
        "Resolusi Histogram",
        f"{H_BUCKET} bucket",
        delta=f"Rentang {int(H_MIN)} s.d. {int(H_MAX)} dB",
        delta_color="off",
    )

    st.divider()
    st.subheader("Kestabilan Ambang Antar Kondisi Filter")

    otsu_df = build_otsu_dataframe(data)

    def _highlight_filter(row: pd.Series) -> list[str]:
        if row["Filter Speckle"] == state.speckle_filter:
            return ["background-color: rgba(255, 75, 75, 0.18); font-weight: 600;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        otsu_df.style.apply(_highlight_filter, axis=1).format(
            {"Ambang Otsu (dB)": lambda v: f"{v:.2f} dB" if v is not None else "—"}
        ),
        width="stretch",
        hide_index=True,
    )

    histograms = data.get("histograms", {})
    active_hist = histograms.get(state.speckle_filter)

    st.divider()
    st.subheader(f"Distribusi Histogram VV (dB) — {state.speckle_filter}")

    if active_hist and active_hist.get("bins") and active_hist.get("counts"):
        hist_df = pd.DataFrame(
            {
                "Backscatter (dB)": active_hist["bins"],
                "Jumlah Piksel": active_hist["counts"],
            }
        )
        bars = (
            alt.Chart(hist_df)
            .mark_bar(color="#38BDF8", opacity=0.78)
            .encode(
                x=alt.X("Backscatter (dB):Q", scale=alt.Scale(domain=[H_MIN, H_MAX])),
                y=alt.Y("Jumlah Piksel:Q"),
                tooltip=[
                    alt.Tooltip("Backscatter (dB):Q", format=".2f"),
                    alt.Tooltip("Jumlah Piksel:Q", format=",.0f"),
                ],
            )
            .properties(height=280)
        )
        layers = [bars]
        if active_otsu and active_otsu.get("threshold_db") is not None:
            th_df = pd.DataFrame(
                {"threshold": [float(active_otsu["threshold_db"])]}
            )
            rule = (
                alt.Chart(th_df)
                .mark_rule(color="#FF4B4B", strokeDash=[6, 4], strokeWidth=2)
                .encode(x="threshold:Q")
            )
            layers.append(rule)

        st.altair_chart(alt.layer(*layers), width="stretch")
    else:
        st.caption(
            "Histogram lengkap 350 bucket (-30 s.d. 5 dB) diambil langsung dari Google Earth Engine. "
            "Klik **Hitung** di sidebar setelah terhubung ke GEE untuk menampilkan kurva distribusi bimodal."
        )

