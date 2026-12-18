"""Script bukti satu run penuh Scene 1 (Karanganyar & Gajah, Demak) di GEE.

Menjalankan pipeline Scene 1 satu kali dengan konfigurasi default kode:
- compute_connected_components=True
- include_tile_urls=False
Menyimpan artefak bukti ke data/runs/scene1_2026-12-10/ tanpa mengubah
data/experiment_results.json.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.constants import DEFAULT_GEE_PROJECT  # noqa: E402
from src.gee.pipeline import (  # noqa: E402
    GeeRunConfig,
    initialize_gee,
    run_gee_v6_pipeline,
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "runs" / "scene1_2026-12-10"
SCIENTIFIC_FILTER_LABELS = {
    "Tanpa Filter (Raw GRD)": "Tanpa Filter (Raw GRD)",
    "Median Filter (5x5)": "Median Filter (5x5)",
    "Refined Lee Filter (5x5)": "Lee Adaptif (pendekatan Refined Lee) (5x5)",
}
OLD_K3_F1 = 0.605
OLD_K3_IOU = 0.433


def _get_git_commit_info() -> str:
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=PROJECT_ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return f"{commit} (branch: {branch})"
    except Exception:  # noqa: BLE001
        return "tidak diketahui"


def _fmt_num(val: Any, decimals: int = 4) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, int) and decimals == 0:
        return str(val)
    return f"{float(val):.{decimals}f}"


def _progress_cb(fraction: float, text: str) -> None:
    pct = int(round(min(max(fraction, 0.0), 1.0) * 100))
    print(f"[{pct:3d}%] {text}", flush=True)


def _validate_k1_k9(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metric_fields = (
        "precision",
        "recall",
        "f1_score",
        "iou",
        "flood_area_km2",
        "connected_components",
    )
    null_cells: list[str] = []
    f1_iou_checks: list[dict[str, Any]] = []

    for row in rows:
        code = row.get("code", "?")
        for field in metric_fields:
            if row.get(field) is None:
                null_cells.append(f"{code}.{field}")

        f1 = row.get("f1_score")
        iou = row.get("iou")
        if f1 is not None and iou is not None:
            expected_f1 = (2.0 * float(iou)) / (1.0 + float(iou))
            diff = abs(float(f1) - expected_f1)
            f1_iou_checks.append(
                {
                    "code": code,
                    "f1": float(f1),
                    "iou": float(iou),
                    "expected_f1_from_iou": expected_f1,
                    "abs_diff": diff,
                    "consistent": diff < 1e-6,
                }
            )

    k3_row = next((r for r in rows if r.get("code") == "K3"), None)
    k3_compare = None
    if k3_row is not None:
        k3_f1 = k3_row.get("f1_score")
        k3_iou = k3_row.get("iou")
        k3_compare = {
            "new_f1": k3_f1,
            "old_f1": OLD_K3_F1,
            "delta_f1": (float(k3_f1) - OLD_K3_F1) if k3_f1 is not None else None,
            "new_iou": k3_iou,
            "old_iou": OLD_K3_IOU,
            "delta_iou": (float(k3_iou) - OLD_K3_IOU) if k3_iou is not None else None,
        }

    return {
        "row_count": len(rows),
        "null_cells": null_cells,
        "f1_iou_checks": f1_iou_checks,
        "k3_compare": k3_compare,
    }


def main() -> int:
    run_timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    git_info = _get_git_commit_info()
    cfg = GeeRunConfig(
        compute_connected_components=True,
        include_tile_urls=False,
    )

    print("=== TAHAP 2: SATU RUN BUKTI SCENE 1 (GEE) ===", flush=True)
    print(f"Waktu mulai   : {run_timestamp}", flush=True)
    print(f"Git HEAD      : {git_info}", flush=True)
    print(f"Project default kode: {DEFAULT_GEE_PROJECT}", flush=True)
    print("Menginisialisasi Google Earth Engine...", flush=True)

    ok, auth_msg = initialize_gee()
    if not ok:
        print(f"[ERROR AUTENTIKASI/INISIALISASI GEE] {auth_msg}", file=sys.stderr, flush=True)
        print("Berhenti tanpa mengubah akun/kredensial dan tanpa percobaan ulang.", file=sys.stderr, flush=True)
        return 1

    print(f"[OK] {auth_msg}", flush=True)

    try:
        result = run_gee_v6_pipeline(cfg, progress_cb=_progress_cb)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR EKSEKUSI PIPELINE GEE] {exc}", file=sys.stderr, flush=True)
        print("Berhenti tanpa percobaan ulang.", file=sys.stderr, flush=True)
        return 1

    # Simpan hasil ke data/runs/scene1_2026-12-10/
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    result_no_tiles = {k: v for k, v in result.items() if k != "tile_urls"}
    result_path = OUTPUT_DIR / "result.json"
    with result_path.open("w", encoding="utf-8") as fh:
        json.dump(result_no_tiles, fh, indent=2, ensure_ascii=False)

    k1_k9_rows: list[dict[str, Any]] = result.get("k1_k9_metrics", [])
    csv_path = OUTPUT_DIR / "k1_k9_metrics.csv"
    csv_columns = [
        "code",
        "filter_speckle",
        "filter_speckle_scientific",
        "morphology",
        "precision",
        "recall",
        "f1_score",
        "iou",
        "flood_area_km2",
        "connected_components",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=csv_columns)
        writer.writeheader()
        for row in k1_k9_rows:
            sp_key = row.get("filter_speckle", "")
            writer.writerow(
                {
                    "code": row.get("code"),
                    "filter_speckle": sp_key,
                    "filter_speckle_scientific": SCIENTIFIC_FILTER_LABELS.get(
                        sp_key, sp_key
                    ),
                    "morphology": row.get("morphology"),
                    "precision": row.get("precision"),
                    "recall": row.get("recall"),
                    "f1_score": row.get("f1_score"),
                    "iou": row.get("iou"),
                    "flood_area_km2": row.get("flood_area_km2"),
                    "connected_components": row.get("connected_components"),
                }
            )

    validation = _validate_k1_k9(k1_k9_rows)
    meta = result.get("metadata", {})
    otsu_list = result.get("otsu_thresholds", [])
    enl_list = result.get("enl_results", [])

    log_lines = [
        "======================================================================",
        "LOG BUKTI SATU RUN SCENE 1 — TUBES PCD KELOMPOK 6",
        "======================================================================",
        f"Waktu Run              : {run_timestamp}",
        f"Commit Git             : {git_info}",
        f"Status Autentikasi GEE : {auth_msg}",
        "Istilah Ilmiah Filter  : Lee Adaptif (pendekatan Refined Lee) "
        "[key internal kode tetap: 'Refined Lee Filter (5x5)']",
        "",
        "--- KONFIGURASI RUN (GeeRunConfig) ---",
        json.dumps(asdict(cfg), indent=2, ensure_ascii=False),
        "",
        "--- METADATA CITRA & PROPORSI AIR ---",
        f"Tanggal Sentinel-1 Banjir      : {meta.get('s1_flood_date')}",
        f"Periode Sentinel-1 Pra-Banjir  : {meta.get('s1_preflood_period')}",
        f"Tanggal Referensi Sentinel-2   : {meta.get('s2_reference_date')}",
        f"Luas ROI (km2)                 : {_fmt_num(meta.get('roi_area_km2'), 3)}",
        f"Proporsi Air MNDWI (valid & bebas awan): "
        f"{_fmt_num(meta.get('mndwi_water_proportion_valid_clear_sky'), 6)} "
        f"({meta.get('mndwi_water_proportion_scope')})",
        "",
        "--- THRESHOLD GLOBAL OTSU (dB) ---",
    ]
    for item in otsu_list:
        sp_key = item.get("filter_key", "")
        sci_label = SCIENTIFIC_FILTER_LABELS.get(sp_key, sp_key)
        log_lines.append(
            f"  {item.get('config_code')} | {sci_label:<45} | "
            f"{_fmt_num(item.get('threshold_db'), 4)} dB"
        )

    log_lines.extend(
        [
            "",
            "--- ENL (SKALA LINEAR, ZONA HOMOGEN LAMA) ---",
            f"Zona Homogen Digunakan : {list(cfg.homogeneous_bounds)}",
            "CATATAN VALIDITAS ENL  : ENL pada run ini MASIH memakai zona homogen lama "
            "[110.75, -6.86, 110.77, -6.84] sehingga BELUM VALID untuk klaim final "
            "peredaman speckle. Zona homogen perlu diperkecil (150-250 m, "
            "mean < -18 dB dan stdDev < 2.5 dB) pada tahap kalibrasi berikutnya.",
        ]
    )
    for item in enl_list:
        sp_key = item.get("filter_key", "")
        sci_label = SCIENTIFIC_FILTER_LABELS.get(sp_key, sp_key)
        log_lines.append(
            f"  {sci_label:<45} | jendela {item.get('window'):<7} | "
            f"ENL = {_fmt_num(item.get('enl'), 4)}"
        )

    log_lines.extend(
        [
            "",
            "--- TABEL METRIK K1-K9 (SATU RUN) ---",
            f"{'Kode':<4} | {'Filter (Ilmiah)':<42} | {'Morfologi':<27} | "
            f"{'Prec':>7} | {'Rec':>7} | {'F1':>7} | {'IoU':>7} | {'Luas(km2)':>9} | {'CC':>6}",
            "-" * 136,
        ]
    )
    for row in k1_k9_rows:
        sp_key = row.get("filter_speckle", "")
        sci_label = SCIENTIFIC_FILTER_LABELS.get(sp_key, sp_key)
        cc_str = (
            "NULL"
            if row.get("connected_components") is None
            else str(int(row["connected_components"]))
        )
        log_lines.append(
            f"{row.get('code', ''):<4} | {sci_label:<42} | {row.get('morphology', ''):<27} | "
            f"{_fmt_num(row.get('precision'), 4):>7} | {_fmt_num(row.get('recall'), 4):>7} | "
            f"{_fmt_num(row.get('f1_score'), 4):>7} | {_fmt_num(row.get('iou'), 4):>7} | "
            f"{_fmt_num(row.get('flood_area_km2'), 3):>9} | {cc_str:>6}"
        )

    log_lines.extend(
        [
            "",
            "--- VALIDASI HASIL ---",
            f"Jumlah baris K1-K9 : {validation['row_count']}",
            f"Sel bernilai NULL  : "
            f"{', '.join(validation['null_cells']) if validation['null_cells'] else 'Tidak ada (lengkap)'}",
            "Konsistensi F1 vs 2*IoU/(1+IoU):",
        ]
    )
    for chk in validation["f1_iou_checks"]:
        status = "OK" if chk["consistent"] else "MISMATCH"
        log_lines.append(
            f"  {chk['code']}: F1={chk['f1']:.6f}, 2*IoU/(1+IoU)={chk['expected_f1_from_iou']:.6f}, "
            f"|diff|={chk['abs_diff']:.2e} [{status}]"
        )

    k3_cmp = validation["k3_compare"]
    if k3_cmp is not None:
        log_lines.extend(
            [
                "",
                "--- PERBANDINGAN K3 RUN BARU VS CATATAN LAMA (HANYA REFERENSI LOG) ---",
                f"  K3 F1  : baru={_fmt_num(k3_cmp['new_f1'], 4)} vs lama={OLD_K3_F1:.3f} "
                f"(selisih={_fmt_num(k3_cmp['delta_f1'], 4)})",
                f"  K3 IoU : baru={_fmt_num(k3_cmp['new_iou'], 4)} vs lama={OLD_K3_IOU:.3f} "
                f"(selisih={_fmt_num(k3_cmp['delta_iou'], 4)})",
            ]
        )

    run_log_path = OUTPUT_DIR / "run_log.txt"
    run_log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    print("\n=== RUN SELESAI ===", flush=True)
    print(f"Bukti disimpan di: {OUTPUT_DIR}", flush=True)
    print(f"  - {result_path.name}", flush=True)
    print(f"  - {csv_path.name}", flush=True)
    print(f"  - {run_log_path.name}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
