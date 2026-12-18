"""Generate 5 publication-grade 300-DPI figures from archived GEE run data & thumbnails.

Directly resolves Reviewer Comments #1, #2, #3, #4, #5, #6, #10, #12:
- Fig 1: Study area RGB with 6 blind optical ENL ROIs + 3 corridor sub-ROIs, and multi-ROI ENL boxplot
- Fig 2: Cross-acquisition F1-Score & Boundary F1 (BF1_2px) across Scenes 1-4 (K1-K9 + C1, C2)
- Fig 3: Trade-off plot F1 vs Connected Components with leader lines & zero label overlap (fixes #12!)
- Fig 4: 3-Color Error Maps (Scene 1 vs Scene 2: K1, K3, K5, K9, C2) + Bimodal Otsu Histograms (fixes #10!)
- Fig 5: 3-panel Sensitivity Analysis (MNDWI threshold, Permanent-Water Mask, Filter Kernel 3x3/5x5/7x7)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PROJECT_ROOT / "data" / "runs" / "sinta2_2026-12-18"
THUMB_DIR = RUN_DIR / "gee_thumbs"
FIG_DIR = RUN_DIR / "figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

ROI_BOUNDS = [110.68, -6.90, 110.82, -6.79]  # min_lon, min_lat, max_lon, max_lat


def lonlat_to_px(lon: float, lat: float, w: int, h: int) -> tuple[float, float]:
    x = (lon - ROI_BOUNDS[0]) / (ROI_BOUNDS[2] - ROI_BOUNDS[0]) * w
    y = (ROI_BOUNDS[3] - lat) / (ROI_BOUNDS[3] - ROI_BOUNDS[1]) * h
    return x, y


def make_fig1(data: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel (a): S2 RGB + Blind ENL ROIs + 3 Corridor Sub-ROIs
    rgb_path = THUMB_DIR / "s2_rgb_20240323.png"
    img = np.array(Image.open(rgb_path))
    h, w = img.shape[:2]
    ax1.imshow(img, extent=[ROI_BOUNDS[0], ROI_BOUNDS[2], ROI_BOUNDS[1], ROI_BOUNDS[3]], aspect="auto")

    corridor_colors = {
        "Pantura_Corridor": ("#FACC15", "C-A: Pantura Corridor"),
        "Wulan_Embankment": ("#FB7185", "C-B: Wulan Embankment"),
        "North_Irrigation": ("#38BDF8", "C-C: North Irrigation"),
    }
    for ckey, (col, lbl) in corridor_colors.items():
        b = data["corridor_subrois"]["Scene2_Mar19_S2"][ckey]["bounds"]
        rect = mpatches.Rectangle(
            (b[0], b[1]), b[2] - b[0], b[3] - b[1],
            linewidth=1.5, edgecolor=col, facecolor="none", linestyle="--", label=lbl
        )
        ax1.add_patch(rect)

    # Plot 6 blind optical ENL patches
    for idx, rinfo in enumerate(data["blind_enl"]["rois"], 1):
        ax1.scatter(
            rinfo["lon"], rinfo["lat"], s=48, c="#22C55E", edgecolors="white",
            linewidths=1.0, zorder=5, label="Blind Optical ENL ROIs (N=6)" if idx == 1 else None
        )
        ax1.annotate(
            f"E{idx}", (rinfo["lon"], rinfo["lat"]),
            xytext=(4, 4), textcoords="offset points",
            color="white", fontsize=7.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="black", alpha=0.65, ec="none")
        )

    ax1.set_xlabel("Longitude (°E)")
    ax1.set_ylabel("Latitude (°N)")
    ax1.set_title("(a) Study ROI (S2 RGB, 23 Mar 2024), Corridors & Blind ENL ROIs")
    ax1.legend(loc="lower left", framealpha=0.85, fontsize=6.8)

    # Panel (b): Multi-ROI ENL distribution across Scenes 1, 2, 3
    scenes_order = [
        ("Scene1_Mar15_S2", "Scene 1\n(15 Mar Desc)"),
        ("Scene2_Mar19_S2", "Scene 2\n(19 Mar Asc)"),
        ("Scene3_Mar27_L9", "Scene 3\n(27 Mar Desc)"),
    ]
    x_pos = np.arange(len(scenes_order))
    width = 0.25
    filter_specs = [
        ("enl_raw", "Raw (Unfiltered)", "#EF4444", -width),
        ("enl_med", "Median 5×5", "#F59E0B", 0.0),
        ("enl_lee", "Local Adaptive Lee 5×5", "#2563EB", width),
    ]
    for fkey, flbl, fcol, offset in filter_specs:
        means, stds = [], []
        for sk, _ in scenes_order:
            vals = [p[fkey] for p in data["blind_enl"]["by_scene"][sk]["patches"] if p[fkey] is not None]
            means.append(np.mean(vals))
            stds.append(np.std(vals, ddof=1) if len(vals) > 1 else 0.0)
        bars = ax2.bar(
            x_pos + offset, means, width, yerr=stds, capsize=3,
            color=fcol, alpha=0.85, edgecolor="#1E293B", linewidth=0.6, label=flbl
        )
        for xi, (sk, _) in enumerate(scenes_order):
            vals = [p[fkey] for p in data["blind_enl"]["by_scene"][sk]["patches"] if p[fkey] is not None]
            jitter = np.linspace(-0.04, 0.04, len(vals))
            ax2.scatter(np.full(len(vals), x_pos[xi] + offset) + jitter, vals, s=14, color="#0F172A", alpha=0.65, zorder=4)
        for b_rect, m, sd in zip(bars, means, stds):
            ax2.text(
                b_rect.get_x() + b_rect.get_width() / 2.0, m + sd + 0.45,
                f"{m:.1f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.10", fc="white", alpha=0.80, ec="none")
            )

    ax2.axhline(4.4, color="#475569", linestyle=":", linewidth=1.2, label="Nominal S1 IW GRD ENL (4.4)")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([lbl for _, lbl in scenes_order])
    ax2.set_ylabel("Equivalent Number of Looks (ENL, linear scale)")
    ax2.set_title("(b) Multi-ROI ENL (N = 6 Blind 160 m × 160 m Open-Water Patches)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=6.8, framealpha=0.92)
    ax2.set_ylim(0, 23.5)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig1_study_area_and_enl.png")
    plt.close(fig)
    print("  Generated fig1_study_area_and_enl.png", flush=True)


def make_fig2(data: dict) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.2), sharey=True)
    codes = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "C1_EdgeOtsu", "C2_AreaPostProc"]
    short_labels = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "C1\n(EO)", "C2\n(AP)"]
    scene_titles = [
        ("Scene1_Mar15_S2", "(a) Scene 1: S1 15 Mar vs S2 23 Mar (Δt = −7.2 d)"),
        ("Scene2_Mar19_S2", "(b) Scene 2: S1 19 Mar vs S2 23 Mar (Δt = −3.7 d)"),
        ("Scene3_Mar27_L9", "(c) Scene 3: S1 27 Mar vs L9 26 Mar (Δt = +1.8 d)"),
        ("Scene4_Apr12_S2", "(d) Scene 4: S1 12 Apr vs S2 12 Apr (Δt = +8 h)"),
    ]
    x = np.arange(len(codes))
    w = 0.36

    for ax, (sk, title) in zip(axes.flat, scene_titles):
        m_dict = data["scenes"][sk]["results"]["metrics"]
        f1s = [m_dict[c]["f1"] for c in codes]
        bf2s = [m_dict[c]["bf1_2px"] for c in codes]
        ax.bar(x - w / 2, f1s, w, color="#2563EB", alpha=0.88, label="Pixel F1-Score")
        ax.bar(x + w / 2, bf2s, w, color="#10B981", alpha=0.88, label="Boundary F1 (BF1, 20 m)")
        ax.axvline(2.5, color="#94A3B8", linestyle=":", linewidth=0.8)
        ax.axvline(5.5, color="#94A3B8", linestyle=":", linewidth=0.8)
        ax.axvline(8.5, color="#DC2626", linestyle="--", linewidth=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=7.2)
        ax.set_title(title, fontsize=8.8)
        ax.set_ylim(0.0, 1.0)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        # Annotate top F1
        best_i = int(np.argmax(f1s))
        ax.text(best_i - w / 2, f1s[best_i] + 0.02, f"{f1s[best_i]:.3f}", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#1D4ED8")

    axes[0, 0].set_ylabel("Score (0 – 1)")
    axes[1, 0].set_ylabel("Score (0 – 1)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.01), frameon=True)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(FIG_DIR / "fig2_cross_acquisition_f1_bf1.png")
    plt.close(fig)
    print("  Generated fig2_cross_acquisition_f1_bf1.png", flush=True)


def make_fig3_tradeoff(data: dict) -> None:
    """Directly fixes Comment #12: expanded canvas, distinct filter markers, zero overlap via leader lines!"""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.8))
    panels = [
        ("Scene2_Mar19_S2", "(a) Scene 2 — Peak Flood (19 Mar Asc vs S2 23 Mar, Δt = −3.7 d)"),
        ("Scene3_Mar27_L9", "(b) Scene 3 — Near-Coincident (27 Mar Desc vs L9 26 Mar, Δt = +1.8 d)"),
    ]
    style_map = {
        "K1": ("o", "#DC2626", "Raw (K1–K3)"),
        "K2": ("o", "#DC2626", None),
        "K3": ("o", "#DC2626", None),
        "K4": ("s", "#D97706", "Median 5×5 (K4–K6)"),
        "K5": ("s", "#D97706", None),
        "K6": ("s", "#D97706", None),
        "K7": ("^", "#2563EB", "Local Adaptive Lee 5×5 (K7–K9)"),
        "K8": ("^", "#2563EB", None),
        "K9": ("^", "#2563EB", None),
        "C1_EdgeOtsu": ("D", "#7C3AED", "Comparator C1 (Edge Otsu)"),
        "C2_AreaPostProc": ("*", "#059669", "Comparator C2 (Area Post-Proc)"),
    }
    short_name = {
        "K1": "K1", "K2": "K2", "K3": "K3",
        "K4": "K4", "K5": "K5", "K6": "K6",
        "K7": "K7", "K8": "K8", "K9": "K9",
        "C1_EdgeOtsu": "C1 (Edge Otsu)",
        "C2_AreaPostProc": "C2 (Area Post-Proc)",
    }

    # Hand-tuned collision-free offsets (dx, dy in points) per panel for 100% crisp zero-overlap layout (#12)
    manual_offsets = {
        "Scene2_Mar19_S2": {
            "C2_AreaPostProc": (10, 22),
            "K5": (-44, -14),
            "K8": (-44, -22),
            "K6": (18, 22),
            "K9": (34, 14),
            "K4": (-38, 12),
            "K7": (34, -16),
            "K2": (-46, -20),
            "C1_EdgeOtsu": (22, -26),
            "K3": (20, 18),
            "K1": (-40, 16),
        },
        "Scene3_Mar27_L9": {
            "C2_AreaPostProc": (6, 22),
            "K5": (-46, -12),
            "K8": (-4, -30),
            "K6": (-26, 26),
            "K9": (18, 26),
            "K4": (36, 8),
            "K7": (36, -14),
            "K2": (18, -26),
            "C1_EdgeOtsu": (18, -16),
            "K3": (10, 22),
            "K1": (-44, -18),
        },
    }

    for ax, (sk, title) in zip(axes, panels):
        m_dict = data["scenes"][sk]["results"]["metrics"]
        pts = []
        for code, (mk, col, lbl) in style_map.items():
            x_val = m_dict[code]["n_cc_4"]
            y_val = m_dict[code]["f1"]
            sz = 125 if mk == "*" else 68
            ax.scatter(x_val, y_val, marker=mk, c=col, s=sz, edgecolors="black", linewidths=0.7, zorder=5, label=lbl)
            pts.append((code, x_val, y_val, col))

        ax.set_xscale("log")
        xs = [p[1] for p in pts]
        ys = [p[2] for p in pts]
        ymin, ymax = min(ys), max(ys)
        yrange = max(ymax - ymin, 0.05)
        ax.set_ylim(ymin - 0.24 * yrange, ymax + 0.28 * yrange)
        ax.set_xlim(min(xs) * 0.50, max(xs) * 1.60)

        offs = manual_offsets[sk]
        for code, xv, yv, col in pts:
            dx, dy = offs[code]
            ax.annotate(
                short_name[code],
                xy=(xv, yv),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.3,
                fontweight="bold",
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=col, alpha=0.95, lw=0.85),
                arrowprops=dict(arrowstyle="-", color="#475569", lw=0.85, shrinkA=0, shrinkB=4),
                zorder=6,
            )

        ax.set_xlabel("Connected Components $N_{CC,4}$ (log scale — lower = less fragmented)")
        ax.set_ylabel("Pixel F1-Score (higher = better accuracy)")
        ax.set_title(title, fontsize=8.8)
        ax.grid(True, which="both", linestyle="--", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.02), fontsize=7.0, frameon=True)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "fig3_tradeoff_f1_vs_cc.png")
    plt.close(fig)
    print("  Generated fig3_tradeoff_f1_vs_cc.png", flush=True)


def make_fig4_errors_and_hist(data: dict) -> None:
    """Directly resolves Comment #10: complete 3-color Error Maps (Scene 1 vs Scene 2) + Bimodal Histograms."""
    fig = plt.figure(figsize=(11.2, 6.8))
    gs = fig.add_gridspec(3, 10, height_ratios=[1.0, 1.0, 0.98], hspace=0.34, wspace=0.18)

    configs = [("K1", "K1 (Raw Baseline)"), ("K3", "K3 (Raw+Close)"), ("K5", "K5 (Med+Open)"), ("K9", "K9 (Lee+Close)"), ("C2", "C2 (Area Post)")]
    for row_i, (sk, rlbl) in enumerate([("Scene1_Mar15_S2", "Scene 1\n(15 Mar, Δt=−7.2d)"), ("Scene2_Mar19_S2", "Scene 2\n(19 Mar, Δt=−3.7d)")]):
        for col_i, (ck, clbl) in enumerate(configs):
            ax = fig.add_subplot(gs[row_i, col_i * 2 : col_i * 2 + 2])
            p = THUMB_DIR / f"{sk}_err_{ck}.png"
            ax.imshow(Image.open(p))
            ax.set_xticks([])
            ax.set_yticks([])
            if row_i == 0:
                ax.set_title(clbl, fontsize=8.2, fontweight="bold")
            if col_i == 0:
                ax.set_ylabel(rlbl, fontsize=7.8, fontweight="bold")

    # Legend for error maps
    legend_patches = [
        mpatches.Patch(color="#10B981", label="True Positive (TP)"),
        mpatches.Patch(color="#EF4444", label="False Positive (FP)"),
        mpatches.Patch(color="#F59E0B", label="False Negative (FN)"),
        mpatches.Patch(color="#1E293B", label="True Negative (TN)"),
        mpatches.Patch(color="#CBD5E1", label="Cloud / Masked"),
    ]
    fig.legend(handles=legend_patches, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.99), fontsize=7.4, frameon=True)

    # Bottom row: 2 equal-width Bimodal Histograms (Scene 1 & Scene 2)
    hist_specs = [
        (gs[2, 0:5], "Scene1_Mar15_S2", "Scene 1 (15 Mar Desc) VV Histograms & Otsu Thresholds"),
        (gs[2, 5:10], "Scene2_Mar19_S2", "Scene 2 (19 Mar Asc) VV Histograms & Otsu Thresholds"),
    ]
    for gspec, sk, htitle in hist_specs:
        ax = fig.add_subplot(gspec)
        res = data["scenes"][sk]["results"]
        w_bin = (5.0 - (-30.0)) / 350.0
        for hkey, thkey, lbl, col in [
            ("hist_raw", "th_raw", "Raw", "#DC2626"),
            ("hist_med", "th_med", "Median 5×5", "#D97706"),
            ("hist_lee", "th_lee", "Local Adaptive Lee 5×5", "#2563EB"),
        ]:
            arr = np.array(res[hkey], dtype=float)
            bins = arr[:, 0] + w_bin / 2.0
            cnts = arr[:, 1] / 1e3  # thousands of pixels
            ax.plot(bins, cnts, color=col, lw=1.2, label=f"{lbl} (Otsu={res[thkey]:.2f} dB)")
            ax.axvline(res[thkey], color=col, linestyle="--", lw=0.9, alpha=0.85)
        ax.axvline(res["th_c1_edge_otsu"], color="#7C3AED", linestyle=":", lw=1.2, label=f"C1 Edge Otsu ({res['th_c1_edge_otsu']:.2f} dB)")
        ax.set_xlim(-30, 0)
        ax.set_xlabel("Backscatter σ⁰ VV (dB)")
        ax.set_ylabel("Pixels (×10³)")
        ax.set_title(htitle, fontsize=8.3)
        ax.grid(True, linestyle="--", alpha=0.3)
        ax.legend(loc="upper left", fontsize=6.4, framealpha=0.88)

    plt.subplots_adjust(top=0.91, bottom=0.07, left=0.06, right=0.98)
    fig.savefig(FIG_DIR / "fig4_error_maps_and_histograms.png")
    plt.close(fig)
    print("  Generated fig4_error_maps_and_histograms.png", flush=True)


def make_fig5_sensitivity(data: dict) -> None:
    """3-panel sensitivity analysis answering Comments #3 (MNDWI), #4 (Perm Water Mask), & #5 (Kernel Size)."""
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(11.4, 3.8))

    # Panel (a): MNDWI Threshold Sensitivity on Scene 2
    ms = data["mndwi_sensitivity"]["scene2_by_threshold"]
    t_order = ["mndwi_-0.10", "mndwi_-0.05", "mndwi_0.00", "mndwi_+0.05", "mndwi_otsu"]
    t_labels = ["-0.10", "-0.05", "0.00\n(def)", "+0.05", f"Otsu\n({data['mndwi_sensitivity']['otsu_mndwi_threshold']:.2f})"]
    tx = np.arange(len(t_order))
    for code, col, mk in [("K1", "#94A3B8", "o"), ("K3", "#DC2626", "o"), ("K6", "#D97706", "s"), ("K9", "#2563EB", "^")]:
        vals = [ms[t]["metrics"][code]["f1"] for t in t_order]
        ax1.plot(tx, vals, marker=mk, color=col, lw=1.6, label=code)
    ax1.set_xticks(tx)
    ax1.set_xticklabels(t_labels, fontsize=7.2)
    ax1.set_xlabel("Sentinel-2 MNDWI Threshold")
    ax1.set_ylabel("Pixel F1-Score (Scene 2)")
    ax1.set_title("(a) MNDWI Threshold Sensitivity")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="lower left", fontsize=7.0)

    # Panel (b): Permanent-Water Mask Sensitivity on Scene 2
    mk_s = data["mask_sensitivity"]
    m_order = ["sar_-15dB", "sar_-16dB_default", "sar_-17dB", "sar_-18dB", "jrc_occ_ge_80"]
    m_labels = ["-15 dB", "-16 dB\n(def)", "-17 dB", "-18 dB", "JRC\n≥80%"]
    mx = np.arange(len(m_order))
    for code, col, mk in [("K1", "#94A3B8", "o"), ("K3", "#DC2626", "o"), ("K6", "#D97706", "s"), ("K9", "#2563EB", "^")]:
        vals = [mk_s[m][code]["f1"] for m in m_order]
        ax2.plot(mx, vals, marker=mk, color=col, lw=1.6, label=code)
    ax2.set_xticks(mx)
    ax2.set_xticklabels(m_labels, fontsize=7.2)
    ax2.set_xlabel("Permanent-Water Mask Rule")
    ax2.set_ylabel("Pixel F1-Score (Scene 2)")
    ax2.set_title("(b) Pre-Flood Mask Sensitivity")
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="center left", fontsize=7.0, framealpha=0.92)

    # Panel (c): Kernel Size Sensitivity (3x3, 5x5, 7x7) on Scene 2 — BF1_2px vs N_CC4 reveals over-smoothing!
    ks = data["kernel_sensitivity"]
    k_order = ["3x3", "5x5", "7x7"]
    kx = np.arange(len(k_order))
    ax3_r = ax3.twinx()
    med_bf = [ks[k]["med_close"]["bf1_2px"] for k in k_order]
    lee_bf = [ks[k]["lee_close"]["bf1_2px"] for k in k_order]
    med_cc = [ks[k]["med_close"]["n_cc_4"] for k in k_order]
    lee_cc = [ks[k]["lee_close"]["n_cc_4"] for k in k_order]

    l1 = ax3.plot(kx, med_bf, "s-", color="#D97706", lw=1.7, label="Median+Close BF1 (20 m)")
    l2 = ax3.plot(kx, lee_bf, "^-", color="#2563EB", lw=1.7, label="Lee+Close BF1 (20 m)")
    l3 = ax3_r.plot(kx, med_cc, "s--", color="#D97706", alpha=0.65, lw=1.2, label="Median+Close $N_{CC,4}$")
    l4 = ax3_r.plot(kx, lee_cc, "^--", color="#2563EB", alpha=0.65, lw=1.2, label="Lee+Close $N_{CC,4}$")

    ax3.set_xticks(kx)
    ax3.set_xticklabels(["3×3\n(30 m)", "5×5\n(50 m)", "7×7\n(70 m)"], fontsize=7.5)
    ax3.set_xlabel("Speckle Filter Window Size")
    ax3.set_ylabel("20 m Boundary F1 (solid)", color="#1E293B")
    ax3_r.set_ylabel("Connected Comp. $N_{CC,4}$ (dashed)", color="#475569")
    ax3.set_title("(c) Kernel Over-Smoothing Sensitivity")
    ax3.grid(True, linestyle="--", alpha=0.35)
    lns = l1 + l2 + l3 + l4
    ax3.legend(lns, [l.get_label() for l in lns], loc="lower left", fontsize=6.3, framealpha=0.90)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig5_sensitivity_analyses.png")
    plt.close(fig)
    print("  Generated fig5_sensitivity_analyses.png", flush=True)


def main() -> int:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads((RUN_DIR / "full_results.json").read_text(encoding="utf-8"))
    print("Generating 5 publication-grade 300-DPI figures...", flush=True)
    make_fig1(data)
    make_fig2(data)
    make_fig3_tradeoff(data)
    make_fig4_errors_and_hist(data)
    make_fig5_sensitivity(data)
    print(f"All figures saved in {FIG_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
