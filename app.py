"""Entrypoint utama antarmuka Streamlit — Segmentasi Banjir Sentinel-1 SAR (K1–K9).

Mendukung dua mode secara mulus:
1. Live Google Earth Engine (otomatis aktif jika kredensial lokal tersedia,
   atau dijalankan manual lewat tombol Hitung).
2. Cache Lokal (data JSON fallback jika GEE belum terautentikasi / offline).
"""

from __future__ import annotations

from dataclasses import asdict
import json
from typing import Any

import streamlit as st

from src.config.constants import APP_PAGE_TITLE
from src.data.repository import load_experiment_data
from src.gee.pipeline import (
    GeeRunConfig,
    check_gee_credentials_available,
    initialize_gee,
    run_gee_v6_pipeline,
)
from src.ui.kpi_header import render_kpi_header
from src.ui.sidebar import render_sidebar
from src.ui.styles import inject_global_styles
from src.ui.tabs.tab_enl import render_tab_enl
from src.ui.tabs.tab_map import render_tab_map
from src.ui.tabs.tab_metrics import render_tab_metrics
from src.ui.tabs.tab_morphology import render_tab_morphology
from src.ui.tabs.tab_thresholding import render_tab_thresholding


@st.cache_data(show_spinner=False)
def _load_local_fallback() -> dict[str, Any]:
    return load_experiment_data()


def _execute_gee_and_store(
    cfg: GeeRunConfig,
    project_id: str,
    service_account_info: dict[str, Any] | None,
) -> bool:
    """Inisialisasi GEE, jalankan pipeline gee-v6 dengan progress bar, & simpan hasil."""
    ok, auth_msg = initialize_gee(
        project_id=project_id,
        service_account_info=service_account_info,
    )
    if not ok:
        st.session_state["gee_last_error"] = (
            f"{auth_msg} — Periksa **GEE Cloud Project ID** di sidebar (sesuaikan dengan "
            "project akun Google Anda) atau unggah **Service Account JSON**, lalu klik **Hitung**."
        )
        return False

    cache_key = json.dumps(
        {"cfg": asdict(cfg), "project_id": project_id}, sort_keys=True, default=str
    )
    gee_cache: dict[str, dict[str, Any]] = st.session_state.setdefault(
        "gee_cache", {}
    )
    if cache_key in gee_cache:
        st.session_state["gee_result"] = gee_cache[cache_key]
        st.session_state.pop("gee_last_error", None)
        return True

    loading_placeholder = st.empty()
    with loading_placeholder.container():
        st.markdown(
            """
            <div class="loading-card">
                <div style="font-size: 1.15rem; font-weight: 700; color: #FAFAFA; margin-bottom: 0.35rem;">
                    🛰️ Memproses Pipeline Google Earth Engine
                </div>
                <div style="font-size: 0.88rem; color: #94A3B8;">
                    Menjalankan reduksi speckle, ambang Otsu, operasi morfologi, dan evaluasi matriks K1–K9...
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        progress_bar = st.progress(0.05, text="Menghubungkan ke Google Earth Engine...")

    def _on_progress(fraction: float, text: str) -> None:
        progress_bar.progress(min(max(fraction, 0.0), 1.0), text=text)

    try:
        result = run_gee_v6_pipeline(cfg, progress_cb=_on_progress)
        progress_bar.progress(1.0, text="Selesai memuat data & layer GEE.")
        gee_cache[cache_key] = result
        st.session_state["gee_result"] = result
        st.session_state.pop("gee_last_error", None)
        loading_placeholder.empty()
        return True
    except Exception as exc:  # noqa: BLE001
        loading_placeholder.empty()
        st.session_state["gee_last_error"] = f"Eksekusi GEE gagal: {exc}"
        return False


def main() -> None:
    st.set_page_config(
        page_title=APP_PAGE_TITLE,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_global_styles()

    is_live = (
        "gee_result" in st.session_state
        and st.session_state["gee_result"] is not None
    )
    state = render_sidebar(is_live_gee=is_live)

    if state.reset_clicked:
        st.session_state.pop("gee_result", None)
        st.session_state.pop("gee_last_error", None)
        st.session_state["gee_manual_reset"] = True
        st.rerun()

    if state.run_clicked:
        st.session_state["gee_manual_reset"] = False
        st.session_state.get("gee_cache", {}).clear()
        if _execute_gee_and_store(
            cfg=state.gee_config,
            project_id=state.project_id,
            service_account_info=state.service_account_info,
        ):
            st.rerun()

    # Auto-connect GEE pada pemuatan awal jika kredensial lokal sudah tersimpan
    if (
        st.session_state.get("gee_result") is None
        and not st.session_state.get("gee_manual_reset", False)
        and not st.session_state.get("gee_auto_attempted", False)
        and check_gee_credentials_available()
    ):
        st.session_state["gee_auto_attempted"] = True
        if _execute_gee_and_store(
            cfg=state.gee_config,
            project_id=state.project_id,
            service_account_info=state.service_account_info,
        ):
            st.rerun()

    if st.session_state.get("gee_last_error"):
        st.warning(st.session_state["gee_last_error"])

    active_data: dict[str, Any] = (
        st.session_state["gee_result"]
        if st.session_state.get("gee_result") is not None
        else _load_local_fallback()
    )

    render_kpi_header(active_data, state)

    tab_map, tab_metrics, tab_thresh, tab_enl, tab_morph = st.tabs(
        [
            "Peta",
            "Metrik K1–K9",
            "Thresholding",
            "ENL & Speckle",
            "Morfologi",
        ]
    )

    with tab_map:
        render_tab_map(active_data, state)

    with tab_metrics:
        render_tab_metrics(active_data, state)

    with tab_thresh:
        render_tab_thresholding(active_data, state)

    with tab_enl:
        render_tab_enl(active_data, state)

    with tab_morph:
        render_tab_morphology(active_data)


if __name__ == "__main__":
    main()
