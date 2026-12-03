"""Konstanta domain, parameter GEE-v6, pemetaan faktorial K1–K9, dan spesifikasi layer."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
ASSETS_DIR: Path = PROJECT_ROOT / "assets"
DATA_FILE: Path = PROJECT_ROOT / "data" / "experiment_results.json"

APP_TITLE: str = "Segmentasi Banjir Sentinel-1 SAR — Karanganyar & Gajah, Demak"
APP_PAGE_TITLE: str = "Segmentasi Banjir SAR — K1–K9"
DEFAULT_GEE_PROJECT: str = "praktikumpcd-gee"

# Koordinat ROI & zona homogen sesuai skrip GEE v6
ROI_BOUNDS: tuple[float, float, float, float] = (110.68, -6.90, 110.82, -6.79)
HOMOGENEOUS_ZONE_BOUNDS: tuple[float, float, float, float] = (
    110.75,
    -6.86,
    110.77,
    -6.84,
)
ROI_CENTER_LATLON: tuple[float, float] = (-6.845, 110.75)

# Parameter histogram Otsu (gee-v6)
H_MIN: float = -30.0
H_MAX: float = 5.0
H_BUCKET: int = 350

# Rentang akuisisi default (gee-v6)
DEFAULT_PREFLOOD_START: str = "2024-01-01"
DEFAULT_PREFLOOD_END: str = "2024-01-31"
DEFAULT_S1_FLOOD_START: str = "2024-03-15"
DEFAULT_S1_FLOOD_END: str = "2024-03-28"
DEFAULT_S2_START: str = "2024-03-15"
DEFAULT_S2_END: str = "2024-03-31"
DEFAULT_SLOPE_MAX_DEG: float = 5.0
DEFAULT_PERM_WATER_DB: float = -16.0

# Pilihan eksperimen faktorial 3x3 (K1–K9)
SPECKLE_OPTIONS: tuple[str, ...] = (
    "Tanpa Filter (Raw GRD)",
    "Median Filter (5x5)",
    "Refined Lee Filter (5x5)",
)

MORPHOLOGY_OPTIONS: tuple[str, ...] = (
    "Tanpa Morfologi",
    "Morphological Opening (3x3)",
    "Morphological Closing (3x3)",
)

FACTORIAL_CODE_MAP: dict[tuple[str, str], str] = {
    ("Tanpa Filter (Raw GRD)", "Tanpa Morfologi"): "K1",
    ("Tanpa Filter (Raw GRD)", "Morphological Opening (3x3)"): "K2",
    ("Tanpa Filter (Raw GRD)", "Morphological Closing (3x3)"): "K3",
    ("Median Filter (5x5)", "Tanpa Morfologi"): "K4",
    ("Median Filter (5x5)", "Morphological Opening (3x3)"): "K5",
    ("Median Filter (5x5)", "Morphological Closing (3x3)"): "K6",
    ("Refined Lee Filter (5x5)", "Tanpa Morfologi"): "K7",
    ("Refined Lee Filter (5x5)", "Morphological Opening (3x3)"): "K8",
    ("Refined Lee Filter (5x5)", "Morphological Closing (3x3)"): "K9",
}


@dataclass(frozen=True)
class MapLayerSpec:
    key: str
    label: str
    color_hex: str
    description: str


MAP_LAYER_SPECS: dict[str, MapLayerSpec] = {
    "s1_raw": MapLayerSpec(
        key="s1_raw",
        label="1. S1 Raw (dB)",
        color_hex="#94A3B8",
        description="Citra Sentinel-1 IW GRD VV mentah dalam skala dB [-25, 0].",
    ),
    "s1_median": MapLayerSpec(
        key="s1_median",
        label="2a. S1 Median 5x5 (dB)",
        color_hex="#64748B",
        description="Citra S1 setelah Median Filter 5×5 pada skala linear [-25, 0 dB].",
    ),
    "s1_lee": MapLayerSpec(
        key="s1_lee",
        label="2b. S1 Refined Lee 5x5 (dB)",
        color_hex="#38BDF8",
        description="Citra S1 setelah Lee adaptif 5×5 pada skala linear [-25, 0 dB].",
    ),
    "ref_mndwi": MapLayerSpec(
        key="ref_mndwi",
        label="3. Ground Truth S2 (MNDWI)",
        color_hex="#00FFFF",
        description="Referensi air Sentinel-2 MNDWI > 0 (cyan) setelah cloud mask SCL.",
    ),
    "K1": MapLayerSpec(
        key="K1",
        label="K1: Raw + Tanpa Morfologi",
        color_hex="#FF3333",
        description="Segmentasi Global Otsu langsung pada citra Raw (merah).",
    ),
    "K2": MapLayerSpec(
        key="K2",
        label="K2: Raw + Opening 3x3",
        color_hex="#F97316",
        description="Segmentasi Raw diikuti Morphological Opening 3×3.",
    ),
    "K3": MapLayerSpec(
        key="K3",
        label="K3: Raw + Closing 3x3",
        color_hex="#EAB308",
        description="Segmentasi Raw diikuti Morphological Closing 3×3.",
    ),
    "K4": MapLayerSpec(
        key="K4",
        label="K4: Median 5x5 + Tanpa Morfologi",
        color_hex="#A855F7",
        description="Segmentasi Median 5×5 tanpa operasi morfologi.",
    ),
    "K5": MapLayerSpec(
        key="K5",
        label="K5: Median 5x5 + Opening 3x3",
        color_hex="#FF9900",
        description="Segmentasi Median 5×5 diikuti Opening 3×3 (oranye).",
    ),
    "K6": MapLayerSpec(
        key="K6",
        label="K6: Median 5x5 + Closing 3x3",
        color_hex="#EC4899",
        description="Segmentasi Median 5×5 diikuti Closing 3×3.",
    ),
    "K7": MapLayerSpec(
        key="K7",
        label="K7: Refined Lee 5x5 + Tanpa Morfologi",
        color_hex="#3399FF",
        description="Segmentasi Refined Lee 5×5 tanpa morfologi (biru).",
    ),
    "K8": MapLayerSpec(
        key="K8",
        label="K8: Refined Lee 5x5 + Opening 3x3",
        color_hex="#14B8A6",
        description="Segmentasi Refined Lee 5×5 diikuti Opening 3×3.",
    ),
    "K9": MapLayerSpec(
        key="K9",
        label="K9: Refined Lee 5x5 + Closing 3x3",
        color_hex="#00CC44",
        description="Segmentasi Refined Lee 5×5 diikuti Closing 3×3 (hijau).",
    ),
}
