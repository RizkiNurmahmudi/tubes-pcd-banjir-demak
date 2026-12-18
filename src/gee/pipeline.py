"""Pipeline Google Earth Engine dinamis (porting 1:1 skrip gee-v6 ke Python).

Menghitung secara langsung dari GEE:
1. Akuisisi Sentinel-1 IW GRD (VV), Sentinel-1 pra-banjir, SRTM, dan Sentinel-2 MNDWI.
2. Masking lereng (< 5°) & air permanen pra-banjir (< -16 dB).
3. Konversi dB <-> linear, Median Filter & Adaptive Lee Filter (skala linear).
4. Equivalent Number of Looks (ENL) pada zona homogen.
5. Histogram tetap (-30 s.d. 5 dB, 350 bucket) & Global Otsu Thresholding.
6. Operasi Morfologi Opening & Closing untuk seluruh kombinasi K1–K9.
7. Metrik Precision, Recall, F1-Score, IoU, Luas Banjir (km²), dan Connected Components.
8. Tile URLs (getMapId) untuk visualisasi interaktif pada Folium/Leaflet.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
    H_BUCKET,
    H_MAX,
    H_MIN,
    HOMOGENEOUS_ZONE_BOUNDS,
    MAP_LAYER_SPECS,
    ROI_BOUNDS,
)


@dataclass(frozen=True)
class GeeRunConfig:
    """Parameter eksekusi pipeline GEE yang dapat dikontrol dari sidebar."""

    roi_bounds: tuple[float, float, float, float] = ROI_BOUNDS
    homogeneous_bounds: tuple[float, float, float, float] = HOMOGENEOUS_ZONE_BOUNDS
    preflood_start: str = DEFAULT_PREFLOOD_START
    preflood_end: str = DEFAULT_PREFLOOD_END
    s1_flood_start: str = DEFAULT_S1_FLOOD_START
    s1_flood_end: str = DEFAULT_S1_FLOOD_END
    s2_start: str = DEFAULT_S2_START
    s2_end: str = DEFAULT_S2_END
    use_slope_mask: bool = True
    slope_max_deg: float = DEFAULT_SLOPE_MAX_DEG
    use_perm_water_mask: bool = True
    perm_water_db: float = DEFAULT_PERM_WATER_DB
    speckle_radius: int = 2  # radius 2 -> jendela 5x5
    morph_radius: int = 1  # radius 1 -> elemen penstruktur 3x3
    compute_connected_components: bool = True
    include_tile_urls: bool = True


def check_gee_credentials_available() -> bool:
    """Mengecek ketersediaan kredensial lokal Earth Engine atau Service Account."""
    default_cred = Path.home() / ".config" / "earthengine" / "credentials"
    try:
        return default_cred.exists() or bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))
    except (PermissionError, OSError):
        return bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))


def initialize_gee(
    project_id: str | None = None,
    service_account_info: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """Menginisialisasi sesi Google Earth Engine secara aman."""
    try:
        import ee
    except ImportError as exc:
        return False, f"Paket `earthengine-api` belum terpasang: {exc}"

    resolved_project = (
        project_id.strip()
        if project_id and project_id.strip()
        else (
            os.environ.get("EE_PROJECT")
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or DEFAULT_GEE_PROJECT
        )
    )

    try:
        if service_account_info:
            client_email = service_account_info.get("client_email", "")
            credentials = ee.ServiceAccountCredentials(
                client_email, key_data=json.dumps(service_account_info)
            )
            ee.Initialize(
                credentials=credentials,
                project=service_account_info.get("project_id") or resolved_project,
            )
        else:
            try:
                ee.Initialize(project=resolved_project)
            except Exception as project_exc:
                # Fallback ke default project yang tersimpan di kredensial lokal (jika ada)
                try:
                    ee.Initialize()
                except Exception:
                    raise project_exc
        return True, f"Terhubung ke Google Earth Engine (project: {resolved_project})."
    except Exception as exc:  # noqa: BLE001 - laporkan error autentikasi GEE dengan jelas
        return False, f"Gagal inisialisasi GEE: {exc}"


def _to_linear(img_db: Any) -> Any:
    import ee

    return ee.Image(10.0).pow(img_db.divide(10.0)).rename("VV_lin")


def _to_db(img_lin: Any) -> Any:
    import ee

    return ee.Image(img_lin).log10().multiply(10.0).rename("VV_dB")


def _apply_median_filter(img_db: Any, radius: int) -> Any:
    lin = _to_linear(img_db)
    filtered_lin = lin.focal_median(radius, "square", "pixels")
    return _to_db(filtered_lin)


def _apply_lee_filter(img_db: Any, radius: int) -> Any:
    """Filter Lee adaptif non-direksional pada domain intensitas linear (gee-v6)."""
    import ee

    lin = _to_linear(img_db)
    kernel = ee.Kernel.square(radius, "pixels")
    mean = lin.reduceNeighborhood(reducer=ee.Reducer.mean(), kernel=kernel)
    variance = lin.reduceNeighborhood(reducer=ee.Reducer.variance(), kernel=kernel)
    sigma_v2 = 1.0 / 4.4  # variansi speckle teoritis Sentinel-1 IW GRD
    var_r = (
        variance.subtract(mean.pow(2).multiply(sigma_v2))
        .divide(1.0 + sigma_v2)
        .max(0)
    )
    weight = var_r.divide(variance.max(1e-10))
    filtered_lin = mean.add(weight.multiply(lin.subtract(mean)))
    return _to_db(filtered_lin)


def _otsu_fixed(h_arr: Any) -> Any:
    """Menghitung ambang batas Global Otsu dari output fixedHistogram (gee-v6)."""
    import ee

    arr = ee.Array(h_arr)
    bin_width = (H_MAX - H_MIN) / H_BUCKET
    means = arr.slice(1, 0, 1).project([0]).add(bin_width / 2.0)
    counts = arr.slice(1, 1, 2).project([0])
    size = means.length().get([0])
    total = ee.Number(counts.reduce(ee.Reducer.sum(), [0]).get([0]))
    total_sum = ee.Number(
        means.multiply(counts).reduce(ee.Reducer.sum(), [0]).get([0])
    )
    indices = ee.List.sequence(1, size)

    def _compute_bss(i: Any) -> Any:
        idx = ee.Number(i)
        a_counts = counts.slice(0, 0, idx)
        a_count = ee.Number(a_counts.reduce(ee.Reducer.sum(), [0]).get([0]))
        a_mean = ee.Number(
            means.slice(0, 0, idx)
            .multiply(a_counts)
            .reduce(ee.Reducer.sum(), [0])
            .get([0])
        ).divide(a_count.max(1e-9))
        b_count = total.subtract(a_count)
        b_mean = total_sum.subtract(a_count.multiply(a_mean)).divide(b_count.max(1e-9))
        return (
            a_count.multiply(b_count)
            .multiply(a_mean.subtract(b_mean).pow(2))
            .divide(total.pow(2))
        )

    bss = indices.map(_compute_bss)
    return means.sort(bss).get([-1])


def _apply_opening(bin_img: Any, radius: int) -> Any:
    return (
        bin_img.focal_min(radius, "square", "pixels")
        .focal_max(radius, "square", "pixels")
        .rename("flood")
    )


def _apply_closing(bin_img: Any, radius: int) -> Any:
    return (
        bin_img.focal_max(radius, "square", "pixels")
        .focal_min(radius, "square", "pixels")
        .rename("flood")
    )


def _build_tile_url(ee_img: Any, vis_params: dict[str, Any]) -> str:
    map_id = ee_img.getMapId(vis_params)
    return str(map_id["tile_fetcher"].url_format)


def run_gee_v6_pipeline(
    cfg: GeeRunConfig,
    progress_cb: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Menjalankan seluruh pipeline gee-v6 pada Google Earth Engine secara dinamis."""
    import ee

    def _notify(fraction: float, text: str) -> None:
        if progress_cb is not None:
            progress_cb(fraction, text)

    roi = ee.Geometry.Rectangle(list(cfg.roi_bounds))
    homogeneous_zone = ee.Geometry.Rectangle(list(cfg.homogeneous_bounds))

    # Koleksi Sentinel-1 IW GRD VV
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(roi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )

    s1_preflood = (
        s1_col.filterDate(cfg.preflood_start, cfg.preflood_end).median().clip(roi)
    )
    s1_flood = (
        s1_col.filterDate(cfg.s1_flood_start, cfg.s1_flood_end).first().clip(roi)
    )

    # Masking lereng SRTM & air permanen pra-banjir
    valid_mask = ee.Image.constant(1).clip(roi)
    if cfg.use_slope_mask:
        slope_mask = ee.Terrain.slope(
            ee.Image("USGS/SRTMGL1_003").clip(roi)
        ).lt(cfg.slope_max_deg)
        valid_mask = valid_mask.And(slope_mask)
    if cfg.use_perm_water_mask:
        perm_water_mask = s1_preflood.lt(cfg.perm_water_db).Not()
        valid_mask = valid_mask.And(perm_water_mask)

    # Referensi Ground Truth Sentinel-2 MNDWI
    s2_flood = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(roi)
        .filterDate(cfg.s2_start, cfg.s2_end)
        .sort("CLOUDY_PIXEL_PERCENTAGE")
        .first()
        .clip(roi)
    )
    scl = s2_flood.select("SCL")
    clear_sky_mask = (
        scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    )
    mndwi = s2_flood.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    ref_flood = (
        mndwi.gt(0.0).And(valid_mask).And(clear_sky_mask).rename("ref")
    )

    valid_clear_mask = valid_mask.And(clear_sky_mask)
    prop_air_valid_clear_sky = (
        ref_flood.updateMask(valid_clear_mask)
        .reduceRegion(
            reducer=ee.Reducer.mean(), geometry=roi, scale=10, maxPixels=1e9
        )
        .get("ref")
    )

    roi_area_km2 = roi.area(1).divide(1e6)

    # 3 kondisi speckle filter (skala linear)
    s1_raw_db = s1_flood.rename("VV_dB")
    s1_med_db = _apply_median_filter(s1_raw_db, cfg.speckle_radius)
    s1_lee_db = _apply_lee_filter(s1_raw_db, cfg.speckle_radius)

    def _compute_enl(img_db: Any) -> Any:
        lin = _to_linear(img_db)
        stats = lin.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                reducer2=ee.Reducer.variance(), sharedInputs=True
            ),
            geometry=homogeneous_zone,
            scale=10,
            maxPixels=1e8,
        )
        mean_val = ee.Number(stats.get("VV_lin_mean"))
        var_val = ee.Number(stats.get("VV_lin_variance"))
        return mean_val.pow(2).divide(var_val)

    def _otsu_and_hist(img_db: Any) -> tuple[Any, Any]:
        hist_dict = img_db.reduceRegion(
            reducer=ee.Reducer.fixedHistogram(H_MIN, H_MAX, H_BUCKET),
            geometry=roi,
            scale=10,
            maxPixels=1e9,
        )
        h_arr = hist_dict.values().get(0)
        threshold = _otsu_fixed(h_arr)
        return threshold, h_arr

    th_raw, hist_raw = _otsu_and_hist(s1_raw_db)
    th_med, hist_med = _otsu_and_hist(s1_med_db)
    th_lee, hist_lee = _otsu_and_hist(s1_lee_db)

    # Segmentasi & 9 konfigurasi K1–K9
    k1 = s1_raw_db.lt(th_raw).And(valid_mask).rename("flood")
    k2 = _apply_opening(k1, cfg.morph_radius)
    k3 = _apply_closing(k1, cfg.morph_radius)

    k4 = s1_med_db.lt(th_med).And(valid_mask).rename("flood")
    k5 = _apply_opening(k4, cfg.morph_radius)
    k6 = _apply_closing(k4, cfg.morph_radius)

    k7 = s1_lee_db.lt(th_lee).And(valid_mask).rename("flood")
    k8 = _apply_opening(k7, cfg.morph_radius)
    k9 = _apply_closing(k7, cfg.morph_radius)

    config_images = {
        "K1": k1,
        "K2": k2,
        "K3": k3,
        "K4": k4,
        "K5": k5,
        "K6": k6,
        "K7": k7,
        "K8": k8,
        "K9": k9,
    }

    ref_eval = ref_flood.updateMask(clear_sky_mask).unmask(0)

    def _eval_pixel_metrics(pred_img: Any) -> Any:
        pred = pred_img.updateMask(clear_sky_mask).unmask(0)
        tp_img = pred.eq(1).And(ref_eval.eq(1)).rename("TP")
        fp_img = pred.eq(1).And(ref_eval.eq(0)).rename("FP")
        fn_img = pred.eq(0).And(ref_eval.eq(1)).rename("FN")
        area_img = (
            pred_img.multiply(ee.Image.pixelArea())
            .divide(1e6)
            .rename("AreaKm2")
        )
        combined = tp_img.addBands([fp_img, fn_img, area_img])
        sums = combined.reduceRegion(
            reducer=ee.Reducer.sum(), geometry=roi, scale=10, maxPixels=1e9
        )
        tp = ee.Number(sums.get("TP"))
        fp = ee.Number(sums.get("FP"))
        fn = ee.Number(sums.get("FN"))
        area_km2 = ee.Number(sums.get("AreaKm2"))

        precision = tp.divide(tp.add(fp).max(1e-9))
        recall = tp.divide(tp.add(fn).max(1e-9))
        f1 = tp.multiply(2).divide(tp.multiply(2).add(fp).add(fn).max(1e-9))
        iou = tp.divide(tp.add(fp).add(fn).max(1e-9))

        return ee.Dictionary(
            {
                "precision": precision,
                "recall": recall,
                "f1_score": f1,
                "iou": iou,
                "flood_area_km2": area_km2,
            }
        )

    _notify(0.15, "Menghitung ENL, Otsu, histogram, dan akurasi piksel K1–K9 di GEE...")
    # 1. Batch statistik skalar, ENL, Otsu, histogram, & akurasi piksel K1–K9 (cepat & thread-safe)
    batch_payload = ee.Dictionary(
        {
            "s1_flood_date": s1_flood.date().format("YYYY-MM-dd"),
            "s2_reference_date": s2_flood.date().format("YYYY-MM-dd"),
            "mndwi_water_proportion": prop_air_valid_clear_sky,
            "roi_area_km2": roi_area_km2,
            "enl_raw": _compute_enl(s1_raw_db),
            "enl_med": _compute_enl(s1_med_db),
            "enl_lee": _compute_enl(s1_lee_db),
            "th_raw": th_raw,
            "th_med": th_med,
            "th_lee": th_lee,
            "hist_raw": hist_raw,
            "hist_med": hist_med,
            "hist_lee": hist_lee,
            "metrics": ee.Dictionary(
                {
                    code: _eval_pixel_metrics(img)
                    for code, img in config_images.items()
                }
            ),
        }
    ).getInfo()

    raw_metrics: dict[str, dict[str, Any]] = batch_payload.get("metrics", {})

    # 2. Hitung Connected Components secara berurutan (100% aman dari race httplib2)
    if cfg.compute_connected_components:
        codes = list(config_images.keys())
        for idx, code in enumerate(codes, start=1):
            _notify(
                0.30 + 0.45 * (idx / len(codes)),
                f"Menghitung Connected Components {code} ({idx}/{len(codes)})...",
            )
            img = config_images[code]
            try:
                pred = img.updateMask(clear_sky_mask).unmask(0)
                vec = pred.selfMask().reduceToVectors(
                    geometry=roi,
                    scale=10,
                    geometryType="polygon",
                    eightConnected=False,
                    maxPixels=1e10,
                )
                raw_metrics[code]["connected_components"] = vec.size().getInfo()
            except Exception:  # noqa: BLE001
                raw_metrics[code]["connected_components"] = None
    else:
        for code in config_images:
            raw_metrics[code]["connected_components"] = None

    # 3. Hasilkan Tile URLs secara berurutan (aman & deterministik)
    tile_urls: dict[str, str] = {}
    if cfg.include_tile_urls:
        _notify(0.80, "Membuat tile layer peta GEE...")
        tile_jobs: list[tuple[str, Any, dict[str, Any]]] = [
            ("s1_raw", s1_raw_db, {"min": -25, "max": 0}),
            ("s1_median", s1_med_db, {"min": -25, "max": 0}),
            ("s1_lee", s1_lee_db, {"min": -25, "max": 0}),
            (
                "ref_mndwi",
                ref_flood.selfMask(),
                {"palette": [MAP_LAYER_SPECS["ref_mndwi"].color_hex]},
            ),
        ] + [
            (code, img.selfMask(), {"palette": [MAP_LAYER_SPECS[code].color_hex]})
            for code, img in config_images.items()
        ]

        for idx, (layer_key, ee_img, vis) in enumerate(tile_jobs, start=1):
            _notify(
                0.80 + 0.19 * (idx / len(tile_jobs)),
                f"Menyiapkan layer peta {layer_key} ({idx}/{len(tile_jobs)})...",
            )
            tile_urls[layer_key] = _build_tile_url(ee_img, vis)
    else:
        _notify(0.99, "Melewati pembuatan tile layer peta GEE (include_tile_urls=False).")

    win_size = cfg.speckle_radius * 2 + 1
    se_size = cfg.morph_radius * 2 + 1
    # Normalisasi nama filter & morfologi ke label standar agar kompatibel dengan selector
    std_specs = [
        ("Tanpa Filter (Raw GRD)", "Tanpa Morfologi", "K1"),
        ("Tanpa Filter (Raw GRD)", "Morphological Opening (3x3)", "K2"),
        ("Tanpa Filter (Raw GRD)", "Morphological Closing (3x3)", "K3"),
        ("Median Filter (5x5)", "Tanpa Morfologi", "K4"),
        ("Median Filter (5x5)", "Morphological Opening (3x3)", "K5"),
        ("Median Filter (5x5)", "Morphological Closing (3x3)", "K6"),
        ("Refined Lee Filter (5x5)", "Tanpa Morfologi", "K7"),
        ("Refined Lee Filter (5x5)", "Morphological Opening (3x3)", "K8"),
        ("Refined Lee Filter (5x5)", "Morphological Closing (3x3)", "K9"),
    ]

    k1_k9_rows = []
    for sp_label, mo_label, code in std_specs:
        m = raw_metrics.get(code, {})
        k1_k9_rows.append(
            {
                "code": code,
                "filter_speckle": sp_label,
                "morphology": mo_label,
                "precision": m.get("precision"),
                "recall": m.get("recall"),
                "f1_score": m.get("f1_score"),
                "iou": m.get("iou"),
                "flood_area_km2": m.get("flood_area_km2"),
                "connected_components": m.get("connected_components"),
                "note": MAP_LAYER_SPECS[code].description,
            }
        )

    def _parse_hist(raw_hist: list[list[float]]) -> dict[str, list[float]]:
        width = (H_MAX - H_MIN) / H_BUCKET
        return {
            "bins": [float(row[0]) + width / 2.0 for row in raw_hist],
            "counts": [float(row[1]) for row in raw_hist],
        }

    return {
        "source": "live_gee",
        "metadata": {
            "s1_flood_date": batch_payload.get("s1_flood_date"),
            "s1_preflood_period": f"{cfg.preflood_start} s.d. {cfg.preflood_end}",
            "s2_reference_date": batch_payload.get("s2_reference_date"),
            "mndwi_water_proportion": batch_payload.get("mndwi_water_proportion"),
            "mndwi_water_proportion_valid_clear_sky": batch_payload.get(
                "mndwi_water_proportion"
            ),
            "mndwi_water_proportion_scope": "valid_mask_and_clear_sky_mask (area valid bebas awan)",
            "otsu_min_water_proportion": 0.10,
            "roi_area_km2": batch_payload.get("roi_area_km2"),
            "roi_bbox": list(cfg.roi_bounds),
            "speckle_window": f"{win_size}×{win_size}",
            "morph_se": f"{se_size}×{se_size}",
        },
        "enl_results": [
            {
                "filter_key": "Tanpa Filter (Raw GRD)",
                "label": "Tanpa Filter (Raw GRD)",
                "window": "—",
                "enl": batch_payload.get("enl_raw"),
                "visual_note": "Citra mentah tanpa peredaman speckle.",
                "verification_status": "Live GEE",
            },
            {
                "filter_key": "Median Filter (5x5)",
                "label": "Median Filter",
                "window": f"{win_size} × {win_size}",
                "enl": batch_payload.get("enl_med"),
                "visual_note": "Area homogen halus, tepi objek cenderung membulat.",
                "verification_status": "Live GEE",
            },
            {
                "filter_key": "Refined Lee Filter (5x5)",
                "label": "Refined Lee Filter",
                "window": f"{win_size} × {win_size}",
                "enl": batch_payload.get("enl_lee"),
                "visual_note": "Lee adaptif non-direksional menjaga ketajaman tepi.",
                "verification_status": "Live GEE",
            },
        ],
        "otsu_thresholds": [
            {
                "config_code": "K1",
                "filter_key": "Tanpa Filter (Raw GRD)",
                "condition": "K1 — Tanpa Filter (Raw)",
                "threshold_db": batch_payload.get("th_raw"),
            },
            {
                "config_code": "K4",
                "filter_key": "Median Filter (5x5)",
                "condition": f"K4 — Median Filter {win_size}×{win_size}",
                "threshold_db": batch_payload.get("th_med"),
            },
            {
                "config_code": "K7",
                "filter_key": "Refined Lee Filter (5x5)",
                "condition": f"K7 — Refined Lee Filter {win_size}×{win_size}",
                "threshold_db": batch_payload.get("th_lee"),
            },
        ],
        "histograms": {
            "Tanpa Filter (Raw GRD)": _parse_hist(batch_payload.get("hist_raw", [])),
            "Median Filter (5x5)": _parse_hist(batch_payload.get("hist_med", [])),
            "Refined Lee Filter (5x5)": _parse_hist(batch_payload.get("hist_lee", [])),
        },
        "k1_k9_metrics": k1_k9_rows,
        "tile_urls": tile_urls,
    }
