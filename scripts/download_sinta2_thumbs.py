"""Download clean raster thumbnails (PNGs via GEE getThumbURL) for publication figures:
1. Study area overview: S2 True-Color RGB (2024-03-23) & S1 Raw VV dB (2024-03-19)
2. Scene 1 vs Scene 2 3-Color Error Maps (TP=Green, FP=Red, FN=Yellow) for K1, K3, K5, K9, C2
"""

from __future__ import annotations

import json
from pathlib import Path

import ee
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PROJECT_ROOT / "data" / "runs" / "sinta2_2026-12-18"
THUMB_DIR = RUN_DIR / "gee_thumbs"

CRS = "EPSG:32749"
SCALE = 10
ROI_BOUNDS = [110.68, -6.90, 110.82, -6.79]


def to_linear(img_db):
    return ee.Image(10.0).pow(img_db.divide(10.0))


def to_db(img_lin):
    return img_lin.max(1e-10).log10().multiply(10.0)


def apply_median_linear(img_db, radius=2):
    return to_db(to_linear(img_db).focal_median(radius, "square", "pixels"))


def apply_local_adaptive_lee(img_db, radius=2, enl_nom=4.4):
    lin = to_linear(img_db)
    k = ee.Kernel.square(radius, "pixels")
    m = lin.reduceNeighborhood(ee.Reducer.mean(), k)
    v = lin.reduceNeighborhood(ee.Reducer.variance(), k)
    sv2 = 1.0 / enl_nom
    vr = v.subtract(m.pow(2).multiply(sv2)).divide(1.0 + sv2).max(0)
    w = vr.divide(v.max(1e-10)).min(1.0).max(0.0)
    return to_db(m.add(w.multiply(lin.subtract(m))))


def apply_opening(bin_img, valid_mask, radius=1):
    return bin_img.focal_min(radius, "square", "pixels").focal_max(radius, "square", "pixels").And(valid_mask)


def apply_closing(bin_img, valid_mask, radius=1):
    return bin_img.focal_max(radius, "square", "pixels").focal_min(radius, "square", "pixels").And(valid_mask)


def apply_area_postproc(bin_img, valid_mask, min_pixels=50):
    ps = bin_img.selfMask().connectedPixelCount(min_pixels + 10, False)
    cleaned = bin_img.And(ps.gte(min_pixels)).unmask(0)
    inv = cleaned.Not()
    hs = inv.selfMask().connectedPixelCount(min_pixels + 10, False)
    return cleaned.Or(inv.And(hs.lt(min_pixels)).unmask(0)).And(valid_mask)


def save_thumb(img: ee.Image, vis: dict, roi: ee.Geometry, out_path: Path, dimensions: int = 800) -> None:
    params = {
        "region": roi,
        "dimensions": dimensions,
        "format": "png",
        "crs": CRS,
        **vis,
    }
    url = img.getThumbURL(params)
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    out_path.write_bytes(r.content)
    print(f"  Saved {out_path.name} ({len(r.content)} bytes)", flush=True)


def main() -> int:
    ee.Initialize(project="pratubes")
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    res_path = RUN_DIR / "full_results.json"
    data = json.loads(res_path.read_text(encoding="utf-8"))

    roi = ee.Geometry.Rectangle(ROI_BOUNDS)
    roi_buf = roi.buffer(250)

    s1_pre_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(roi_buf)
        .filterDate("2024-01-01", "2024-02-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    )
    pre_desc = s1_pre_col.filter(ee.Filter.eq("orbitProperties_pass", "DESCENDING")).select("VV").median().reproject(CRS, None, SCALE).clip(roi)
    pre_asc = s1_pre_col.filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).select("VV").median().reproject(CRS, None, SCALE).clip(roi)
    slope_mask = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003")).reproject(CRS, None, SCALE).lt(5.0).clip(roi)

    # S2 2024-03-23 True Color RGB + MNDWI
    s2 = ee.Image("COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN").clip(roi)
    scl = s2.select("SCL").reproject(CRS, None, SCALE)
    clear_s2 = scl.mask().And(scl.neq(0)).And(scl.neq(1)).And(scl.neq(3)).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    b3 = s2.select("B3").reproject(CRS, None, SCALE)
    b11 = s2.select("B11").resample("bilinear").reproject(CRS, None, SCALE)
    mndwi_s2 = b3.subtract(b11).divide(b3.add(b11))

    print("Downloading base imagery thumbnails...", flush=True)
    save_thumb(s2.select(["B4", "B3", "B2"]), {"min": 0, "max": 2500, "gamma": 1.25}, roi, THUMB_DIR / "s2_rgb_20240323.png", 900)

    # Generate error maps for Scene 1 (Mar 15 Desc) and Scene 2 (Mar 19 Asc)
    # Color coding: 0=Cloud/Excluded (light gray #CBD5E1), 1=TN (dark slate #1E293B),
    # 2=TP (emerald green #10B981), 3=FP (red #EF4444), 4=FN (amber yellow #F59E0B)
    err_palette = ["#CBD5E1", "#1E293B", "#10B981", "#EF4444", "#F59E0B"]

    for sk, pre_med in [("Scene1_Mar15_S2", pre_desc), ("Scene2_Mar19_S2", pre_asc)]:
        sc = data["scenes"][sk]
        s1_id = sc["scene_spec"]["s1_id"]
        th_raw = float(sc["results"]["th_raw"])
        th_med = float(sc["results"]["th_med"])
        th_lee = float(sc["results"]["th_lee"])

        s1_buf = ee.Image(s1_id).select("VV").reproject(CRS, None, SCALE).clip(roi_buf)
        s1_raw = s1_buf.clip(roi)
        s1_med = apply_median_linear(s1_buf, 2).clip(roi)
        s1_lee = apply_local_adaptive_lee(s1_buf, 2).clip(roi)

        save_thumb(s1_raw, {"min": -25, "max": 0}, roi, THUMB_DIR / f"{sk}_s1_raw.png", 800)

        valid_mask = slope_mask.And(pre_med.lt(-16.0).Not())
        eval_mask = valid_mask.And(clear_s2)
        ref = mndwi_s2.gt(0.0).And(valid_mask)

        k1 = s1_raw.lt(th_raw).And(valid_mask)
        k3 = apply_closing(k1, valid_mask, 1)
        k5 = apply_opening(s1_med.lt(th_med).And(valid_mask), valid_mask, 1)
        k7 = s1_lee.lt(th_lee).And(valid_mask)
        k9 = apply_closing(k7, valid_mask, 1)
        c2 = apply_area_postproc(k7, valid_mask, 50)

        for cname, pred in [("K1", k1), ("K3", k3), ("K5", k5), ("K9", k9), ("C2", c2)]:
            p_e = pred.unmask(0)
            r_e = ref.unmask(0)
            # 1=TN, 2=TP, 3=FP, 4=FN inside eval_mask; 0 outside eval_mask
            code_img = (
                ee.Image.constant(1)
                .where(p_e.eq(1).And(r_e.eq(1)), 2)
                .where(p_e.eq(1).And(r_e.eq(0)), 3)
                .where(p_e.eq(0).And(r_e.eq(1)), 4)
                .where(eval_mask.unmask(0).eq(0), 0)
                .clip(roi)
            )
            save_thumb(code_img, {"min": 0, "max": 4, "palette": err_palette}, roi, THUMB_DIR / f"{sk}_err_{cname}.png", 800)

    print("All thumbnails downloaded!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
