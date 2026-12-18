"""Download 3 additional clean satellite imagery thumbnails for the 6-panel satellite imagery figure:
- Scene2_Mar19_S2_s1_med.png (Sentinel-1 19 Mar after Median 5x5 linear filter)
- Scene2_Mar19_S2_s1_lee.png (Sentinel-1 19 Mar after Local Adaptive Lee 5x5 linear filter)
- s2_mndwi_mask_20240323.png (Sentinel-2 MNDWI > 0 reference water mask + clouds)
"""

from __future__ import annotations

from pathlib import Path
import ee
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
THUMB_DIR = PROJECT_ROOT / "data" / "runs" / "sinta2_2026-12-18" / "gee_thumbs"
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


def save_thumb(img: ee.Image, vis: dict, roi: ee.Geometry, out_path: Path, dimensions: int = 800) -> None:
    url = img.getThumbURL({"region": roi, "dimensions": dimensions, "format": "png", "crs": CRS, **vis})
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    out_path.write_bytes(r.content)
    print(f"  Saved {out_path.name} ({len(r.content)} bytes)", flush=True)


def main() -> int:
    ee.Initialize(project="pratubes")
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    roi = ee.Geometry.Rectangle(ROI_BOUNDS)
    roi_buf = roi.buffer(250)

    s1_19_id = "COPERNICUS/S1_GRD/S1A_IW_GRDH_1SDV_20240319T105853_20240319T105921_053049_066C9A_0E6E"
    s1_buf = ee.Image(s1_19_id).select("VV").reproject(CRS, None, SCALE).clip(roi_buf)
    s1_med = apply_median_linear(s1_buf, 2).clip(roi)
    s1_lee = apply_local_adaptive_lee(s1_buf, 2).clip(roi)

    save_thumb(s1_med, {"min": -25, "max": 0}, roi, THUMB_DIR / "Scene2_Mar19_S2_s1_med.png", 800)
    save_thumb(s1_lee, {"min": -25, "max": 0}, roi, THUMB_DIR / "Scene2_Mar19_S2_s1_lee.png", 800)

    # S2 MNDWI binary reference mask + cloud visualization (0=Cloud/Masked gray, 1=Dry dark slate, 2=Flood water cyan)
    s1_pre_asc = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(roi_buf)
        .filterDate("2024-01-01", "2024-02-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .select("VV")
        .median()
        .reproject(CRS, None, SCALE)
        .clip(roi)
    )
    slope_mask = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003")).reproject(CRS, None, SCALE).lt(5.0).clip(roi)
    valid_mask = slope_mask.And(s1_pre_asc.lt(-16.0).Not())

    s2 = ee.Image("COPERNICUS/S2_SR_HARMONIZED/20240323T023531_20240323T025520_T49MDN").clip(roi)
    scl = s2.select("SCL").reproject(CRS, None, SCALE)
    clear_s2 = scl.mask().And(scl.neq(0)).And(scl.neq(1)).And(scl.neq(3)).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    b3 = s2.select("B3").reproject(CRS, None, SCALE)
    b11 = s2.select("B11").resample("bilinear").reproject(CRS, None, SCALE)
    mndwi = b3.subtract(b11).divide(b3.add(b11))
    water = mndwi.gt(0.0).And(valid_mask)
    eval_mask = valid_mask.And(clear_s2)

    vis_img = ee.Image.constant(1).where(water.eq(1), 2).where(eval_mask.unmask(0).eq(0), 0).clip(roi)
    save_thumb(vis_img, {"min": 0, "max": 2, "palette": ["#CBD5E1", "#1E293B", "#06B6D4"]}, roi, THUMB_DIR / "s2_mndwi_mask_20240323.png", 800)

    print("Extra satellite thumbnails saved!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
