"""Pipeline Google Earth Engine dinamis untuk segmentasi banjir Sentinel-1 SAR (K1-K9).

Menghitung secara langsung dari GEE:
1. Akuisisi Sentinel-1 IW GRD (VV), Sentinel-1 pra-banjir, SRTM, dan Sentinel-2 MNDWI.
2. Masking lereng (< 5°) & air permanen pra-banjir (< -16 dB).
3. Konversi dB <-> linear, Median Filter, & Lee Adaptif (pendekatan Refined Lee) pada skala linear.
4. Equivalent Number of Looks (ENL) pada kandidat zona homogen beserta diagnostik mean/stdDev dB.
5. Proporsi air referensi pada area bebas awan (dan pembanding total ROI).
6. Histogram tetap (-30 s.d. 5 dB, 350 bucket) & Global Otsu Thresholding.
7. Operasi Morfologi Opening & Closing untuk seluruh kombinasi K1-K9.
8. Metrik Precision, Recall, F1-Score, IoU, Luas Banjir (km²), Connected Components,
   serta Tile URLs (termasuk outline kandidat zona ENL & peta error 3 warna TP/FP/FN).
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.config.constants import (
    DATA_FILE,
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
    LEE_FILTER_LABEL,
    MAP_LAYER_SPECS,
    ROI_BOUNDS,
)

CONFUSION_PALETTE: list[str] = ["#00C853", "#FF1744", "#FFD600"]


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
                try:
                    ee.Initialize()
                except Exception:
                    raise project_exc
        return True, f"Terhubung ke Google Earth Engine (project: {resolved_project})."
    except Exception as exc:  # noqa: BLE001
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
    """Lee Adaptif (pendekatan Refined Lee) non-direksional pada skala linear."""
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
    """Menghitung ambang batas Global Otsu dari output fixedHistogram."""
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


def _make_confusion_map(pred_img: Any, ref_eval: Any, clear_sky_mask: Any) -> Any:
    """Membuat peta error 3 warna: 1=TP (Hijau), 2=FP (Merah), 3=FN (Kuning)."""
    pred = pred_img.updateMask(clear_sky_mask).unmask(0)
    tp = pred.eq(1).And(ref_eval.eq(1)).multiply(1)
    fp = pred.eq(1).And(ref_eval.eq(0)).multiply(2)
    fn = pred.eq(0).And(ref_eval.eq(1)).multiply(3)
    return tp.add(fp).add(fn).selfMask().updateMask(clear_sky_mask)


def _build_tile_url(ee_img: Any, vis_params: dict[str, Any]) -> str:
    map_id = ee_img.getMapId(vis_params)
    return str(map_id["tile_fetcher"].url_format)


def run_gee_v6_pipeline(
    cfg: GeeRunConfig,
    progress_cb: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Menjalankan seluruh pipeline segmentasi banjir Sentinel-1 SAR di GEE secara dinamis."""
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

    # Proporsi air referensi: versi bebas awan (updateMask) dan pembanding total ROI
    prop_air_clear_sky = ref_flood.updateMask(clear_sky_mask).reduceRegion(
        reducer=ee.Reducer.mean(), geometry=roi, scale=10, maxPixels=1e9
    ).get("ref")
    prop_air_total_roi = ref_flood.reduceRegion(
        reducer=ee.Reducer.mean(), geometry=roi, scale=10, maxPixels=1e9
    ).get("ref")

    roi_area_km2 = roi.area(1).divide(1e6)

    # 3 kondisi speckle filter (skala linear)
    s1_raw_db = s1_flood.rename("VV_dB")
    s1_med_db = _apply_median_filter(s1_raw_db, cfg.speckle_radius)
    s1_lee_db = _apply_lee_filter(s1_raw_db, cfg.speckle_radius)

    # Diagnostik kualitas kandidat zona homogen ENL (target mean < -16 dB)
    enl_zone_diag = s1_raw_db.reduceRegion(
        reducer=ee.Reducer.mean().combine(
            reducer2=ee.Reducer.stdDev(), sharedInputs=True
        ),
        geometry=homogeneous_zone,
        scale=10,
        maxPixels=1e8,
    )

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

    # Segmentasi & 9 konfigurasi K1-K9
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

    _notify(0.15, "Menghitung ENL, Otsu, histogram, dan akurasi piksel K1-K9 di GEE...")
    batch_payload = ee.Dictionary(
        {
            "s1_flood_date": s1_flood.date().format("YYYY-MM-dd"),
            "s2_reference_date": s2_flood.date().format("YYYY-MM-dd"),
            "mndwi_water_proportion": prop_air_clear_sky,
            "mndwi_water_proportion_total_roi": prop_air_total_roi,
            "roi_area_km2": roi_area_km2,
            "enl_zone_mean_db": enl_zone_diag.get("VV_dB_mean"),
            "enl_zone_std_db": enl_zone_diag.get("VV_dB_stdDev"),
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

    # Hitung Connected Components secara berurutan (aman dari race httplib2)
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

    # Outline kuning kandidat zona homogen ENL & Peta Error 3 Warna (TP/FP/FN)
    enl_outline = ee.Image().byte().paint(
        featureCollection=ee.FeatureCollection([ee.Feature(homogeneous_zone)]),
        color=1,
        width=2,
    )
    err_vis = {"min": 1, "max": 3, "palette": CONFUSION_PALETTE}

    _notify(0.80, "Membuat tile layer peta GEE (termasuk Zona ENL & Peta Error 3 Warna)...")
    tile_jobs: list[tuple[str, Any, dict[str, Any]]] = (
        [
            ("enl_zone", enl_outline, {"palette": [MAP_LAYER_SPECS["enl_zone"].color_hex]}),
            ("s1_raw", s1_raw_db, {"min": -25, "max": 0}),
            ("s1_median", s1_med_db, {"min": -25, "max": 0}),
            ("s1_lee", s1_lee_db, {"min": -25, "max": 0}),
            (
                "ref_mndwi",
                ref_flood.selfMask(),
                {"palette": [MAP_LAYER_SPECS["ref_mndwi"].color_hex]},
            ),
        ]
        + [
            (code, img.selfMask(), {"palette": [MAP_LAYER_SPECS[code].color_hex]})
            for code, img in config_images.items()
        ]
        + [
            ("err_K1", _make_confusion_map(k1, ref_eval, clear_sky_mask), err_vis),
            ("err_K3", _make_confusion_map(k3, ref_eval, clear_sky_mask), err_vis),
            ("err_K5", _make_confusion_map(k5, ref_eval, clear_sky_mask), err_vis),
            ("err_K9", _make_confusion_map(k9, ref_eval, clear_sky_mask), err_vis),
        ]
    )

    tile_urls: dict[str, str] = {}
    for idx, (layer_key, ee_img, vis) in enumerate(tile_jobs, start=1):
        _notify(
            0.80 + 0.19 * (idx / len(tile_jobs)),
            f"Menyiapkan layer peta {layer_key} ({idx}/{len(tile_jobs)})...",
        )
        tile_urls[layer_key] = _build_tile_url(ee_img, vis)

    win_size = cfg.speckle_radius * 2 + 1
    se_size = cfg.morph_radius * 2 + 1

    std_specs = [
        ("Tanpa Filter (Raw GRD)", "Tanpa Morfologi", "K1"),
        ("Tanpa Filter (Raw GRD)", "Morphological Opening (3x3)", "K2"),
        ("Tanpa Filter (Raw GRD)", "Morphological Closing (3x3)", "K3"),
        ("Median Filter (5x5)", "Tanpa Morfologi", "K4"),
        ("Median Filter (5x5)", "Morphological Opening (3x3)", "K5"),
        ("Median Filter (5x5)", "Morphological Closing (3x3)", "K6"),
        (LEE_FILTER_LABEL, "Tanpa Morfologi", "K7"),
        (LEE_FILTER_LABEL, "Morphological Opening (3x3)", "K8"),
        (LEE_FILTER_LABEL, "Morphological Closing (3x3)", "K9"),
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
            "mndwi_water_proportion_total_roi": batch_payload.get(
                "mndwi_water_proportion_total_roi"
            ),
            "otsu_min_water_proportion": 0.10,
            "roi_area_km2": batch_payload.get("roi_area_km2"),
            "roi_bbox": list(cfg.roi_bounds),
            "homogeneous_zone_bbox": list(cfg.homogeneous_bounds),
            "enl_zone_mean_db": batch_payload.get("enl_zone_mean_db"),
            "enl_zone_std_db": batch_payload.get("enl_zone_std_db"),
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
                "verification_status": "Live GEE (cek diagnostik zona ENL)",
            },
            {
                "filter_key": "Median Filter (5x5)",
                "label": "Median Filter",
                "window": f"{win_size} × {win_size}",
                "enl": batch_payload.get("enl_med"),
                "visual_note": "Area homogen halus, tepi objek cenderung membulat.",
                "verification_status": "Live GEE (cek diagnostik zona ENL)",
            },
            {
                "filter_key": LEE_FILTER_LABEL,
                "label": "Lee Adaptif (pendekatan Refined Lee)",
                "window": f"{win_size} × {win_size}",
                "enl": batch_payload.get("enl_lee"),
                "visual_note": "Lee adaptif MMSE non-direksional menjaga ketajaman tepi.",
                "verification_status": "Live GEE (cek diagnostik zona ENL)",
            },
        ],
        "otsu_thresholds": [
            {
                "config_code": "K1",
                "filter_key": "Tanpa Filter (Raw GRD)",
                "condition": "K1 – Tanpa Filter (Raw)",
                "threshold_db": batch_payload.get("th_raw"),
            },
            {
                "config_code": "K4",
                "filter_key": "Median Filter (5x5)",
                "condition": f"K4 – Median Filter {win_size}×{win_size}",
                "threshold_db": batch_payload.get("th_med"),
            },
            {
                "config_code": "K7",
                "filter_key": LEE_FILTER_LABEL,
                "condition": f"K7 – Lee Adaptif (pendekatan Refined Lee) {win_size}×{win_size}",
                "threshold_db": batch_payload.get("th_lee"),
            },
        ],
        "histograms": {
            "Tanpa Filter (Raw GRD)": _parse_hist(batch_payload.get("hist_raw", [])),
            "Median Filter (5x5)": _parse_hist(batch_payload.get("hist_med", [])),
            LEE_FILTER_LABEL: _parse_hist(batch_payload.get("hist_lee", [])),
        },
        "k1_k9_metrics": k1_k9_rows,
        "tile_urls": tile_urls,
    }


def export_results_to_json(
    results: dict[str, Any],
    output_path: Path = DATA_FILE,
) -> Path:
    """Menyimpan hasil satu run ke file JSON (tanpa tile URL sementara)."""
    payload = {k: v for k, v in results.items() if k != "tile_urls"}
    payload["source"] = "gee_live_export"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return output_path


def _check_reproduction_guard(results: dict[str, Any]) -> tuple[bool, list[str]]:
    """Memeriksa kesesuaian ambang Otsu & F1 K3 terhadap run JS baseline sebelum menimpa JSON."""
    warnings: list[str] = []
    th_map = {row["config_code"]: row["threshold_db"] for row in results["otsu_thresholds"]}
    expected_th = {"K1": -13.85, "K4": -14.05, "K7": -13.75}
    for code, exp in expected_th.items():
        actual = th_map.get(code)
        if actual is None or abs(actual - exp) > 0.15:
            warnings.append(f"Threshold {code} meleset: {actual} dB (baseline {exp} dB)")

    k3_row = next((r for r in results["k1_k9_metrics"] if r["code"] == "K3"), None)
    k3_f1 = k3_row.get("f1_score") if k3_row else None
    if k3_f1 is None or abs(k3_f1 - 0.605) > 0.01:
        warnings.append(f"F1 K3 meleset: {k3_f1} (baseline ~0.605)")

    mean_db = results["metadata"].get("enl_zone_mean_db")
    if mean_db is None or mean_db >= -16.0:
        warnings.append(f"Mean dB zona ENL = {mean_db} dB (belum < -16.0 dB; geser kandidat zona)")

    return (len(warnings) == 0), warnings


if __name__ == "__main__":
    ok, msg = initialize_gee()
    print(msg)
    if not ok:
        raise SystemExit(1)

    res = run_gee_v6_pipeline(
        GeeRunConfig(),
        progress_cb=lambda frac, txt: print(f"[{int(frac * 100):3d}%] {txt}"),
    )
    meta = res["metadata"]
    print("\n=== RINGKASAN HASIL RUN PIPELINE GEE ===")
    print(f"Proporsi air bebas awan : {meta['mndwi_water_proportion']:.4f}")
    print(f"Proporsi air total ROI  : {meta['mndwi_water_proportion_total_roi']:.4f}")
    print(
        f"Diagnostik zona ENL     : mean = {meta['enl_zone_mean_db']:.2f} dB, "
        f"stdDev = {meta['enl_zone_std_db']:.2f} dB (target mean < -16 dB)"
    )
    for row in res["otsu_thresholds"]:
        print(f"  Otsu {row['config_code']}: {row['threshold_db']:.2f} dB")
    for row in res["enl_results"]:
        print(f"  ENL {row['label']}: {row['enl']:.4f}")

    print("\nKode | Precision | Recall |   F1   |  IoU   | Luas (km2) |   CC")
    for m in res["k1_k9_metrics"]:
        print(
            f"{m['code']:4s} | {m['precision']:9.4f} | {m['recall']:6.4f} | "
            f"{m['f1_score']:6.4f} | {m['iou']:6.4f} | {m['flood_area_km2']:10.2f} | "
            f"{m['connected_components']}"
        )

    passed, issues = _check_reproduction_guard(res)
    if passed:
        saved = export_results_to_json(res, DATA_FILE)
        print(f"\n[OK] Cek reproduksi & diagnostik ENL lolos. Baseline diperbarui: {saved}")
    else:
        candidate_path = DATA_FILE.with_name("experiment_results_candidate.json")
        saved = export_results_to_json(res, candidate_path)
        print("\n[PERLU CEK] JSON baseline lama TIDAK ditimpa karena ada temuan berikut:")
        for item in issues:
            print(f"  - {item}")
        print(f"Hasil run disimpan terpisah untuk inspeksi ke: {saved}")