"""Master reproducible GEE experiment runner for SINTA 2 revision (Tubes PCD Kelompok 6).

Addresses Reviewer Comments #0 through #12 in a single documented execution:
- Unified EPSG:32749 (UTM 49S) 10 m grid, bilinear B11 (20m->10m) & Landsat (30m->10m) resampling
- Symmetric valid_mask (SRTM slope < 5 deg & orbit-matched pre-flood perm water >= -16 dB)
  applied to reference, Otsu histogram, and post-morphology predictions
- 4 Cross-Acquisition Pairs:
    Scene 1: S1 2024-03-15 (Desc 76) vs S2 2024-03-23 (dt = -7.2 d, pre-breach lag diagnosis)
    Scene 2: S1 2024-03-19 (Asc 127) vs S2 2024-03-23 (dt = -3.7 d, post-breach peak)
    Scene 3: S1 2024-03-27 (Desc 76) vs Landsat-9 2024-03-26 (dt = +1.8 d, near-coincident same orbit)
    Scene 4: S1 2024-04-12 (Asc 127) vs S2 2024-04-12 (dt = +8.0 h, same-day recession)
- 9 Factorial Configurations (K1-K9) + 2 Replicable Comparators:
    C1: Edge Otsu (Markert et al., 2020) on Local Adaptive Lee 5x5
    C2: Area-Based Post-Processing (Patch Removal + Hole Filling < 50 px, Travert et al., 2026)
- Full confusion matrix (TP, FP, FN, TN, denominator pixels), Precision, Recall, F1, IoU, OA, Kappa
- Boundary preservation metrics (BF1_1px, BF1_2px, BPrec_2px, BRec_2px) to directly test H1
- Connectivity metrics: 4-conn & 8-conn polygon counts + component size distribution (LCR, median, specks)
- 3 Corridor Sub-ROIs (Pantura Road, Sungai Wulan Breach/Embankment, Northern Agricultural Channels)
- Blind multi-ROI ENL calibration (selected strictly from optical S2+L9 without viewing SAR filters)
- Physical backscatter (VV dB) verification of Scene 1 FN blocks & SE FP corridor + stable-area test
- MNDWI threshold sensitivity (-0.10, -0.05, 0.00, +0.05, Otsu-MNDWI) & rank stability
- Permanent-water mask sensitivity (-15, -16, -17, -18 dB & JRC GSW >= 80%)
- Kernel size sensitivity (3x3, 5x5, 7x7) for Median & Local Adaptive Lee + Closing
- Independent ESA WorldCover 2021 stratified land-cover check (Water, Cropland, Built-up)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import ee
import numpy as np
from scipy.stats import spearmanr

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "runs" / "sinta2_2026-12-18"
CKPT_PATH = OUTPUT_DIR / "checkpoint.json"


def ee_get(obj: Any, label: str = "", retries: int = 6) -> Any:
    """Robust .getInfo() with exponential backoff against transient DNS/Wi-Fi or GEE timeouts."""
    delays = [5, 10, 20, 30, 45, 60]
    for attempt in range(retries):
        try:
            return obj.getInfo()
        except Exception as exc:
            msg = str(exc)
            # Don't waste retries on deterministic schema/asset/argument errors
            if any(k in msg for k in ("not found", "No band named", "Invalid argument", "Pattern")):
                raise
            if attempt == retries - 1:
                raise
            wait_s = delays[min(attempt, len(delays) - 1)]
            print(f"    [Retry {attempt+1}/{retries-1}] {label}: {type(exc).__name__}: {msg[:140]} -> waiting {wait_s}s...", flush=True)
            time.sleep(wait_s)


def _load_ckpt() -> dict[str, Any]:
    if CKPT_PATH.exists():
        try:
            return json.loads(CKPT_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_ckpt(state: dict[str, Any]) -> None:
    tmp = CKPT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(CKPT_PATH)

GEE_PROJECT = "pratubes"
CRS = "EPSG:32749"
SCALE = 10
ROI_BOUNDS = [110.68, -6.90, 110.82, -6.79]
H_MIN, H_MAX, H_BUCKET = -30.0, 5.0, 350

# Named corridor sub-ROIs for direct H1 edge & corridor continuity validation (#5, #6, #8)
CORRIDOR_SUBROIS = {
    "Pantura_Corridor": {
        "label": "Pantura National Road Corridor (Karanganyar-Gajah)",
        "bounds": [110.71, -6.88, 110.79, -6.82],
    },
    "Wulan_Embankment": {
        "label": "Sungai Wulan Embankment & Eastern Channel Corridor",
        "bounds": [110.76, -6.89, 110.82, -6.83],
    },
    "North_Irrigation": {
        "label": "Northern Agricultural Drainage & Paddy Network",
        "bounds": [110.68, -6.84, 110.76, -6.79],
    },
}

SCENES = [
    {
        "scene_key": "Scene1_Mar15_S2",
        "label": "Scene 1 (2024-03-15 Desc vs S2 2024-03-23, dt=-7.2d)",
        "s1_id": "COPERNICUS/S1_GRD/S1A_IW_GRDH_1SDV_20240315T221739_20240315T221804_052998_066A91_7AD8",
        "pass": "DESCENDING",
        "rel_orbit": 76,
        "ref_sensor": "S2",
        "ref_id": "COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN",
        "dt_days": -7.2,
    },
    {
        "scene_key": "Scene2_Mar19_S2",
        "label": "Scene 2 (2024-03-19 Asc vs S2 2024-03-23, dt=-3.7d)",
        "s1_id": "COPERNICUS/S1_GRD/S1A_IW_GRDH_1SDV_20240319T105853_20240319T105921_053049_066C9A_0E6E",
        "pass": "ASCENDING",
        "rel_orbit": 127,
        "ref_sensor": "S2",
        "ref_id": "COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN",
        "dt_days": -3.7,
    },
    {
        "scene_key": "Scene3_Mar27_L9",
        "label": "Scene 3 (2024-03-27 Desc vs L9 2024-03-26, dt=+1.8d)",
        "s1_id": "COPERNICUS/S1_GRD/S1A_IW_GRDH_1SDV_20240327T221739_20240327T221804_053173_067146_068A",
        "pass": "DESCENDING",
        "rel_orbit": 76,
        "ref_sensor": "L9",
        "ref_id": "LANDSAT/LC09/C02/T1_L2/LC09_120065_20240326",
        "dt_days": 1.8,
    },
    {
        "scene_key": "Scene4_Apr12_S2",
        "label": "Scene 4 (2024-04-12 Asc vs S2 2024-04-12, dt=+0.33d / 8h)",
        "s1_id": "COPERNICUS/S1_GRD/S1A_IW_GRDH_1SDV_20240412T105852_20240412T105921_053399_067A25_A155",
        "pass": "ASCENDING",
        "rel_orbit": 127,
        "ref_sensor": "S2",
        "ref_id": "COPERNICUS/S2_SR_HARMONIZED/20240412T023531_20240412T025006_T49MDN",
        "dt_days": 0.33,
    },
]


def to_linear(img_db: ee.Image) -> ee.Image:
    return ee.Image(10.0).pow(img_db.divide(10.0)).rename("VV_lin")


def to_db(img_lin: ee.Image) -> ee.Image:
    return img_lin.max(1e-10).log10().multiply(10.0).rename("VV_dB")


def apply_median_linear(img_db: ee.Image, radius: int = 2) -> ee.Image:
    lin = to_linear(img_db)
    return to_db(lin.focal_median(radius, "square", "pixels"))


def apply_local_adaptive_lee(img_db: ee.Image, radius: int = 2, enl_nom: float = 4.4) -> ee.Image:
    """Non-directional Local Adaptive Lee MMSE filter on linear intensity."""
    lin = to_linear(img_db)
    kernel = ee.Kernel.square(radius, "pixels")
    mean = lin.reduceNeighborhood(reducer=ee.Reducer.mean(), kernel=kernel)
    variance = lin.reduceNeighborhood(reducer=ee.Reducer.variance(), kernel=kernel)
    sigma_v2 = 1.0 / enl_nom
    var_r = variance.subtract(mean.pow(2).multiply(sigma_v2)).divide(1.0 + sigma_v2).max(0)
    weight = var_r.divide(variance.max(1e-10)).min(1.0).max(0.0)
    filtered_lin = mean.add(weight.multiply(lin.subtract(mean)))
    return to_db(filtered_lin)


def otsu_from_fixed_histogram(h_arr: Any, h_min: float, h_max: float, h_bucket: int) -> ee.Number:
    arr = ee.Array(h_arr)
    bin_width = (h_max - h_min) / float(h_bucket)
    means = arr.slice(1, 0, 1).project([0]).add(bin_width / 2.0)
    counts = arr.slice(1, 1, 2).project([0])
    size = means.length().get([0])
    total = ee.Number(counts.reduce(ee.Reducer.sum(), [0]).get([0]))
    total_sum = ee.Number(means.multiply(counts).reduce(ee.Reducer.sum(), [0]).get([0]))
    indices = ee.List.sequence(1, size)

    def _bss(i):
        idx = ee.Number(i)
        a_counts = counts.slice(0, 0, idx)
        a_count = ee.Number(a_counts.reduce(ee.Reducer.sum(), [0]).get([0]))
        a_mean = ee.Number(
            means.slice(0, 0, idx).multiply(a_counts).reduce(ee.Reducer.sum(), [0]).get([0])
        ).divide(a_count.max(1e-9))
        b_count = total.subtract(a_count)
        b_mean = total_sum.subtract(a_count.multiply(a_mean)).divide(b_count.max(1e-9))
        return a_count.multiply(b_count).multiply(a_mean.subtract(b_mean).pow(2)).divide(total.pow(2).max(1e-9))

    bss = indices.map(_bss)
    return ee.Number(means.sort(bss).get([-1]))


def apply_opening(bin_img: ee.Image, valid_mask: ee.Image, radius: int = 1) -> ee.Image:
    return (
        bin_img.focal_min(radius, "square", "pixels")
        .focal_max(radius, "square", "pixels")
        .And(valid_mask)
        .rename("flood")
    )


def apply_closing(bin_img: ee.Image, valid_mask: ee.Image, radius: int = 1) -> ee.Image:
    return (
        bin_img.focal_max(radius, "square", "pixels")
        .focal_min(radius, "square", "pixels")
        .And(valid_mask)
        .rename("flood")
    )


def apply_area_postproc(bin_img: ee.Image, valid_mask: ee.Image, min_pixels: int = 50) -> ee.Image:
    """Comparator C2: Patch Removal (<50 px) + Hole Filling (<50 px) per Travert et al. (2026)."""
    # 1. Remove isolated flood patches < min_pixels
    patch_sizes = bin_img.selfMask().connectedPixelCount(min_pixels + 10, False)
    cleaned = bin_img.And(patch_sizes.gte(min_pixels)).unmask(0)
    # 2. Fill interior non-flood holes < min_pixels
    inv = cleaned.Not()
    hole_sizes = inv.selfMask().connectedPixelCount(min_pixels + 10, False)
    filled = cleaned.Or(inv.And(hole_sizes.lt(min_pixels)).unmask(0))
    return filled.And(valid_mask).rename("flood")


def compute_edge_otsu(img_db: ee.Image, valid_mask: ee.Image, roi: ee.Geometry) -> tuple[ee.Number, ee.Image]:
    """Comparator C1: Edge Otsu (Markert et al., 2020) — localized bimodal histogram near water/land edges."""
    coarse = img_db.lt(-15.0).And(valid_mask).toFloat()
    canny = ee.Algorithms.CannyEdgeDetector(coarse, threshold=0.5, sigma=1.0)
    # Buffer edges by 50 m (5 pixels) to sample balanced water/land transition zone
    edge_zone = canny.gt(0).focal_max(5, "square", "pixels").And(valid_mask)
    hist_dict = img_db.updateMask(edge_zone).reduceRegion(
        reducer=ee.Reducer.fixedHistogram(H_MIN, H_MAX, H_BUCKET),
        geometry=roi,
        crs=CRS,
        scale=SCALE,
        maxPixels=1e9,
    )
    th = otsu_from_fixed_histogram(hist_dict.values().get(0), H_MIN, H_MAX, H_BUCKET)
    pred = img_db.lt(th).And(valid_mask).rename("flood")
    return th, pred


def build_optical_reference(
    ref_sensor: str, ref_id: str, roi: ee.Geometry, mndwi_thresh: float = 0.0
) -> dict[str, Any]:
    """Build uniform EPSG:32749 10m optical MNDWI reference & clear-sky mask."""
    img = ee.Image(ref_id)
    if ref_sensor == "S2":
        scl = img.select("SCL").reproject(CRS, None, SCALE)
        clear = (
            scl.mask()
            .And(scl.neq(0))
            .And(scl.neq(1))
            .And(scl.neq(3))
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .rename("clear")
        )
        b3 = img.select("B3").reproject(CRS, None, SCALE)
        # Explicit bilinear resampling of B11 (20m -> 10m grid) per Comment #3
        b11 = img.select("B11").resample("bilinear").reproject(CRS, None, SCALE)
        mndwi = b3.subtract(b11).divide(b3.add(b11)).rename("MNDWI")
        meta = {
            "ref_sensor": "Sentinel-2 SR Harmonized",
            "ref_id": ref_id,
            "ref_date": img.date().format("YYYY-MM-dd HH:mm:ss"),
            "tile_cloud_pct": img.get("CLOUDY_PIXEL_PERCENTAGE"),
            "b11_resampling": "bilinear (20 m -> 10 m, EPSG:32749)",
            "scl_excluded_classes": [0, 1, 3, 8, 9, 10],
        }
    else:
        qa = img.select("QA_PIXEL").reproject(CRS, None, SCALE)
        clear = (
            qa.mask()
            .And(qa.bitwiseAnd(1 << 1).eq(0))
            .And(qa.bitwiseAnd(1 << 2).eq(0))
            .And(qa.bitwiseAnd(1 << 3).eq(0))
            .And(qa.bitwiseAnd(1 << 4).eq(0))
            .rename("clear")
        )
        # Explicit bilinear resampling of Landsat-9 30m bands -> 10m EPSG:32749 grid
        g = img.select("SR_B3").multiply(0.0000275).add(-0.2).resample("bilinear").reproject(CRS, None, SCALE)
        sw = img.select("SR_B6").multiply(0.0000275).add(-0.2).resample("bilinear").reproject(CRS, None, SCALE)
        mndwi = g.subtract(sw).divide(g.add(sw)).rename("MNDWI")
        meta = {
            "ref_sensor": "Landsat-9 OLI-2 C2 L2",
            "ref_id": ref_id,
            "ref_date": img.date().format("YYYY-MM-dd HH:mm:ss"),
            "tile_cloud_pct": img.get("CLOUD_COVER"),
            "b11_resampling": "bilinear (30 m -> 10 m, EPSG:32749)",
            "qa_excluded_bits": [1, 2, 3, 4],
        }

    water = mndwi.gt(mndwi_thresh).rename("ref")
    return {"mndwi": mndwi.clip(roi), "clear": clear.clip(roi), "water": water.clip(roi), "meta": meta}


def evaluate_binary_map(
    pred_img: ee.Image,
    ref_img: ee.Image,
    eval_mask: ee.Image,
    roi: ee.Geometry,
) -> ee.Dictionary:
    """Compute full confusion matrix (TP/FP/FN/TN), accuracy metrics, areas, and Boundary F1 (1px & 2px)."""
    pred_e = pred_img.updateMask(eval_mask).unmask(0)
    ref_e = ref_img.updateMask(eval_mask).unmask(0)
    in_eval = eval_mask.unmask(0).eq(1)

    tp_img = pred_e.eq(1).And(ref_e.eq(1)).And(in_eval).rename("TP")
    fp_img = pred_e.eq(1).And(ref_e.eq(0)).And(in_eval).rename("FP")
    fn_img = pred_e.eq(0).And(ref_e.eq(1)).And(in_eval).rename("FN")
    tn_img = pred_e.eq(0).And(ref_e.eq(0)).And(in_eval).rename("TN")

    # Area strictly on valid clear-sky evaluation intersection AND on full ROI
    area_valid_km2 = pred_e.And(in_eval).multiply(ee.Image.pixelArea()).divide(1e6).rename("AreaValidKm2")
    area_roi_km2 = pred_img.unmask(0).multiply(ee.Image.pixelArea()).divide(1e6).rename("AreaRoiKm2")

    # Morphological 1-pixel boundaries inside eval_mask for Boundary F1-Score (BF1 at 1px=10m & 2px=20m)
    pred_b = pred_e.focal_max(1, "square", "pixels").subtract(pred_e.focal_min(1, "square", "pixels")).gt(0).And(in_eval)
    ref_b = ref_e.focal_max(1, "square", "pixels").subtract(ref_e.focal_min(1, "square", "pixels")).gt(0).And(in_eval)

    # 1-pixel (10m) and 2-pixel (20m, matching SAR effective resolution) boundary tolerance
    pred_b_d1 = pred_b.focal_max(1, "square", "pixels")
    ref_b_d1 = ref_b.focal_max(1, "square", "pixels")
    pred_b_d2 = pred_b.focal_max(2, "square", "pixels")
    ref_b_d2 = ref_b.focal_max(2, "square", "pixels")

    bp1_hit = pred_b.And(ref_b_d1).rename("BP1_hit")
    br1_hit = ref_b.And(pred_b_d1).rename("BR1_hit")
    bp2_hit = pred_b.And(ref_b_d2).rename("BP2_hit")
    br2_hit = ref_b.And(pred_b_d2).rename("BR2_hit")
    pb_tot = pred_b.rename("PB_tot")
    rb_tot = ref_b.rename("RB_tot")

    stacked = ee.Image.cat([
        tp_img, fp_img, fn_img, tn_img,
        area_valid_km2, area_roi_km2,
        bp1_hit, br1_hit, bp2_hit, br2_hit, pb_tot, rb_tot
    ])
    sums = stacked.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=roi,
        crs=CRS,
        scale=SCALE,
        maxPixels=1e9,
    )

    tp = ee.Number(sums.get("TP"))
    fp = ee.Number(sums.get("FP"))
    fn = ee.Number(sums.get("FN"))
    tn = ee.Number(sums.get("TN"))
    total_n = tp.add(fp).add(fn).add(tn)

    prec = tp.divide(tp.add(fp).max(1e-9))
    rec = tp.divide(tp.add(fn).max(1e-9))
    f1 = tp.multiply(2).divide(tp.multiply(2).add(fp).add(fn).max(1e-9))
    iou = tp.divide(tp.add(fp).add(fn).max(1e-9))
    oa = tp.add(tn).divide(total_n.max(1e-9))
    pe = (
        tp.add(fp).multiply(tp.add(fn)).add(fn.add(tn).multiply(fp.add(tn)))
    ).divide(total_n.pow(2).max(1e-9))
    kappa = oa.subtract(pe).divide(ee.Number(1.0).subtract(pe).max(1e-9))

    pb = ee.Number(sums.get("PB_tot")).max(1e-9)
    rb = ee.Number(sums.get("RB_tot")).max(1e-9)
    bp1 = ee.Number(sums.get("BP1_hit")).divide(pb)
    br1 = ee.Number(sums.get("BR1_hit")).divide(rb)
    bf1_1px = bp1.multiply(br1).multiply(2).divide(bp1.add(br1).max(1e-9))

    bp2 = ee.Number(sums.get("BP2_hit")).divide(pb)
    br2 = ee.Number(sums.get("BR2_hit")).divide(rb)
    bf1_2px = bp2.multiply(br2).multiply(2).divide(bp2.add(br2).max(1e-9))

    return ee.Dictionary({
        "tp": tp, "fp": fp, "fn": fn, "tn": tn, "n_eval_pixels": total_n,
        "precision": prec, "recall": rec, "f1": f1, "iou": iou, "oa": oa, "kappa": kappa,
        "area_valid_km2": ee.Number(sums.get("AreaValidKm2")),
        "area_roi_km2": ee.Number(sums.get("AreaRoiKm2")),
        "bf1_1px": bf1_1px, "bp2": bp2, "br2": br2, "bf1_2px": bf1_2px,
    })


def compute_connectivity_stats(
    pred_img: ee.Image, eval_mask: ee.Image, roi: ee.Geometry
) -> dict[str, Any]:
    """Compute 4-connected & 8-connected counts + component size distribution (Comment #6)."""
    pred_e = pred_img.updateMask(eval_mask).selfMask()

    vec4 = pred_e.reduceToVectors(
        geometry=roi, crs=CRS, scale=SCALE, geometryType="polygon",
        eightConnected=False, maxPixels=1e10
    )
    vec8 = pred_e.reduceToVectors(
        geometry=roi, crs=CRS, scale=SCALE, geometryType="polygon",
        eightConnected=True, maxPixels=1e10
    )

    def add_area(feat):
        return feat.set("area_m2", feat.geometry().area(1))

    vec4_a = vec4.map(add_area)
    areas_list = vec4_a.aggregate_array("area_m2")
    n4 = vec4.size()
    n8 = vec8.size()
    out = ee_get(ee.Dictionary({"n_cc_4": n4, "n_cc_8": n8, "areas_m2": areas_list}), "connectivity")
    areas = np.array(out["areas_m2"], dtype=float)
    if len(areas) > 0:
        tot_a = float(areas.sum())
        lcr_pct = float(areas.max() / tot_a * 100.0) if tot_a > 0 else 0.0
        med_ha = float(np.median(areas) / 1e4)
        mean_ha = float(np.mean(areas) / 1e4)
        specks_lt_5px = int(np.sum(areas < 500.0))  # < 5 pixels (500 m2)
        specks_pct = float(specks_lt_5px / len(areas) * 100.0)
    else:
        lcr_pct = med_ha = mean_ha = specks_pct = 0.0
        specks_lt_5px = 0

    return {
        "n_cc_4": int(out["n_cc_4"]),
        "n_cc_8": int(out["n_cc_8"]),
        "largest_comp_ratio_pct": round(lcr_pct, 2),
        "median_comp_ha": round(med_ha, 4),
        "mean_comp_ha": round(mean_ha, 4),
        "specks_lt_5px_count": specks_lt_5px,
        "specks_lt_5px_pct": round(specks_pct, 2),
    }


def select_blind_optical_enl_rois(roi: ee.Geometry) -> list[dict[str, Any]]:
    """Select 6 spatially independent 160m x 160m homogeneous open-water ROIs strictly from optical S2+L9 (NO SAR!)."""
    s2 = ee.Image("COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN").clip(roi)
    scl = s2.select("SCL")
    clear_s2 = scl.neq(0).And(scl.neq(1)).And(scl.neq(3)).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    b3 = s2.select("B3").reproject(CRS, None, SCALE)
    b4 = s2.select("B4").reproject(CRS, None, SCALE)
    b8 = s2.select("B8").reproject(CRS, None, SCALE)
    b11 = s2.select("B11").resample("bilinear").reproject(CRS, None, SCALE)
    mndwi_s2 = b3.subtract(b11).divide(b3.add(b11))
    ndvi_s2 = b8.subtract(b4).divide(b8.add(b4))
    # Pure optical open water interior (eroded 80m -> guarantees >=160m open water)
    s2_int = mndwi_s2.gt(0.45).And(ndvi_s2.lt(-0.10)).And(clear_s2).unmask(0).focal_min(80, "square", "meters").gt(0)

    l9 = ee.Image("LANDSAT/LC09/C02/T1_L2/LC09_120065_20240326").clip(roi)
    qa = l9.select("QA_PIXEL")
    clear_l9 = (
        qa.bitwiseAnd(1 << 1).eq(0).And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0)).And(qa.bitwiseAnd(1 << 4).eq(0))
    )
    g9 = l9.select("SR_B3").multiply(0.0000275).add(-0.2)
    sw9 = l9.select("SR_B6").multiply(0.0000275).add(-0.2)
    l9_int = g9.subtract(sw9).divide(g9.add(sw9)).gt(0.15).And(clear_l9).unmask(0).focal_min(60, "square", "meters").gt(0)

    blind_mask = s2_int.And(l9_int).rename("w").toByte()
    pts = ee_get(
        blind_mask.stratifiedSample(
            numPoints=0,
            classBand="w",
            region=roi,
            scale=30,
            seed=2026,
            classValues=[1],
            classPoints=[80],
            geometries=True,
        ),
        "blind_enl_sample",
    )["features"]

    selected = []
    for f in pts:
        lon, lat = f["geometry"]["coordinates"]
        if all(math.hypot((lon - s["lon"]) * 111.0, (lat - s["lat"]) * 111.0) >= 0.9 for s in selected):
            selected.append({"roi_id": f"ENL_ROI_{len(selected)+1}", "lon": round(lon, 5), "lat": round(lat, 5), "size_m": 160})
        if len(selected) >= 6:
            break
    return selected


def run_blind_enl_experiment(enl_rois: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate ENL on identical blind optical ROIs across Scenes 1, 2, and 3."""
    enl_out: dict[str, Any] = {"rois": enl_rois, "by_scene": {}}
    for sc in SCENES[:3]:  # Scene 1 (Mar 15), Scene 2 (Mar 19), Scene 3 (Mar 27)
        s1_vv = ee.Image(sc["s1_id"]).select("VV").reproject(CRS, None, SCALE)
        lin_raw = to_linear(s1_vv)
        lin_med = lin_raw.focal_median(2, "square", "pixels").rename("VV_lin")
        lin_lee = to_linear(apply_local_adaptive_lee(s1_vv, 2))

        scene_rows = []
        for rinfo in enl_rois:
            half = rinfo["size_m"] / 2.0
            box = ee.Geometry.Point([rinfo["lon"], rinfo["lat"]]).transform(CRS, 1).buffer(half).bounds(1, CRS)
            d = ee_get(
                ee.Dictionary({
                    "db": s1_vv.reduceRegion(ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), box, scale=SCALE, crs=CRS),
                    "raw": lin_raw.reduceRegion(ee.Reducer.mean().combine(ee.Reducer.variance(), sharedInputs=True).combine(ee.Reducer.count(), sharedInputs=True), box, scale=SCALE, crs=CRS),
                    "med": lin_med.reduceRegion(ee.Reducer.mean().combine(ee.Reducer.variance(), sharedInputs=True), box, scale=SCALE, crs=CRS),
                    "lee": lin_lee.reduceRegion(ee.Reducer.mean().combine(ee.Reducer.variance(), sharedInputs=True), box, scale=SCALE, crs=CRS),
                }),
                f"enl_{sc['scene_key']}_{rinfo['roi_id']}",
            )

            def _e(st):
                m, v = st.get("VV_lin_mean"), st.get("VV_lin_variance")
                return float(m * m / v) if (m and v and v > 0) else None

            scene_rows.append({
                "roi_id": rinfo["roi_id"],
                "center_lon": rinfo["lon"],
                "center_lat": rinfo["lat"],
                "size_m": rinfo["size_m"],
                "n_pixels": int(d["raw"].get("VV_lin_count") or 0),
                "raw_db_mean": d["db"].get("VV_mean"),
                "raw_db_std": d["db"].get("VV_stdDev"),
                "raw_lin_mean": d["raw"].get("VV_lin_mean"),
                "raw_lin_var": d["raw"].get("VV_lin_variance"),
                "med_lin_mean": d["med"].get("VV_lin_mean"),
                "med_lin_var": d["med"].get("VV_lin_variance"),
                "lee_lin_mean": d["lee"].get("VV_lin_mean"),
                "lee_lin_var": d["lee"].get("VV_lin_variance"),
                "enl_raw": _e(d["raw"]),
                "enl_med": _e(d["med"]),
                "enl_lee": _e(d["lee"]),
            })

        def _agg(key):
            vals = [x[key] for x in scene_rows if x[key] is not None]
            return {
                "mean": float(np.mean(vals)),
                "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
                "median": float(np.median(vals)),
                "min": float(np.min(vals)),
                "max": float(np.max(vals)),
            }

        enl_out["by_scene"][sc["scene_key"]] = {
            "patches": scene_rows,
            "summary": {"raw": _agg("enl_raw"), "median_5x5": _agg("enl_med"), "local_adaptive_lee_5x5": _agg("enl_lee")},
        }
    return enl_out


def main() -> int:
    start_ts = datetime.now().astimezone().isoformat(timespec="seconds")
    ee.Initialize(project=GEE_PROJECT)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    roi = ee.Geometry.Rectangle(ROI_BOUNDS)
    roi_buf = roi.buffer(250)  # Buffer 250 m for artifact-free 5x5/7x7 filtering (#5)

    print(f"=== MASTER SINTA 2 GEE EXPERIMENT RUN ({start_ts}) ===", flush=True)
    print(f"Project: {GEE_PROJECT} | CRS: {CRS} | Scale: {SCALE} m | ROI: {ROI_BOUNDS}", flush=True)

    # Pre-flood orbit-matched composites (Jan 2024) + SRTM slope (<5 deg)
    s1_pre_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(roi_buf)
        .filterDate("2024-01-01", "2024-02-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    pre_desc_col = s1_pre_col.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING"))
    pre_asc_col = s1_pre_col.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
    pre_medians = {
        "DESCENDING": pre_desc_col.select("VV").median().reproject(CRS, None, SCALE).clip(roi),
        "ASCENDING": pre_asc_col.select("VV").median().reproject(CRS, None, SCALE).clip(roi),
    }

    slope_mask = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003")).reproject(CRS, None, SCALE).lt(5.0).clip(roi)
    ckpt = _load_ckpt()
    if "roi_area_km2" in ckpt:
        roi_area_km2 = float(ckpt["roi_area_km2"])
    else:
        roi_area_km2 = float(ee_get(roi.area(1).divide(1e6), "roi_area"))
        ckpt["roi_area_km2"] = roi_area_km2
        _save_ckpt(ckpt)

    # Pre-flood metadata (IDs, incidence angles, mask areas)
    print("[1/7] Computing pre-flood metadata and mask areas...", flush=True)
    if "preflood_metadata" in ckpt:
        pre_meta = ckpt["preflood_metadata"]
        print("  (loaded from checkpoint)", flush=True)
    else:
        pre_meta = {}
        for pdir, col in [("DESCENDING", pre_desc_col), ("ASCENDING", pre_asc_col)]:
            ids = col.aggregate_array("system:index")
            ang = col.select("angle").mean().reduceRegion(
                ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), roi, scale=100, crs=CRS
            )
            pmask = pre_medians[pdir].lt(-16.0).Not()
            vmask = slope_mask.And(pmask)
            areas = ee.Image.cat([
                slope_mask.Not().multiply(ee.Image.pixelArea()).divide(1e6).rename("slope_excl_km2"),
                pmask.Not().multiply(ee.Image.pixelArea()).divide(1e6).rename("perm_water_excl_km2"),
                vmask.multiply(ee.Image.pixelArea()).divide(1e6).rename("valid_km2"),
            ]).reduceRegion(ee.Reducer.sum(), roi, scale=SCALE, crs=CRS, maxPixels=1e9)
            pre_meta[pdir] = ee_get(ee.Dictionary({"ids": ids, "angle": ang, "areas": areas}), f"pre_meta_{pdir}")
        ckpt["preflood_metadata"] = pre_meta
        _save_ckpt(ckpt)

    # Step 2: Blind Multi-ROI ENL Calibration (#1 Kritis)
    print("[2/7] Running blind optical multi-ROI ENL calibration...", flush=True)
    if "blind_enl" in ckpt:
        enl_results = ckpt["blind_enl"]
        enl_rois = enl_results["rois"]
        print("  (loaded from checkpoint)", flush=True)
    else:
        enl_rois = select_blind_optical_enl_rois(roi)
        enl_results = run_blind_enl_experiment(enl_rois)
        ckpt["blind_enl"] = enl_results
        _save_ckpt(ckpt)
    for sk, sdata in enl_results["by_scene"].items():
        sm = sdata["summary"]
        print(
            f"  ENL {sk} (N={len(enl_rois)} blind 160m ROIs): "
            f"Raw={sm['raw']['mean']:.2f}+/-{sm['raw']['std']:.2f}, "
            f"Med={sm['median_5x5']['mean']:.2f}+/-{sm['median_5x5']['std']:.2f}, "
            f"Lee={sm['local_adaptive_lee_5x5']['mean']:.2f}+/-{sm['local_adaptive_lee_5x5']['std']:.2f}",
            flush=True,
        )

    # Step 3: Run all 4 Cross-Acquisition Scenes (K1-K9 + C1 Edge Otsu + C2 Area Post-Proc)
    all_scenes_out: dict[str, Any] = ckpt.get("scenes", {})
    cached_scene_images: dict[str, dict[str, Any]] = {}

    print("[3/7] Running 4 Cross-Acquisition Scenes (9 factorial + 2 comparators each)...", flush=True)
    for sc in SCENES:
        sk = sc["scene_key"]
        s1_full = ee.Image(sc["s1_id"])
        s1_vv_buf = s1_full.select("VV").reproject(CRS, None, SCALE).clip(roi_buf)
        s1_raw = s1_vv_buf.clip(roi).rename("VV_dB")
        s1_med = apply_median_linear(s1_vv_buf, 2).clip(roi)
        s1_lee = apply_local_adaptive_lee(s1_vv_buf, 2).clip(roi)

        perm_water_mask = pre_medians[sc["pass"]].lt(-16.0).Not()
        valid_mask = slope_mask.And(perm_water_mask)

        opt = build_optical_reference(sc["ref_sensor"], sc["ref_id"], roi, mndwi_thresh=0.0)
        clear_mask = opt["clear"]
        eval_mask = valid_mask.And(clear_mask)
        ref_flood = opt["water"].And(valid_mask).rename("ref")

        # Otsu on valid_mask population (strictly consistent with evaluation domain!)
        def _otsu_and_hist(img_db):
            hd = img_db.updateMask(valid_mask).reduceRegion(
                reducer=ee.Reducer.fixedHistogram(H_MIN, H_MAX, H_BUCKET),
                geometry=roi, crs=CRS, scale=SCALE, maxPixels=1e9
            )
            h_arr = hd.values().get(0)
            th = otsu_from_fixed_histogram(h_arr, H_MIN, H_MAX, H_BUCKET)
            return th, h_arr

        if sk in all_scenes_out:
            # Rebuild symbolic image graph using cached scalar thresholds (zero GEE calls!)
            th_raw = ee.Number(all_scenes_out[sk]["results"]["th_raw"])
            th_med = ee.Number(all_scenes_out[sk]["results"]["th_med"])
            th_lee = ee.Number(all_scenes_out[sk]["results"]["th_lee"])
            th_c1 = ee.Number(all_scenes_out[sk]["results"]["th_c1_edge_otsu"])
            k1 = s1_raw.lt(th_raw).And(valid_mask).rename("flood")
            k2 = apply_opening(k1, valid_mask, 1)
            k3 = apply_closing(k1, valid_mask, 1)
            k4 = s1_med.lt(th_med).And(valid_mask).rename("flood")
            k5 = apply_opening(k4, valid_mask, 1)
            k6 = apply_closing(k4, valid_mask, 1)
            k7 = s1_lee.lt(th_lee).And(valid_mask).rename("flood")
            k8 = apply_opening(k7, valid_mask, 1)
            k9 = apply_closing(k7, valid_mask, 1)
            c1 = s1_lee.lt(th_c1).And(valid_mask).rename("flood")
            c2 = apply_area_postproc(k7, valid_mask, min_pixels=50)
            configs = {
                "K1": k1, "K2": k2, "K3": k3,
                "K4": k4, "K5": k5, "K6": k6,
                "K7": k7, "K8": k8, "K9": k9,
                "C1_EdgeOtsu": c1, "C2_AreaPostProc": c2,
            }
            cached_scene_images[sk] = {
                "s1_raw": s1_raw, "s1_med": s1_med, "s1_lee": s1_lee,
                "valid_mask": valid_mask, "clear_mask": clear_mask, "eval_mask": eval_mask,
                "ref_flood": ref_flood, "mndwi": opt["mndwi"], "configs": configs,
                "th_raw": th_raw, "th_med": th_med, "th_lee": th_lee,
            }
            print(f"  -> {sk}: loaded from checkpoint", flush=True)
            continue

        print(f"  -> Running {sc['label']}...", flush=True)
        th_raw, hist_raw = _otsu_and_hist(s1_raw)
        th_med, hist_med = _otsu_and_hist(s1_med)
        th_lee, hist_lee = _otsu_and_hist(s1_lee)

        k1 = s1_raw.lt(th_raw).And(valid_mask).rename("flood")
        k2 = apply_opening(k1, valid_mask, 1)
        k3 = apply_closing(k1, valid_mask, 1)

        k4 = s1_med.lt(th_med).And(valid_mask).rename("flood")
        k5 = apply_opening(k4, valid_mask, 1)
        k6 = apply_closing(k4, valid_mask, 1)

        k7 = s1_lee.lt(th_lee).And(valid_mask).rename("flood")
        k8 = apply_opening(k7, valid_mask, 1)
        k9 = apply_closing(k7, valid_mask, 1)

        th_c1, c1 = compute_edge_otsu(s1_lee, valid_mask, roi)
        c2 = apply_area_postproc(k7, valid_mask, min_pixels=50)

        configs = {
            "K1": k1, "K2": k2, "K3": k3,
            "K4": k4, "K5": k5, "K6": k6,
            "K7": k7, "K8": k8, "K9": k9,
            "C1_EdgeOtsu": c1, "C2_AreaPostProc": c2,
        }
        cached_scene_images[sk] = {
            "s1_raw": s1_raw, "s1_med": s1_med, "s1_lee": s1_lee,
            "valid_mask": valid_mask, "clear_mask": clear_mask, "eval_mask": eval_mask,
            "ref_flood": ref_flood, "mndwi": opt["mndwi"], "configs": configs,
            "th_raw": th_raw, "th_med": th_med, "th_lee": th_lee,
        }

        s1_ang = s1_full.select("angle").reduceRegion(
            ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), roi, scale=100, crs=CRS
        )
        eval_area_km2 = eval_mask.multiply(ee.Image.pixelArea()).divide(1e6).reduceRegion(
            ee.Reducer.sum(), roi, scale=SCALE, crs=CRS, maxPixels=1e9
        ).values().get(0)
        clear_area_km2 = clear_mask.multiply(ee.Image.pixelArea()).divide(1e6).reduceRegion(
            ee.Reducer.sum(), roi, scale=SCALE, crs=CRS, maxPixels=1e9
        ).values().get(0)
        water_prop = ref_flood.updateMask(eval_mask).reduceRegion(
            ee.Reducer.mean(), roi, scale=SCALE, crs=CRS, maxPixels=1e9
        ).get("ref")

        batch = ee_get(
            ee.Dictionary({
                "s1_date": s1_full.date().format("YYYY-MM-dd HH:mm:ss"),
                "s1_angle": s1_ang,
                "ref_meta": opt["meta"],
                "clear_area_km2": clear_area_km2,
                "eval_intersection_km2": eval_area_km2,
                "ref_water_prop_valid_clear": water_prop,
                "th_raw": th_raw, "th_med": th_med, "th_lee": th_lee, "th_c1_edge_otsu": th_c1,
                "hist_raw": hist_raw, "hist_med": hist_med, "hist_lee": hist_lee,
                "metrics": ee.Dictionary({
                    code: evaluate_binary_map(img, ref_flood, eval_mask, roi)
                    for code, img in configs.items()
                }),
            }),
            f"scene_batch_{sk}",
        )

        # Connectivity (4-conn, 8-conn, size distribution) in parallel (5 workers)
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs = {code: ex.submit(compute_connectivity_stats, img, eval_mask, roi) for code, img in configs.items()}
            for code, fut in futs.items():
                batch["metrics"][code].update(fut.result())

        all_scenes_out[sk] = {"scene_spec": sc, "results": batch}
        ckpt["scenes"] = all_scenes_out
        _save_ckpt(ckpt)

        m3 = batch["metrics"]["K3"]
        m6 = batch["metrics"]["K6"]
        m9 = batch["metrics"]["K9"]
        mc1 = batch["metrics"]["C1_EdgeOtsu"]
        mc2 = batch["metrics"]["C2_AreaPostProc"]
        print(
            f"     DONE {sk}: K3 F1={m3['f1']:.4f}(BF2={m3['bf1_2px']:.4f},CC4={m3['n_cc_4']}) | "
            f"K6 F1={m6['f1']:.4f}(CC4={m6['n_cc_4']}) | K9 F1={m9['f1']:.4f}(BF2={m9['bf1_2px']:.4f},CC4={m9['n_cc_4']}) | "
            f"C1 F1={mc1['f1']:.4f} | C2 F1={mc2['f1']:.4f}(CC4={mc2['n_cc_4']})",
            flush=True,
        )

    # Step 4: Corridor Sub-ROI Evaluation on Scene 2 (Peak Flood) & Scene 3 (Near-Coincident) (#5, #6, #8)
    print("[4/7] Evaluating 3 named corridor sub-ROIs (H1 edge & continuity test)...", flush=True)
    corridor_results: dict[str, Any] = ckpt.get("corridor_subrois", {})
    for sk in ["Scene2_Mar19_S2", "Scene3_Mar27_L9"]:
        cs = cached_scene_images[sk]
        corridor_results.setdefault(sk, {})
        for ckey, cinfo in CORRIDOR_SUBROIS.items():
            if ckey in corridor_results[sk]:
                print(f"  -> {sk} / {ckey}: loaded from checkpoint", flush=True)
                continue
            print(f"  -> Running {sk} / {ckey}...", flush=True)
            sub_geom = ee.Geometry.Rectangle(cinfo["bounds"])
            sub_eval = ee_get(
                ee.Dictionary({
                    code: evaluate_binary_map(cs["configs"][code], cs["ref_flood"], cs["eval_mask"], sub_geom)
                    for code in ["K1", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "C1_EdgeOtsu", "C2_AreaPostProc"]
                }),
                f"corridor_{sk}_{ckey}",
            )
            with ThreadPoolExecutor(max_workers=5) as ex:
                futs = {
                    code: ex.submit(compute_connectivity_stats, cs["configs"][code], cs["eval_mask"], sub_geom)
                    for code in ["K1", "K3", "K5", "K6", "K7", "K9", "C2_AreaPostProc"]
                }
                for code, fut in futs.items():
                    sub_eval[code].update(fut.result())
            corridor_results[sk][ckey] = {"label": cinfo["label"], "bounds": cinfo["bounds"], "metrics": sub_eval}
            ckpt["corridor_subrois"] = corridor_results
            _save_ckpt(ckpt)

    # Step 5: Physical Backscatter Proof for Scene 1 Yellow FN & SE Red FP + Stable-Area Subset (#2, #3)
    print("[5/7] Running physical backscatter diagnostics (FN evolution, SE FP, stable subset, WorldCover strata)...", flush=True)
    s1_c = cached_scene_images["Scene1_Mar15_S2"]
    s2_c = cached_scene_images["Scene2_Mar19_S2"]
    s3_c = cached_scene_images["Scene3_Mar27_L9"]

    if "physical_diagnostics" in ckpt:
        phys_diag = ckpt["physical_diagnostics"]
        print("  (loaded from checkpoint)", flush=True)
    else:
        fn_s1_k9 = s1_c["configs"]["K9"].eq(0).And(s1_c["ref_flood"].eq(1)).And(s1_c["eval_mask"])
        tp_s1_k9 = s1_c["configs"]["K9"].eq(1).And(s1_c["ref_flood"].eq(1)).And(s1_c["eval_mask"])
        se_geom = ee.Geometry.Rectangle([110.76, -6.90, 110.82, -6.85])
        fp_se_k9 = s1_c["configs"]["K9"].eq(1).And(s1_c["ref_flood"].eq(0)).And(s1_c["eval_mask"]).clip(se_geom)

        opt_agree = s1_c["ref_flood"].eq(s3_c["ref_flood"]).And(s1_c["eval_mask"]).And(s3_c["eval_mask"])
        vv_stable = s2_c["s1_raw"].subtract(s1_c["s1_raw"]).abs().lt(2.0)
        stable_eval_mask = opt_agree.And(vv_stable)

        wc = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map").reproject(CRS, None, SCALE).clip(roi)
        s2_img = ee.Image("COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN").clip(roi)
        s2_ndvi = s2_img.normalizedDifference(["B8", "B4"]).reproject(CRS, None, SCALE).rename("NDVI")

        print("  -> 5a FN backscatter evolution & SE FP diagnostics...", flush=True)
        phys_5a = ee_get(
            ee.Dictionary({
                "fn_s1_k9_vv_mar15": s1_c["s1_raw"].updateMask(fn_s1_k9).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.percentile([25, 50, 75]), sharedInputs=True), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
                "fn_s1_k9_vv_mar19": s2_c["s1_raw"].updateMask(fn_s1_k9).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.percentile([25, 50, 75]), sharedInputs=True), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
                "fn_s1_k9_vv_mar27": s3_c["s1_raw"].updateMask(fn_s1_k9).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.percentile([25, 50, 75]), sharedInputs=True), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
                "fn_s1_converts_to_flood_mar19_frac": s2_c["configs"]["K9"].updateMask(fn_s1_k9).reduceRegion(ee.Reducer.mean(), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
                "tp_s1_k9_vv_mar15": s1_c["s1_raw"].updateMask(tp_s1_k9).reduceRegion(ee.Reducer.mean(), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
                "fp_se_stats": ee.Image.cat([s1_c["s1_raw"].rename("VV_15"), s2_c["s1_raw"].rename("VV_19"), s3_c["s1_raw"].rename("VV_27"), s1_c["mndwi"], s2_ndvi]).updateMask(fp_se_k9).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), se_geom, scale=SCALE, crs=CRS, maxPixels=1e9),
                "fp_se_worldcover_hist": wc.updateMask(fp_se_k9).reduceRegion(ee.Reducer.frequencyHistogram(), se_geom, scale=SCALE, crs=CRS, maxPixels=1e9),
                "stable_area_km2": stable_eval_mask.multiply(ee.Image.pixelArea()).divide(1e6).reduceRegion(ee.Reducer.sum(), roi, scale=SCALE, crs=CRS, maxPixels=1e9),
            }),
            "physical_diagnostics_5a",
        )
        print("  -> 5b Temporally stable subset evaluation...", flush=True)
        phys_5b = {}
        st_codes = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "C1_EdgeOtsu", "C2_AreaPostProc"]
        for i in range(0, len(st_codes), 3):
            chunk = st_codes[i:i + 3]
            part = ee_get(
                ee.Dictionary({
                    code: evaluate_binary_map(s1_c["configs"][code], s1_c["ref_flood"], stable_eval_mask, roi)
                    for code in chunk
                }),
                f"physical_diagnostics_5b_{i}",
            )
            phys_5b.update(part)
        print("  -> 5c ESA WorldCover 2021 land-cover stratification...", flush=True)
        phys_5c = ee_get(
            ee.Dictionary({
                "cropland_wc40": ee.Image.cat([s2_c["s1_raw"].rename("VV_19"), s2_c["mndwi"], s2_ndvi]).updateMask(wc.eq(40).And(s2_c["eval_mask"])).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), roi, scale=20, crs=CRS, maxPixels=1e9),
                "builtup_wc50": ee.Image.cat([s2_c["s1_raw"].rename("VV_19"), s2_c["mndwi"], s2_ndvi]).updateMask(wc.eq(50).And(s2_c["eval_mask"])).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), roi, scale=20, crs=CRS, maxPixels=1e9),
                "perm_water_wc80": ee.Image.cat([s2_c["s1_raw"].rename("VV_19"), s2_c["mndwi"], s2_ndvi]).updateMask(wc.eq(80).And(s2_c["clear_mask"])).reduceRegion(ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True), roi, scale=20, crs=CRS, maxPixels=1e9),
            }),
            "physical_diagnostics_5c_wc",
        )
        phys_diag = {**phys_5a, "scene1_on_stable_subset": phys_5b, "worldcover_strata_s2_mndwi_vv": phys_5c}
        ckpt["physical_diagnostics"] = phys_diag
        _save_ckpt(ckpt)

    # Step 6: MNDWI Threshold Sensitivity (#3), Permanent-Water Mask Sensitivity (#4), & Kernel Sensitivity (3x3/5x5/7x7)
    print("[6/7] Running MNDWI threshold, permanent-water mask, and kernel (3x3/5x5/7x7) sensitivity tests...", flush=True)
    if "mndwi_sensitivity" in ckpt:
        mndwi_sens = ckpt["mndwi_sensitivity"]
        print("  -> 6a MNDWI sensitivity: loaded from checkpoint", flush=True)
    else:
        print("  -> 6a MNDWI sensitivity...", flush=True)
        mndwi_hist = s2_c["mndwi"].updateMask(s2_c["eval_mask"]).reduceRegion(
            ee.Reducer.fixedHistogram(-1.0, 1.0, 200), roi, scale=SCALE, crs=CRS, maxPixels=1e9
        ).values().get(0)
        mndwi_otsu_th = float(ee_get(otsu_from_fixed_histogram(mndwi_hist, -1.0, 1.0, 200), "mndwi_otsu"))
        mndwi_thresholds = [("mndwi_-0.10", -0.10), ("mndwi_-0.05", -0.05), ("mndwi_0.00", 0.00), ("mndwi_+0.05", 0.05), ("mndwi_otsu", mndwi_otsu_th)]

        mndwi_sens = {"otsu_mndwi_threshold": mndwi_otsu_th, "scene2_by_threshold": {}}
        for tname, tval in mndwi_thresholds:
            ref_t = s2_c["mndwi"].gt(tval).And(s2_c["valid_mask"]).rename("ref")
            res_t = {}
            kcodes = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9"]
            for i in range(0, len(kcodes), 3):
                chunk = kcodes[i:i + 3]
                res_t.update(ee_get(
                    ee.Dictionary({
                        code: evaluate_binary_map(s2_c["configs"][code], ref_t, s2_c["eval_mask"], roi)
                        for code in chunk
                    }),
                    f"mndwi_{tname}_{i}",
                ))
            mndwi_sens["scene2_by_threshold"][tname] = {"threshold": tval, "metrics": res_t}

        base_f1s = [mndwi_sens["scene2_by_threshold"]["mndwi_0.00"]["metrics"][f"K{i}"]["f1"] for i in range(1, 10)]
        for tname, tdata in mndwi_sens["scene2_by_threshold"].items():
            f1s = [tdata["metrics"][f"K{i}"]["f1"] for i in range(1, 10)]
            rho, pval = spearmanr(base_f1s, f1s)
            tdata["spearman_rho_vs_0.00"] = float(rho)
            tdata["spearman_p"] = float(pval)
        ckpt["mndwi_sensitivity"] = mndwi_sens
        _save_ckpt(ckpt)

    s1_19_buf = ee.Image(SCENES[1]["s1_id"]).select("VV").reproject(CRS, None, SCALE).clip(roi_buf)
    if "mask_sensitivity" in ckpt:
        mask_sens = ckpt["mask_sensitivity"]
        print("  -> 6b Mask sensitivity: loaded from checkpoint", flush=True)
    else:
        print("  -> 6b Permanent-water mask sensitivity...", flush=True)
        jrc = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).reproject(CRS, None, SCALE).clip(roi)
        mask_variants = {
            "sar_-15dB": pre_medians["ASCENDING"].lt(-15.0).Not(),
            "sar_-16dB_default": pre_medians["ASCENDING"].lt(-16.0).Not(),
            "sar_-17dB": pre_medians["ASCENDING"].lt(-17.0).Not(),
            "sar_-18dB": pre_medians["ASCENDING"].lt(-18.0).Not(),
            "jrc_occ_ge_80": jrc.gte(80).Not(),
        }
        mask_sens = {}
        s1_19_raw = s1_19_buf.clip(roi).rename("VV_dB")
        s1_19_med = apply_median_linear(s1_19_buf, 2).clip(roi)
        s1_19_lee = apply_local_adaptive_lee(s1_19_buf, 2).clip(roi)
        for mname, pmask in mask_variants.items():
            vm = slope_mask.And(pmask)
            em = vm.And(s2_c["clear_mask"])
            rf = s2_c["mndwi"].gt(0.0).And(vm).rename("ref")
            excl_km2 = pmask.Not().multiply(ee.Image.pixelArea()).divide(1e6).reduceRegion(ee.Reducer.sum(), roi, scale=SCALE, crs=CRS, maxPixels=1e9).values().get(0)
            k1m = s1_19_raw.lt(s2_c["th_raw"]).And(vm)
            k3m = apply_closing(k1m, vm, 1)
            k6m = apply_closing(s1_19_med.lt(s2_c["th_med"]).And(vm), vm, 1)
            k9m = apply_closing(s1_19_lee.lt(s2_c["th_lee"]).And(vm), vm, 1)
            mask_sens[mname] = ee_get(
                ee.Dictionary({
                    "perm_water_excl_km2": excl_km2,
                    "K1": evaluate_binary_map(k1m, rf, em, roi),
                    "K3": evaluate_binary_map(k3m, rf, em, roi),
                    "K6": evaluate_binary_map(k6m, rf, em, roi),
                    "K9": evaluate_binary_map(k9m, rf, em, roi),
                }),
                f"mask_{mname}",
            )
        ckpt["mask_sensitivity"] = mask_sens
        _save_ckpt(ckpt)

    if "kernel_sensitivity" in ckpt:
        kernel_sens = ckpt["kernel_sensitivity"]
        print("  -> 6c Kernel sensitivity: loaded from checkpoint", flush=True)
    else:
        print("  -> 6c Kernel size sensitivity (3x3, 5x5, 7x7)...", flush=True)
        kernel_sens = {}
        for rad, kstr in [(1, "3x3"), (2, "5x5"), (3, "7x7")]:
            med_r = apply_median_linear(s1_19_buf, rad).clip(roi)
            lee_r = apply_local_adaptive_lee(s1_19_buf, rad).clip(roi)
            th_m = otsu_from_fixed_histogram(
                med_r.updateMask(s2_c["valid_mask"]).reduceRegion(ee.Reducer.fixedHistogram(H_MIN, H_MAX, H_BUCKET), roi, scale=SCALE, crs=CRS, maxPixels=1e9).values().get(0),
                H_MIN, H_MAX, H_BUCKET,
            )
            th_l = otsu_from_fixed_histogram(
                lee_r.updateMask(s2_c["valid_mask"]).reduceRegion(ee.Reducer.fixedHistogram(H_MIN, H_MAX, H_BUCKET), roi, scale=SCALE, crs=CRS, maxPixels=1e9).values().get(0),
                H_MIN, H_MAX, H_BUCKET,
            )
            m_close = apply_closing(med_r.lt(th_m).And(s2_c["valid_mask"]), s2_c["valid_mask"], 1)
            l_close = apply_closing(lee_r.lt(th_l).And(s2_c["valid_mask"]), s2_c["valid_mask"], 1)
            res_k = ee_get(
                ee.Dictionary({
                    "th_med": th_m, "th_lee": th_l,
                    "med_close": evaluate_binary_map(m_close, s2_c["ref_flood"], s2_c["eval_mask"], roi),
                    "lee_close": evaluate_binary_map(l_close, s2_c["ref_flood"], s2_c["eval_mask"], roi),
                }),
                f"kernel_{kstr}",
            )
            with ThreadPoolExecutor(max_workers=2) as ex:
                fm = ex.submit(compute_connectivity_stats, m_close, s2_c["eval_mask"], roi)
                fl = ex.submit(compute_connectivity_stats, l_close, s2_c["eval_mask"], roi)
                res_k["med_close"].update(fm.result())
                res_k["lee_close"].update(fl.result())
            kernel_sens[kstr] = res_k
        ckpt["kernel_sensitivity"] = kernel_sens
        _save_ckpt(ckpt)

    # Step 7: Save all results & compact CSV + audit log
    print("[7/7] Saving full_results.json, CSV tables, and run_log.txt...", flush=True)
    git_hash = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT, text=True).strip()
    payload = {
        "run_timestamp": start_ts,
        "git_head": git_hash,
        "gee_project": GEE_PROJECT,
        "crs": CRS,
        "scale_m": SCALE,
        "roi_bounds": ROI_BOUNDS,
        "roi_area_km2": roi_area_km2,
        "preflood_metadata": pre_meta,
        "blind_enl": enl_results,
        "scenes": all_scenes_out,
        "corridor_subrois": corridor_results,
        "physical_diagnostics": phys_diag,
        "mndwi_sensitivity": mndwi_sens,
        "mask_sensitivity": mask_sens,
        "kernel_sensitivity": kernel_sens,
    }
    json_path = OUTPUT_DIR / "full_results.json"
    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)

    # Save flat master CSV for all 4 scenes x 11 configs
    csv_path = OUTPUT_DIR / "table_all_scenes_k1_k9_comparators.csv"
    cols = [
        "scene_key", "dt_days", "code", "tp", "fp", "fn", "tn", "n_eval_pixels",
        "precision", "recall", "f1", "iou", "oa", "kappa",
        "bf1_1px", "bf1_2px", "bp2", "br2",
        "area_valid_km2", "area_roi_km2",
        "n_cc_4", "n_cc_8", "largest_comp_ratio_pct", "median_comp_ha", "specks_lt_5px_pct"
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for sk, sdata in all_scenes_out.items():
            dt = sdata["scene_spec"]["dt_days"]
            for code, m in sdata["results"]["metrics"].items():
                row = {"scene_key": sk, "dt_days": dt, "code": code}
                for c in cols[3:]:
                    row[c] = m.get(c)
                w.writerow(row)

    # Save human-readable audit log (Comment #7)
    log_lines = [
        f"SINTA 2 MASTER GEE EXPERIMENT AUDIT LOG",
        f"Run Timestamp : {start_ts}",
        f"Git HEAD      : {git_hash}",
        f"GEE Project   : {GEE_PROJECT}",
        f"CRS / Scale   : {CRS} / {SCALE} m",
        f"ROI Bounds    : {ROI_BOUNDS} ({roi_area_km2:.2f} km2)",
        "",
        "=== BLIND MULTI-ROI ENL (N=6, 160m x 160m optical-only patches) ===",
    ]
    for sk, sdata in enl_results["by_scene"].items():
        sm = sdata["summary"]
        log_lines.append(
            f"  {sk}: Raw={sm['raw']['mean']:.2f}+/-{sm['raw']['std']:.2f}, "
            f"Med5x5={sm['median_5x5']['mean']:.2f}+/-{sm['median_5x5']['std']:.2f}, "
            f"LocalLee5x5={sm['local_adaptive_lee_5x5']['mean']:.2f}+/-{sm['local_adaptive_lee_5x5']['std']:.2f}"
        )
    log_lines.append("")
    log_lines.append("=== 4-SCENE CROSS-ACQUISITION SUMMARY (K1, K3, K6, K9, C1, C2) ===")
    for sk, sdata in all_scenes_out.items():
        res = sdata["results"]
        log_lines.append(
            f"  {sk} | S1={sdata['scene_spec']['s1_id']} | Ref={sdata['scene_spec']['ref_id']} | "
            f"dt={sdata['scene_spec']['dt_days']}d | ValidEval={res['eval_intersection_km2']:.2f} km2 | "
            f"Otsu(Raw/Med/Lee/C1)={res['th_raw']:.2f}/{res['th_med']:.2f}/{res['th_lee']:.2f}/{res['th_c1_edge_otsu']:.2f} dB"
        )
        for code in ["K1", "K3", "K6", "K9", "C1_EdgeOtsu", "C2_AreaPostProc"]:
            m = res["metrics"][code]
            log_lines.append(
                f"    {code:15s}: P={m['precision']:.4f} R={m['recall']:.4f} F1={m['f1']:.4f} IoU={m['iou']:.4f} "
                f"BF1_20m={m['bf1_2px']:.4f} CC4={m['n_cc_4']} CC8={m['n_cc_8']} LCR={m['largest_comp_ratio_pct']:.1f}%"
            )
    (OUTPUT_DIR / "run_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    print(f"ALL DONE! Saved full_results.json, {csv_path.name}, and run_log.txt in {OUTPUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
