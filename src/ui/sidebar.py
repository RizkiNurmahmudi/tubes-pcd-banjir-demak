"""Sidebar minimalis untuk konfigurasi eksperimen K1–K9 dan eksekusi live GEE."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import streamlit as st

from src.config.constants import (
    DEFAULT_GEE_PROJECT,
    DEFAULT_PERM_WATER_DB,
    DEFAULT_PREFLOOD_END,
    DEFAULT_PREFLOOD_START,
    DEFAULT_S1_FLOOD_END,
    DEFAULT_S1_FLOOD_START,
    DEFAULT_S2_END,
    DEFAULT_S2_START,
    DEFAULT_SLOPE_MAX_DEG,
    MORPHOLOGY_OPTIONS,
    SPECKLE_OPTIONS,
)
from src.data.repository import resolve_config_code
from src.gee.pipeline import GeeRunConfig, check_gee_credentials_available


@dataclass(frozen=True)
class SidebarState:
    speckle_filter: str
    morphology: str
    config_code: str
    gee_config: GeeRunConfig
    project_id: str
    service_account_info: dict[str, Any] | None
    run_clicked: bool
    reset_clicked: bool


def render_sidebar(is_live_gee: bool) -> SidebarState:
    """Merender sidebar Konfigurasi bergaya minimalis dark-mode."""
    with st.sidebar:
        st.markdown("## Konfigurasi")

        status_label = "Live GEE" if is_live_gee else "Cache Lokal"
        status_dot = "#22C55E" if is_live_gee else "#94A3B8"
        st.markdown(
            f'<div style="font-size:0.8rem; color:#94A3B8; margin-bottom:0.75rem;">'
            f'<span style="color:{status_dot};">●</span> Sumber aktif: <b>{status_label}</b>'
            f"</div>",
            unsafe_allow_html=True,
        )

        selected_speckle = st.radio(
            "Speckle filter (skala linear)",
            options=SPECKLE_OPTIONS,
            index=2,
            key="radio_speckle_filter",
            help="Diterapkan pada intensitas daya linear sebelum dikonversi ke dB.",
        )

        selected_morphology = st.radio(
            "Operasi morfologi",
            options=MORPHOLOGY_OPTIONS,
            index=2,
            key="radio_morphology_op",
            help="Pascapemrosesan biner pada hasil ambang batas Otsu.",
        )

        active_code = resolve_config_code(selected_speckle, selected_morphology)
        st.markdown(
            f'<span class="config-pill">Konfigurasi Aktif: {active_code}</span>',
            unsafe_allow_html=True,
        )

        with st.expander("Masking & Parameter GEE", expanded=False):
            use_slope_mask = st.checkbox(
                "Mask lereng SRTM (< 5°)",
                value=True,
                key="chk_slope_mask",
            )
            slope_max_deg = st.slider(
                "Batas lereng maksimum (°)",
                min_value=1.0,
                max_value=15.0,
                value=float(DEFAULT_SLOPE_MAX_DEG),
                step=0.5,
                disabled=not use_slope_mask,
                key="slider_slope_max",
            )
            use_perm_water = st.checkbox(
                "Mask air permanen pra-banjir",
                value=True,
                key="chk_perm_water",
            )
            perm_water_db = st.slider(
                "Ambang air permanen (dB)",
                min_value=-24.0,
                max_value=-10.0,
                value=float(DEFAULT_PERM_WATER_DB),
                step=0.5,
                disabled=not use_perm_water,
                key="slider_perm_water",
            )
            speckle_radius = st.slider(
                "Radius filter speckle (piksel)",
                min_value=1,
                max_value=4,
                value=2,
                step=1,
                help="Radius 2 = jendela 5×5 piksel.",
                key="slider_speckle_radius",
            )
            morph_radius = st.slider(
                "Radius elemen morfologi (piksel)",
                min_value=1,
                max_value=3,
                value=1,
                step=1,
                help="Radius 1 = elemen penstruktur 3×3 piksel.",
                key="slider_morph_radius",
            )
            compute_cc = st.checkbox(
                "Hitung connected components",
                value=True,
                key="chk_compute_cc",
                help="Menghitung poligon terpisah via reduceToVectors (butuh waktu ekstra di GEE).",
            )
            s1_start = st.text_input(
                "Mulai S1 banjir", value=DEFAULT_S1_FLOOD_START, key="inp_s1_start"
            )
            s1_end = st.text_input(
                "Akhir S1 banjir", value=DEFAULT_S1_FLOOD_END, key="inp_s1_end"
            )
            s2_start = st.text_input(
                "Mulai S2 referensi", value=DEFAULT_S2_START, key="inp_s2_start"
            )
            s2_end = st.text_input(
                "Akhir S2 referensi", value=DEFAULT_S2_END, key="inp_s2_end"
            )

        with st.expander("Koneksi Google Earth Engine", expanded=False):
            has_cred = check_gee_credentials_available()
            st.caption(
                "Kredensial lokal terdeteksi."
                if has_cred
                else "Kredensial lokal belum terdeteksi. Jalankan `earthengine authenticate` di terminal atau unggah JSON Service Account."
            )
            project_id = st.text_input(
                "GEE Cloud Project ID",
                value=DEFAULT_GEE_PROJECT,
                placeholder="contoh: praktikumpcd-gee",
                key="inp_gee_project_id",
            )
            sa_file = st.file_uploader(
                "Service Account JSON (opsional)",
                type=["json"],
                key="uploader_sa_json",
            )
            service_account_info: dict[str, Any] | None = None
            if sa_file is not None:
                try:
                    service_account_info = json.loads(
                        sa_file.getvalue().decode("utf-8")
                    )
                except (UnicodeDecodeError, json.JSONDecodeError):
                    st.error("File JSON Service Account tidak valid.")

        st.divider()
        run_clicked = st.button(
            "Hitung",
            type="primary",
            width="stretch",
            key="btn_run_gee",
        )
        reset_clicked = st.button(
            "Hapus Hasil",
            width="stretch",
            key="btn_reset_gee",
        )

    gee_cfg = GeeRunConfig(
        preflood_start=DEFAULT_PREFLOOD_START,
        preflood_end=DEFAULT_PREFLOOD_END,
        s1_flood_start=s1_start,
        s1_flood_end=s1_end,
        s2_start=s2_start,
        s2_end=s2_end,
        use_slope_mask=use_slope_mask,
        slope_max_deg=slope_max_deg,
        use_perm_water_mask=use_perm_water,
        perm_water_db=perm_water_db,
        speckle_radius=speckle_radius,
        morph_radius=morph_radius,
        compute_connected_components=compute_cc,
    )

    return SidebarState(
        speckle_filter=selected_speckle,
        morphology=selected_morphology,
        config_code=active_code,
        gee_config=gee_cfg,
        project_id=project_id,
        service_account_info=service_account_info,
        run_clicked=run_clicked,
        reset_clicked=reset_clicked,
    )
