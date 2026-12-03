"""Tab Metrik K1–K9: Ringkasan konfigurasi aktif, tabel matriks, dan grafik komparasi."""

from __future__ import annotations

from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from src.data.repository import (
    K1_K9_COLUMN_NAMES,
    build_k1_k9_dataframe,
    format_decimal_id,
    get_config_metrics,
)
from src.ui.sidebar import SidebarState


def _fmt_num(val: Any, decimals: int = 3) -> str:
    if pd.isna(val) or val is None:
        return "—"
    return format_decimal_id(float(val), decimals=decimals)


def render_tab_metrics(data: dict[str, Any], state: SidebarState) -> None:
    """Merender Tab Metrik K1–K9."""
    st.subheader(f"Metrik Konfigurasi Aktif — {state.config_code}")

    active = get_config_metrics(data, state.config_code) or {}
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Precision", _fmt_num(active.get("precision"), 3))
    c2.metric("Recall", _fmt_num(active.get("recall"), 3))
    c3.metric("F1-Score", _fmt_num(active.get("f1_score"), 3))
    c4.metric("IoU", _fmt_num(active.get("iou"), 3))
    c5.metric("Luas Banjir", f"{_fmt_num(active.get('flood_area_km2'), 2)} km²")
    cc_val = active.get("connected_components")
    c6.metric(
        "Komponen",
        "—" if cc_val is None else f"{int(cc_val):,}".replace(",", "."),
    )

    st.divider()
    st.subheader("Matriks Evaluasi K1–K9")

    df = build_k1_k9_dataframe(data)

    def _highlight_active(row: pd.Series) -> list[str]:
        if row[K1_K9_COLUMN_NAMES[0]] == state.config_code:
            return ["background-color: rgba(255, 75, 75, 0.18); font-weight: 600;"] * len(row)
        return [""] * len(row)

    styled = df.style.apply(_highlight_active, axis=1).format(
        {
            K1_K9_COLUMN_NAMES[3]: lambda v: _fmt_num(v, 3),
            K1_K9_COLUMN_NAMES[4]: lambda v: _fmt_num(v, 3),
            K1_K9_COLUMN_NAMES[5]: lambda v: _fmt_num(v, 3),
            K1_K9_COLUMN_NAMES[6]: lambda v: _fmt_num(v, 3),
            K1_K9_COLUMN_NAMES[7]: lambda v: _fmt_num(v, 2),
            K1_K9_COLUMN_NAMES[8]: lambda v: (
                "—" if pd.isna(v) or v is None else f"{int(v):,}".replace(",", ".")
            ),
        }
    )

    st.dataframe(styled, width="stretch", hide_index=True)

    # Grafik perbandingan F1 & IoU jika data numerik tersedia
    plot_df = df.dropna(subset=[K1_K9_COLUMN_NAMES[5], K1_K9_COLUMN_NAMES[6]], how="all")
    if not plot_df.empty:
        melted = plot_df.melt(
            id_vars=[K1_K9_COLUMN_NAMES[0]],
            value_vars=[K1_K9_COLUMN_NAMES[5], K1_K9_COLUMN_NAMES[6]],
            var_name="Metrik",
            value_name="Skor",
        ).dropna(subset=["Skor"])

        if not melted.empty:
            st.subheader("Perbandingan F1-Score & IoU")
            chart = (
                alt.Chart(melted)
                .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
                .encode(
                    x=alt.X(f"{K1_K9_COLUMN_NAMES[0]}:N", title="Konfigurasi", sort=None),
                    y=alt.Y("Skor:Q", scale=alt.Scale(domain=[0, 1])),
                    color=alt.Color(
                        "Metrik:N",
                        scale=alt.Scale(range=["#FF4B4B", "#38BDF8"]),
                    ),
                    xOffset="Metrik:N",
                    tooltip=[K1_K9_COLUMN_NAMES[0], "Metrik", alt.Tooltip("Skor:Q", format=".3f")],
                )
                .properties(height=280)
            )
            st.altair_chart(chart, width="stretch")
    else:
        st.caption(
            "Grafik perbandingan otomatis tampil setelah metrik K1–K9 dihitung via GEE (`Hitung`)."
        )

