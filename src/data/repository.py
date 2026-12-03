"""Repository data eksperimen: pemuatan JSON, pemetaan K1–K9, dan utilitas tabel."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config.constants import DATA_FILE, FACTORIAL_CODE_MAP

K1_K9_COLUMN_NAMES: tuple[str, ...] = (
    "Kode (K1–K9)",
    "Filter Speckle",
    "Operasi Morfologi",
    "Precision",
    "Recall",
    "F1-Score",
    "IoU",
    "Luas Banjir (km²)",
    "Jumlah Komponen Terpisah (Connected Components)",
)


def load_experiment_data(data_path: Path = DATA_FILE) -> dict[str, Any]:
    """Membaca seluruh data hasil eksperimen dari file JSON terpusat."""
    if not data_path.exists():
        raise FileNotFoundError(
            f"File data eksperimen tidak ditemukan di: {data_path}"
        )
    with data_path.open("r", encoding="utf-8") as handle:
        payload: dict[str, Any] = json.load(handle)
    return payload


def resolve_config_code(speckle_filter: str, morphology: str) -> str:
    """Mengembalikan kode konfigurasi K1–K9 dari kombinasi faktorial 3×3."""
    key = (speckle_filter, morphology)
    if key not in FACTORIAL_CODE_MAP:
        raise ValueError(f"Kombinasi faktorial tidak dikenal: {key}")
    return FACTORIAL_CODE_MAP[key]


def get_enl_for_filter(
    data: dict[str, Any], speckle_filter: str
) -> dict[str, Any] | None:
    """Mengambil entri ENL berdasarkan nama filter speckle yang dipilih."""
    for entry in data.get("enl_results", []):
        if entry.get("filter_key") == speckle_filter:
            return entry
    return None


def get_otsu_for_filter(
    data: dict[str, Any], speckle_filter: str
) -> dict[str, Any] | None:
    """Mengambil ambang Otsu otomatis (dB) berdasarkan filter speckle aktif."""
    for entry in data.get("otsu_thresholds", []):
        if entry.get("filter_key") == speckle_filter:
            return entry
    return None


def get_config_metrics(
    data: dict[str, Any], config_code: str
) -> dict[str, Any] | None:
    """Mengambil baris metrik evaluasi untuk kode konfigurasi tertentu (K1–K9)."""
    for row in data.get("k1_k9_metrics", []):
        if row.get("code") == config_code:
            return row
    return None


def build_enl_dataframe(data: dict[str, Any]) -> pd.DataFrame:
    """Membentuk DataFrame rapi untuk Tabel 4.1 (Evaluasi Reduksi Speckle / ENL)."""
    rows = []
    for item in data.get("enl_results", []):
        rows.append(
            {
                "Perlakuan Prapemrosesan": item["label"],
                "Ukuran Jendela": item["window"],
                "Nilai ENL": item["enl"],
                "Keterangan Efek Visual": item["visual_note"],
                "Status Verifikasi": item["verification_status"],
            }
        )
    return pd.DataFrame(rows)


def build_otsu_dataframe(data: dict[str, Any]) -> pd.DataFrame:
    """Membentuk DataFrame rapi untuk tabel kestabilan ambang Otsu."""
    rows = []
    for item in data.get("otsu_thresholds", []):
        rows.append(
            {
                "Konfigurasi": item["condition"],
                "Filter Speckle": item["filter_key"],
                "Ambang Otsu (dB)": item["threshold_db"],
            }
        )
    return pd.DataFrame(rows)


def build_k1_k9_dataframe(data: dict[str, Any]) -> pd.DataFrame:
    """Membentuk DataFrame 9 kolom untuk Tabel 4.2 (Evaluasi K1–K9)."""
    rows = []
    for item in data.get("k1_k9_metrics", []):
        rows.append(
            {
                K1_K9_COLUMN_NAMES[0]: item["code"],
                K1_K9_COLUMN_NAMES[1]: item["filter_speckle"],
                K1_K9_COLUMN_NAMES[2]: item["morphology"],
                K1_K9_COLUMN_NAMES[3]: item.get("precision"),
                K1_K9_COLUMN_NAMES[4]: item.get("recall"),
                K1_K9_COLUMN_NAMES[5]: item.get("f1_score"),
                K1_K9_COLUMN_NAMES[6]: item.get("iou"),
                K1_K9_COLUMN_NAMES[7]: item.get("flood_area_km2"),
                K1_K9_COLUMN_NAMES[8]: item.get("connected_components"),
            }
        )
    return pd.DataFrame(rows)


def count_pending_k1_k9_cells(data: dict[str, Any]) -> tuple[int, int]:
    """Menghitung jumlah sel metrik K1–K9 yang masih kosong vs total sel numerik."""
    metric_keys = (
        "precision",
        "recall",
        "f1_score",
        "iou",
        "flood_area_km2",
        "connected_components",
    )
    rows = data.get("k1_k9_metrics", [])
    total = len(rows) * len(metric_keys)
    missing = sum(
        1 for row in rows for key in metric_keys if row.get(key) is None
    )
    return missing, total


def format_decimal_id(value: float | int | None, decimals: int = 3) -> str:
    """Memformat angka desimal dengan koma (konvensi Indonesia), atau '—' jika None."""
    if value is None:
        return "—"
    if isinstance(value, int) and decimals == 0:
        return f"{value:,}".replace(",", ".")
    formatted = f"{value:.{decimals}f}"
    return formatted.replace(".", ",")

