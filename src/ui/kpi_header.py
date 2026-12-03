"""Header utama minimalis: judul ROI, 5 metrik KPI native, dan baris metadata."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.config.constants import APP_TITLE, ROI_BOUNDS
from src.data.repository import (
    format_decimal_id,
    get_config_metrics,
    get_enl_for_filter,
    get_otsu_for_filter,
)
from src.ui.sidebar import SidebarState


def render_kpi_header(data: dict[str, Any], state: SidebarState) -> None:
    """Merender judul, 5 metrik utama, dan baris ringkasan akuisisi."""
    st.title(APP_TITLE)

    meta = data.get("metadata", {})
    enl_info = get_enl_for_filter(data, state.speckle_filter)
    otsu_info = get_otsu_for_filter(data, state.speckle_filter)
    active_row = get_config_metrics(data, state.config_code) or {}

    roi_km2 = meta.get("roi_area_km2", 190.0)
    water_prop = float(meta.get("mndwi_water_proportion", 0.3338))
    enl_val = enl_info["enl"] if enl_info else None
    otsu_val = otsu_info["threshold_db"] if otsu_info else None
    active_f1 = active_row.get("f1_score")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        f1_delta = (
            f"F1: {format_decimal_id(active_f1, 3)}"
            if active_f1 is not None
            else "F1: —"
        )
        st.metric(
            label="Konfigurasi Aktif",
            value=state.config_code,
            delta=f1_delta,
            delta_color="off",
        )

    with col2:
        st.metric(
            label="Luas ROI",
            value=f"{format_decimal_id(roi_km2, 1)} km²",
        )

    with col3:
        st.metric(
            label="Proporsi Air MNDWI",
            value=f"{format_decimal_id(water_prop * 100.0, 1)}%",
            delta="Bimodal valid" if water_prop >= 0.10 else "Di bawah 10%",
            delta_color="normal" if water_prop >= 0.10 else "inverse",
        )

    with col4:
        st.metric(
            label="Nilai ENL",
            value=format_decimal_id(enl_val, 2),
        )

    with col5:
        st.metric(
            label="Ambang Otsu",
            value=(
                f"{format_decimal_id(otsu_val, 2)} dB"
                if otsu_val is not None
                else "—"
            ),
        )

    s1_date = meta.get("s1_flood_date", "2024-03-15")
    s2_date = meta.get("s2_reference_date", "2024-03-23")
    bbox = meta.get("roi_bbox", list(ROI_BOUNDS))
    mode_label = "Live GEE" if data.get("source") == "live_gee" else "Cache Lokal"

    st.markdown(
        f'<div class="meta-line">'
        f"S1 VV: {s1_date} &nbsp;·&nbsp; S2 MNDWI: {s2_date} &nbsp;·&nbsp; "
        f"ROI: {bbox} &nbsp;·&nbsp; Sumber: {mode_label}"
        f"</div>",
        unsafe_allow_html=True,
    )
