"""Tab Peta: Visualisasi peta interaktif Folium/Leaflet dengan overlay tile GEE."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.config.constants import MAP_LAYER_SPECS
from src.ui.map_view import render_folium_map
from src.ui.sidebar import SidebarState

_LAYER_KEYS: tuple[str, ...] = tuple(MAP_LAYER_SPECS.keys())


def _with_sar_background(layer_key: str, include_sar: bool) -> list[str]:
    """Menyisipkan citra SAR grayscale di bawah layer mask banjir seperti di GEE Browser."""
    if not include_sar or layer_key in {"s1_raw", "s1_median", "s1_lee"}:
        return [layer_key]
    sar_bg = "s1_raw" if layer_key in {"K1", "K2", "K3"} else "s1_lee"
    return [sar_bg, layer_key]


def render_tab_map(data: dict[str, Any], state: SidebarState) -> None:
    """Merender Tab Peta bergaya minimalis dengan mode tunggal dan komparasi berdampingan."""
    st.subheader("Peta")

    ctrl_col1, ctrl_col2 = st.columns([1, 1])
    with ctrl_col1:
        compare_mode = st.toggle(
            "Bandingkan berdampingan",
            value=True,
            key="toggle_compare_maps",
            help="Aktifkan untuk membandingkan dua layer GEE secara berdampingan.",
        )
    with ctrl_col2:
        include_sar_bg = st.toggle(
            "Sertakan latar citra SAR (dB)",
            value=True,
            key="toggle_sar_bg",
            help="Menampilkan citra radar abu-abu di bawah mask banjir agar identik dengan GEE Browser.",
        )

    has_live_tiles = bool(data.get("tile_urls"))
    if not has_live_tiles:
        st.caption(
            "Menampilkan batas ROI dan zona homogen ENL. Jalankan **Hitung** di sidebar "
            "setelah terhubung ke GEE untuk memuat overlay raster Sentinel-1, MNDWI, dan K1–K9 secara dinamis."
        )

    format_label = lambda k: MAP_LAYER_SPECS[k].label  # noqa: E731

    if compare_mode:
        col_sel_l, col_sel_r = st.columns(2, gap="medium")
        with col_sel_l:
            left_layer = st.selectbox(
                "Layer Kiri",
                options=_LAYER_KEYS,
                index=_LAYER_KEYS.index("ref_mndwi"),
                format_func=format_label,
                key="select_map_left",
            )
        with col_sel_r:
            default_right_idx = (
                _LAYER_KEYS.index(state.config_code)
                if state.config_code in _LAYER_KEYS
                else _LAYER_KEYS.index("K9")
            )
            right_layer = st.selectbox(
                "Layer Kanan",
                options=_LAYER_KEYS,
                index=default_right_idx,
                format_func=format_label,
                key="select_map_right",
            )

        col_map_l, col_map_r = st.columns(2, gap="medium")
        with col_map_l:
            st.caption(MAP_LAYER_SPECS[left_layer].description)
            render_folium_map(
                layer_keys=_with_sar_background(left_layer, include_sar_bg),
                data=data,
                key="folium_map_left",
                height=480,
                default_basemap="satellite",
            )
        with col_map_r:
            st.caption(MAP_LAYER_SPECS[right_layer].description)
            render_folium_map(
                layer_keys=_with_sar_background(right_layer, include_sar_bg),
                data=data,
                key="folium_map_right",
                height=480,
                default_basemap="satellite",
            )
    else:
        selected_layers = st.multiselect(
            "Layer aktif pada peta",
            options=_LAYER_KEYS,
            default=["s1_lee", "ref_mndwi", state.config_code],
            format_func=format_label,
            key="multiselect_single_map_layers",
        )
        render_folium_map(
            layer_keys=list(selected_layers),
            data=data,
            key="folium_map_single",
            height=540,
            default_basemap="satellite",
        )

