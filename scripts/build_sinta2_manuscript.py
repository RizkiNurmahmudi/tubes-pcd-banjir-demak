"""Build both Clean and Highlighted/Tracked-Revision English SINTA 2 manuscripts (JOIV IEEE template)
directly from archived GEE outputs (data/runs/sinta2_2026-12-18/full_results.json), 5 high-DPI figures,
and 38 CrossRef-verified IEEE references (scripts/ieee_refs.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.docx_ieee_template import JournalDocBuilder
from scripts.ieee_refs import CitationManager, format_ieee_parts

RUN_DIR = PROJECT_ROOT / "data" / "runs" / "sinta2_2026-12-18"
FIG_DIR = RUN_DIR / "figures"
OUT_DIR = PROJECT_ROOT / "revision_sinta2_2026-12-18"


def _fmt_int(val: Any) -> str:
    return f"{int(round(float(val))):,}"


def _fmt_f(val: Any, dec: int = 4) -> str:
    return f"{float(val):.{dec}f}"


def build_manuscript(data: dict[str, Any], highlight_mode: bool, out_path: Path) -> dict[str, Any]:
    cm = CitationManager()
    R = cm.resolve_text

    # Unpack key verified numbers from single documented GEE run
    s1 = data["scenes"]["Scene1_Mar15_S2"]["results"]
    s2 = data["scenes"]["Scene2_Mar19_S2"]["results"]
    s3 = data["scenes"]["Scene3_Mar27_L9"]["results"]
    s4 = data["scenes"]["Scene4_Apr12_S2"]["results"]
    roi_km2 = float(data["roi_area_km2"])

    pre_desc = data["preflood_metadata"]["DESCENDING"]
    pre_asc = data["preflood_metadata"]["ASCENDING"]

    enl_s1 = data["blind_enl"]["by_scene"]["Scene1_Mar15_S2"]["summary"]
    enl_s2 = data["blind_enl"]["by_scene"]["Scene2_Mar19_S2"]["summary"]
    enl_s3 = data["blind_enl"]["by_scene"]["Scene3_Mar27_L9"]["summary"]
    enl_rois = data["blind_enl"]["rois"]

    phys = data["physical_diagnostics"]
    fn_vv15 = float(phys["fn_s1_k9_vv_mar15"].get("VV_dB_mean", 0.0))
    fn_vv19 = float(phys["fn_s1_k9_vv_mar19"].get("VV_dB_mean", 0.0))
    fn_vv27 = float(phys["fn_s1_k9_vv_mar27"].get("VV_dB_mean", 0.0))
    fn_conv_pct = float(phys["fn_s1_converts_to_flood_mar19_frac"].get("flood", 0.0)) * 100.0
    tp_vv15 = float(phys["tp_s1_k9_vv_mar15"].get("VV_dB", 0.0))
    fp_se = phys["fp_se_stats"]
    fp_wc = phys["fp_se_worldcover_hist"].get("Map", {})
    st_area = float(list(phys["stable_area_km2"].values())[0])
    st_res = phys["scene1_on_stable_subset"]

    mndwi_s = data["mndwi_sensitivity"]
    mndwi_otsu = float(mndwi_s["otsu_mndwi_threshold"])
    mask_s = data["mask_sensitivity"]
    kern_s = data["kernel_sensitivity"]
    corr_s2 = data["corridor_subrois"]["Scene2_Mar19_S2"]
    corr_s3 = data["corridor_subrois"]["Scene3_Mar27_L9"]

    m_s1 = s1["metrics"]
    m_s2 = s2["metrics"]
    m_s3 = s3["metrics"]
    m_s4 = s4["metrics"]

    # Calculate key deltas & ratios dynamically
    k6_k4_s1_diff = m_s1["K6"]["f1"] - m_s1["K4"]["f1"]
    k6_k4_s2_diff = m_s2["K6"]["f1"] - m_s2["K4"]["f1"]
    k9_k7_s2_diff = m_s2["K9"]["f1"] - m_s2["K7"]["f1"]
    cc_drop_k6_s2 = (1.0 - m_s2["K6"]["n_cc_4"] / m_s2["K1"]["n_cc_4"]) * 100.0
    cc_drop_k9_s2 = (1.0 - m_s2["K9"]["n_cc_4"] / m_s2["K1"]["n_cc_4"]) * 100.0
    cc_drop_c2_s2 = (1.0 - m_s2["C2_AreaPostProc"]["n_cc_4"] / m_s2["K1"]["n_cc_4"]) * 100.0
    enl2_med_mult = enl_s2["median_5x5"]["mean"] / max(enl_s2["raw"]["mean"], 1e-6)
    enl2_lee_mult = enl_s2["local_adaptive_lee_5x5"]["mean"] / max(enl_s2["raw"]["mean"], 1e-6)
    enl_other_mults = [
        enl_s1["median_5x5"]["mean"] / max(enl_s1["raw"]["mean"], 1e-6),
        enl_s1["local_adaptive_lee_5x5"]["mean"] / max(enl_s1["raw"]["mean"], 1e-6),
        enl_s3["median_5x5"]["mean"] / max(enl_s3["raw"]["mean"], 1e-6),
        enl_s3["local_adaptive_lee_5x5"]["mean"] / max(enl_s3["raw"]["mean"], 1e-6),
    ]
    c8_drops = [
        (1.0 - m_s2[c]["n_cc_8"] / max(m_s2[c]["n_cc_4"], 1)) * 100.0
        for c in ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9"]
    ]
    s3_bf1_gain = m_s3["K9"]["bf1_2px"] - m_s3["K3"]["bf1_2px"]
    mask_k9_vals = [mask_s[k]["K9"]["f1"] for k in mask_s]
    mask_k9_min, mask_k9_max = min(mask_k9_vals), max(mask_k9_vals)
    mask_k9_drift = mask_k9_max - mask_k9_min

    std_rhos = [
        mndwi_s["scene2_by_threshold"][k]["spearman_rho_vs_0.00"]
        for k in ["mndwi_-0.10", "mndwi_-0.05", "mndwi_+0.05"]
    ]
    min_std_rho = min(std_rhos)
    otsu_rho = mndwi_s["scene2_by_threshold"]["mndwi_otsu"]["spearman_rho_vs_0.00"]
    otsu_p = mndwi_s["scene2_by_threshold"]["mndwi_otsu"]["spearman_p"]

    wc_st = phys["worldcover_strata_s2_mndwi_vv"]
    wc_crop = wc_st["cropland_wc40"]
    wc_built = wc_st["builtup_wc50"]
    wc_water = wc_st["perm_water_wc80"]

    # Build document
    b = JournalDocBuilder(
        highlight_mode=highlight_mode,
        header_title="JOIV : Int. J. Inform. Visualization (SINTA 2 Template) — Revised Manuscript (Group 6)",
    )
    b.add_revision_banner()

    # TITLE & ABSTRACT (1-column full-width)
    abstract_text = (
        f"Cloud-penetrating Sentinel-1 Synthetic Aperture Radar (SAR) imagery is essential for flood extent mapping "
        f"in tropical agricultural floodplains, yet multiplicative speckle noise causes severe pixel-level errors and "
        f"polygon fragmentation under automated thresholding. This study conducts a controlled 3×3 factorial evaluation "
        f"(K1–K9) combined with two replicable external comparators—Edge Otsu (C1) and area-based patch removal with "
        f"hole filling (C2)—across four SAR-optical acquisition pairs from the March–April 2024 Demak flood along the "
        f"Karanganyar–Gajah Pantura corridor, Indonesia ({roi_km2:.1f} km²). All processing runs on a unified UTM Zone "
        f"49S (EPSG:32749) 10 m grid with orbit-matched pre-flood masking, linear-power speckle filtering (Unfiltered "
        f"Raw, Median 5×5, Local Adaptive Lee 5×5), Global Otsu thresholding, and 3×3 binary morphology (None, Opening, "
        f"Closing). Multi-acquisition validation spans pre-breach lagged Sentinel-2 (Scene 1, Δt = −7.2 d), post-breach "
        f"peak Sentinel-2 (Scene 2, Δt = −3.7 d), near-coincident same-orbit Landsat-9 (Scene 3, Δt = +1.8 d), and "
        f"same-day Sentinel-2 recession (Scene 4, Δt = +8 h). On six optically blind homogeneous open-water patches "
        f"(160 m × 160 m), peak-flood Equivalent Number of Looks (ENL) increases from {enl_s2['raw']['mean']:.2f} ± "
        f"{enl_s2['raw']['std']:.2f} (Raw) to {enl_s2['median_5x5']['mean']:.2f} ± {enl_s2['median_5x5']['std']:.2f} "
        f"(Median) and {enl_s2['local_adaptive_lee_5x5']['mean']:.2f} ± {enl_s2['local_adaptive_lee_5x5']['std']:.2f} "
        f"(Local Adaptive Lee). Eliminating the pre-breach temporal lag increases peak F1 from "
        f"{m_s1['K9']['f1']:.4f} (Scene 1) to {m_s2['K9']['f1']:.4f} (Scene 2) and reverses the method ranking: "
        f"whereas unfiltered K3 leads artificially under the 7.2-day lag ({m_s1['K3']['f1']:.4f} vs. "
        f"{m_s1['K9']['f1']:.4f}), filtered K6 and K9 outperform K3 on both Scene 2 ({m_s2['K6']['f1']:.4f} and "
        f"{m_s2['K9']['f1']:.4f} vs. {m_s2['K3']['f1']:.4f}) and Scene 3 ({m_s3['K6']['f1']:.4f} and "
        f"{m_s3['K9']['f1']:.4f} vs. {m_s3['K3']['f1']:.4f}), while improving 20 m Boundary F1 (BF1) by up to "
        f"+{m_s3['K9']['bf1_2px'] - m_s3['K3']['bf1_2px']:.4f} and reducing 4-connected fragmentation by "
        f"{cc_drop_k6_s2:.1f}%–{cc_drop_k9_s2:.1f}%. Under flood-phase bimodal histograms (Scenes 1–3), Closing "
        f"consistently improves Recall and F1 across all filters whereas Opening degrades narrow corridors; conversely, "
        f"under low-water recession (Scene 4, 16% water), Global Otsu over-segments moist land specks, inverting "
        f"morphology in favor of Opening (K5 = {m_s4['K5']['f1']:.4f}, K2 = {m_s4['K2']['f1']:.4f}) and elevating "
        f"Edge Otsu C1 to peak 20 m BF1 ({m_s4['C1_EdgeOtsu']['bf1_2px']:.4f}). Comparator C2 achieves competitive "
        f"peak F1 ({m_s2['C2_AreaPostProc']['f1']:.4f}) with minimal polygon count "
        f"({_fmt_int(m_s2['C2_AreaPostProc']['n_cc_4'])}). Results establish regime-dependent "
        f"accuracy–boundary–connectivity trade-offs and highlight the risk of drawing methodological conclusions from "
        f"single temporally lagged acquisitions."
    )
    b.add_title_block(
        title=(
            "Evaluating Speckle Filtering and Binary Morphology Trade-Offs on Accuracy, Edge Preservation, "
            "and Spatial Connectivity in Sentinel-1 SAR Flood Segmentation: A Multi-Acquisition Case Study "
            "of Demak, Indonesia"
        ),
        authors=[
            ("Afriza Choirie Saputra", "a"),
            ("Muhamad Dino Dermawan", "b"),
            ("Rizki Nurmahmudi", "c,*"),
        ],
        affiliation=(
            "a,b,c Department of Computer Engineering and Informatics, Politeknik Negeri Bandung, "
            "Jl. Gegerkalong Hilir, Bandung 40559, Indonesia"
        ),
        emails=(
            "Student IDs: 241524002 (A. C. Saputra), 241524015 (M. D. Dermawan), 241524027 (R. Nurmahmudi)  |  "
            "*Corresponding email: rizkinurmahmudi@gmail.com"
        ),
        abstract=abstract_text,
        keywords=(
            "Sentinel-1 SAR; flood segmentation; local adaptive Lee filter; Global Otsu thresholding; "
            "binary morphology; boundary F1-score; spatial connectivity; Google Earth Engine"
        ),
        abstract_rev_tag="Rev. #0, #1, #2, #8",
    )

    # Switch to 2-column body
    b.switch_columns(2)

    # ==================== SECTION I: INTRODUCTION ====================
    b.add_section_heading("I. Introduction")
    b.add_body_paragraph(
        R(
            "Severe flooding across low-lying tropical agricultural plains frequently coincides with dense monsoon "
            "cloud cover that persists for days, leaving optical earth-observation satellites blind during the critical "
            "rising and peak stages of inundation {{tiwari2020,tran2022,halder2024}}. Active C-band Synthetic Aperture "
            "Radar (SAR) sensors such as Sentinel-1 (5.405 GHz) overcome this weather barrier by penetrating cloud decks "
            "day and night {{markert2020,tripathy2022}}. Calm open floodwater behaves as a specular reflector that "
            "deflects radar energy away from the sensor, producing distinctly low backscatter intensity compared with "
            "rough vegetated or built-up terrain {{cao2019,islam2022}}. In March 2024, repeated failures of the Wulan "
            "River embankment inundated extensive rice-farming and settlement zones along the Pantura National Road "
            "corridor in Karanganyar and Gajah sub-districts, Demak Regency, Central Java {{rdi2024,sentinelasia2024}}. "
            "Notably, a major secondary levee breach occurred on March 17, 2024, rapidly expanding floodwater across "
            "the Pantura transportation artery {{kompas2024}}."
        ),
        rev_tag="Rev. #10",
    )
    b.add_body_paragraph(
        R(
            "Despite all-weather imaging capability, single-polarization Sentinel-1 Ground Range Detected (GRD) data "
            "suffer from multiplicative speckle noise arising from coherent wave interference within each resolution "
            "cell {{lee1980,mullissa2021}}. In heterogeneous Southeast Asian agricultural corridors containing rice "
            "paddies, bunds, narrow irrigation canals, road embankments, and roadside settlements, wind-induced water "
            "ripples, emergent rice stems, and building double-bounce scattering generate bright specks inside inundated "
            "paddies and dark specks over dry surfaces {{cao2019,kumar2022,novresiandi2024}}. When automated histogram "
            "thresholding such as Global Otsu {{otsu1979}} is applied directly to unfiltered SAR imagery, dark land "
            "specks produce massive false-positive clusters while bright water specks perforate flood polygons into "
            "thousands of disconnected fragments {{tiwari2020,phiri2025}}."
        )
    )
    b.add_body_paragraph(
        R(
            "Prior SAR flood-mapping frameworks address speckle and post-segmentation noise through varied combinations "
            "of linear-domain filtering, thresholding, terrain masking, and spatial refinement. Mullissa et al. "
            "{{mullissa2021}} recommended maintaining Sentinel-1 backscatter in linear intensity prior to speckle "
            "filtering within Google Earth Engine (GEE) to preserve radiometric statistics, while recent evaluations in "
            "Indonesian rice landscapes highlight strong sensitivity of backscatter stability to speckle filter choice "
            "{{novresiandi2024,ksenak2026}}. Tiwari et al. {{tiwari2020}} paired a 5×5 Lee filter with automated Otsu "
            "thresholding on VV polarization, whereas Markert et al. {{markert2020}} introduced Edge Otsu and Bmax Otsu "
            "for Southeast Asian surface water mapping with topographic filtering. Cao et al. {{cao2019}} integrated "
            "pre-flood permanent-water masking, Shuttle Radar Topography Mission (SRTM) slope filtering {{farr2007}}, "
            "and optical validation via the Modified Normalized Difference Water Index (MNDWI) {{xu2006}}. Meanwhile, "
            "supervised deep-learning models have achieved strong pixel accuracy on curated benchmarks "
            "{{zhao2022,bereczky2022,drakonakis2022,jamali2024,zhang2025}}, yet rule-based thresholding pipelines remain "
            "indispensable for rapid, zero-training deployment during sudden regional floods across Indonesia "
            "{{irbah2024,ruuhulhaq2025,nadzir2026,dewantara2026}}."
        ),
        rev_tag="Rev. #9",
    )
    b.add_body_paragraph(
        R(
            "A recent comprehensive benchmark by Travert et al. {{travert2026}} demonstrated that preprocessing choices, "
            "thresholding algorithms, and post-processing parameters shift mapped flood extents substantially. However, "
            "two critical methodological gaps persist. First, aggressive spatial filtering and morphological smoothing "
            "suppress isolated false positives at the risk of eroding narrow inundated features such as drainage channels "
            "and flooded roadways; as noted by Travert et al. {{travert2026}}, quantitative boundary preservation and "
            "corridor connectivity remain under-evaluated relative to pixel-level overlap metrics such as F1-Score and "
            "Intersection over Union (IoU). Recent segmentation-evaluation literature emphasizes that aggregate overlap "
            "metrics under-penalize boundary distortions compared with dedicated contour metrics such as Boundary F1 "
            "(BF-score) {{csurka2013}} and Boundary IoU {{cheng2021}}. Second, operational tropical SAR evaluations "
            "often rely on a single cloud-free optical reference acquired days before or after the SAR overpass "
            "{{tupas2023,jarrett2023}}, creating unquantified temporal-mismatch bias during rapid levee-breach events."
        ),
        rev_tag="Rev. #2, #5, #6, #9",
    )
    b.add_body_paragraph(
        R(
            "Rather than proposing a new black-box classifier, this paper presents a reproducible, multi-acquisition "
            "factorial evaluation on a unified 10 m UTM grid to isolate the joint effects of linear-domain speckle "
            "filtering and 3×3 binary morphology (K1–K9, with unfiltered K1 as the internal baseline) alongside two "
            "replicable external comparators—Edge Otsu (C1) {{markert2020}} and area-based patch removal with hole "
            "filling (C2) {{travert2026}}. We investigate three research questions: (RQ1) How do Median (5×5) and Local "
            "Adaptive Lee (5×5) filtering on linear intensity affect radiometric smoothness (ENL), pixel accuracy, and "
            "boundary fidelity (BF1) relative to unfiltered SAR? (RQ2) How do binary Opening and Closing (3×3) compare "
            "with area-based post-processing in balancing pixel accuracy, boundary accuracy, and spatial connectivity "
            "(4-/8-connected component counts and size distributions)? (RQ3) How stable are configuration rankings "
            "across flood evolution phases, viewing orbits, temporal SAR–optical lags, MNDWI reference thresholds, "
            "permanent-water masking rules, and filter kernel sizes? We test three working hypotheses: (H1) Local "
            "Adaptive Lee preserves flood boundaries better than Median filtering as measured by BF1 and corridor "
            "metrics, though 5×5 smoothing can attenuate narrow shallow-water recall; (H2) Closing improves Recall, "
            "F1-Score, and polygon cohesion by filling interior speckle holes; and (H3) Opening reduces isolated specks "
            "at the expense of erasing narrow corridors and degrading Recall and F1-Score."
        ),
        rev_tag="Rev. #0, #2, #5, #6, #9",
    )

    # ==================== SECTION II: RELATED WORKS ====================
    b.add_section_heading("II. Related Works")
    b.add_subsection_heading("A. SAR Speckle Filtering, Thresholding, and Morphological Refinement")
    b.add_body_paragraph(
        R(
            "Multiplicative speckle in intensity SAR imagery follows a Gamma-distributed variance proportional to the "
            "squared local mean, which motivated Lee {{lee1980}} to formulate a minimum mean-square error (MMSE) local "
            "adaptive estimator driven by local statistics. Within cloud-based GEE workflows, Mullissa et al. "
            "{{mullissa2021}} formalized Sentinel-1 Analysis Ready Data (ARD) steps—border-noise removal, linear-scale "
            "speckle filtering (Boxcar, Lee, Gamma MAP, directional Refined Lee, and Improved Lee-Sigma), and terrain "
            "flattening—recommending Equivalent Number of Looks (ENL) for homogeneous-area noise assessment. Importantly, "
            "a non-directional 5×5 local adaptive Lee estimator differs mathematically from directional edge-aligned "
            "Refined Lee implementations {{lee1980,mullissa2021,parhad2023}}. Recent comparative assessments confirm "
            "that speckle-filter selection and window dimensions strongly govern downstream classification accuracy "
            "across terrain types and rice-growing landscapes {{novresiandi2024,mestre2025,ksenak2026}}."
        ),
        rev_tag="Rev. #5, #9",
    )
    b.add_body_paragraph(
        R(
            "For unsupervised water/land separation, Otsu's between-class variance maximization {{otsu1979}} remains "
            "the most widely deployed automatic thresholding algorithm in rapid flood mapping due to its zero-label "
            "requirement {{tiwari2020,tran2022,tripathy2022}}. However, Global Otsu fails when open water occupies "
            "too small a fraction of the scene histogram, motivating tile-based bimodal region selection {{cao2019}}, "
            "edge-buffered Edge Otsu and Bmax Otsu {{markert2020}}, Bayesian probabilistic inference {{bauer2022}}, "
            "and SAR change-detection intercomparisons {{tupas2023,nguyen2022,jarrett2023}}. While deep neural "
            "architectures such as Urban-Aware U-Net {{zhao2022}}, OmbriaNet {{drakonakis2022}}, and Wave Vision "
            "U-Net {{jamali2024}} achieve high accuracy when paired training labels exist, benchmarking against "
            "operational rule-based chains {{bereczky2022}} shows that well-calibrated statistical pipelines remain "
            "highly competitive and immediately transferable across Indonesian flood basins—including Lamongan "
            "{{irbah2024}}, Bandung {{ruuhulhaq2025}}, Surabaya–Gresik {{nadzir2026}}, and Makassar {{dewantara2026}}."
        )
    )
    b.add_subsection_heading("B. Optical Reference Uncertainty, Boundary Metrics, and Research Gap")
    b.add_body_paragraph(
        R(
            "Cross-sensor evaluation typically extracts optical reference water masks via Xu's MNDWI {{xu2006}} using "
            "green and shortwave-infrared (SWIR1) reflectance, paired with pre-flood permanent-water exclusion "
            "{{cao2019,pekel2016}} and SRTM slope masking {{farr2007}}. In tropical rice floodplains, however, "
            "suspended sediment and emergent crop canopies can shift MNDWI below zero {{kumar2022,nadzir2026}}, making "
            "static zero-threshold optical masks imperfect reference layers rather than absolute ground truth. "
            "Furthermore, standard region-overlap scores (F1, IoU) are dominated by large interior flood cores and "
            "can mask boundary erosion along narrow roads or canals. Computer-vision evaluation studies therefore "
            "advocate pairing overlap metrics with contour-sensitive measures such as Boundary F1 (BF-score) "
            "{{csurka2013}} and Boundary IoU {{cheng2021}}. Table I synthesizes representative benchmark studies and "
            "situates our multi-acquisition factorial design."
        ),
        rev_tag="Rev. #3, #5, #6, #9",
    )

    # TABLE I: Literature Baseline (Full-Width, 1 page intact!)
    t1_headers = ["Reference", "Data & Study Region", "Speckle Filter", "Segmentation & Post-Proc.", "Reported Performance", "Relation to Present Study"]
    t1_rows = [
        [
            R("Otsu (1979) {{otsu1979}}; Lee (1980) {{lee1980}}; Xu (2006) {{xu2006}}"),
            "Foundational grayscale, SAR, and multispectral water benchmarks",
            R("Local MMSE adaptive statistics (Lee) {{lee1980}}"),
            "Global Otsu bimodal variance; optical MNDWI (Green−SWIR)/(Green+SWIR)",
            "Foundational derivations (no Sentinel-1 flood benchmark)",
            "Primary mathematical foundations for our Otsu, Local Adaptive Lee, and MNDWI modules.",
        ],
        [
            R("Cao et al. (2019) {{cao2019}}"),
            "S1 IW GRD VV/VH (10 m), Jialing River, China; Landsat-8 MNDWI ref.",
            "Refined Lee 3×3",
            "Target Region Search + KI/LM threshold + region growing + SRTM (>15°) + median 3×3",
            "VV OA 98.82%–99.05%; Kappa 0.91–0.925; Global Otsu Kappa 0.34",
            "Motivates focused bimodal ROI, pre-flood water exclusion, SRTM mask, and MNDWI ref.",
        ],
        [
            R("Markert et al. (2020) {{markert2020}}"),
            "S1 IW VV (10 m), Myanmar & Cambodia; 3,787 PlanetScope samples",
            "Lee-Sigma on GRD & RTC",
            "Bmax Otsu & Edge Otsu + HAND < 30 m (no Opening/Closing tested)",
            "F1: Edge-RTC 0.879 ± 0.009; Edge-GRD 0.846 ± 0.012; OA 0.943",
            "SE Asia agricultural VV benchmark; Edge Otsu replicated here as external comparator C1.",
        ],
        [
            R("Tiwari et al. (2020) {{tiwari2020}}"),
            "S1 GRD VV (10 m), Kerala, India 2018; S2 MSI visual ref.",
            "Lee Filter 5×5 in GEE",
            "Global Otsu automatic thresholding (no binary morphology tested)",
            "Results OA 94.73% / 94.71%; Kappa 0.87 / 0.88 (no F1/IoU)",
            "Close operational baseline (Lee 5×5 + Global Otsu in GEE) without morphology/connectivity.",
        ],
        [
            R("Mullissa et al. (2021) {{mullissa2021}}"),
            "S1 GRD IW ARD in GEE (10 m spacing; ~20×22 m eff. res.), Borneo",
            "Boxcar, Lee, Gamma MAP, Refined Lee, Lee-Sigma (linear scale)",
            "ARD preprocessing framework (no flood segmentation/morphology)",
            "ENL & CV defined for filter validation (no flood F1 reported)",
            "Linear-scale filtering protocol; clarifies distinction from directional Refined Lee.",
        ],
        [
            R("Csurka et al. (2013) {{csurka2013}}; Cheng et al. (2021) {{cheng2021}}"),
            "Semantic & instance segmentation benchmarks (BMVC / CVPR)",
            "Not applicable (evaluation metrics)",
            "Boundary F1 (BF-score) & Boundary IoU contour evaluation",
            "Demonstrates region IoU insensitivity to boundary errors",
            "Directly motivates our 10 m / 20 m BF1 edge-preservation test for Hypothesis H1.",
        ],
        [
            R("Novresiandi et al. (2024) {{novresiandi2024}}; Kseňak et al. (2026) {{ksenak2026}}"),
            "S1 GRD ARD in GEE (Indonesian rice fields; varied terrain classes)",
            "Boxcar, Median, Lee, Gamma MAP, Refined Lee (3×3–7×7)",
            "Backscatter stability & land-cover classification (ENL, PSNR, SSIM)",
            "Filter type & window size strongly alter ENL and edge sharpness",
            "Validates ENL and filter window sensitivity in Indonesian agricultural SAR.",
        ],
        [
            R("Travert et al. (2026) {{travert2026}}"),
            "S1 GRD VH (10 m), Garonne River, France (2019 & 2021); hydrodynamic ref.",
            "None, Median, Lee, Lee-Sigma, Frost (3/5/7), SAR2SAR (26 configs)",
            "Otsu, KI, quad-tree, active contour, CNN, RF + hole filling & patch removal",
            "CNN F1 0.80–0.94; RF 0.76–0.93; SAR2SAR highest ENL",
            "Motivates factorial evaluation & gap; area post-processing replicated as comparator C2.",
        ],
    ]
    b.add_full_width_table(
        caption="TABLE I. COMPARISON OF REPRESENTATIVE BENCHMARK STUDIES AND FOUNDATIONAL LITERATURE",
        headers=t1_headers,
        rows=t1_rows,
        col_widths_cm=[2.6, 3.1, 2.4, 3.3, 3.0, 3.5],
        footnote=R(
            "Note: Cross-study accuracy figures are not directly comparable due to differing reference data "
            "(hydrodynamic simulations, PlanetScope, Landsat-8, Sentinel-2) and land-cover regimes. "
            "Edge Otsu {{markert2020}} and area-based patch removal/hole filling {{travert2026}} are implemented under identical Demak data "
            "and masking protocols in Sections III–IV for direct comparison."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #9, #11",
        align_cols=["L", "L", "L", "L", "L", "L"],
    )

    # ==================== SECTION III: MATERIALS AND METHOD ====================
    b.add_section_heading("III. Materials and Method")

    b.add_subsection_heading("A. Study Area, Multi-Acquisition Data, and Grid Standardization")
    b.add_body_paragraph(
        R(
            f"The study region covers the Karanganyar–Gajah Pantura corridor in Demak Regency, Central Java, bounded by "
            f"110.68°E–110.82°E and 6.90°S–6.79°S (full ROI area = {roi_km2:.2f} km², approximately 15.5 km × 12.2 km), "
            f"encompassing low-elevation alluvial rice paddies, irrigation channels, the Wulan River levee system, and "
            f"ribbon settlements along the Pantura National Road {{{{rdi2024,kompas2024}}}} (Fig. 1a). Focusing on this "
            f"inland agricultural corridor excludes western coastal aquaculture ponds (e.g., Sayung) that confound "
            f"permanent brackish water with episodic riverine inundation while retaining high floodwater proportions "
            f"(>15%) required for bimodal Otsu separation {{{{cao2019}}}}."
        )
    )
    b.add_body_paragraph(
        R(
            "To resolve temporal-lag confounding identified in single-date evaluations, we audited all Sentinel-1 IW GRD "
            "VV, Sentinel-2 SR Harmonized (tile 49MDN), and Landsat-9 OLI-2 Collection 2 Level-2 acquisitions over the "
            "ROI from January to April 2024. Dense cloud cover rendered all Sentinel-2 scenes between March 3 and March 18 "
            "0.0% clear over the ROI, leaving March 23 (78.4% clear) as the first post-breach Sentinel-2 observation. "
            "However, catalog inspection revealed a 93.0%-clear Landsat-9 acquisition on March 26 (only 1.8 days before "
            "Descending Sentinel-1 on March 27) and an 80.7%-clear Sentinel-2 acquisition on April 12 (8.0 hours before "
            "Ascending Sentinel-1 on the same day). We therefore construct four cross-acquisition pairs spanning every "
            "hydrological phase and both satellite viewing geometries (Table II): Scene 1 (15 Mar Descending vs. S2 23 "
            "Mar, Δt = −7.2 d, pre-breach lag diagnosis), Scene 2 (19 Mar Ascending vs. S2 23 Mar, Δt = −3.7 d, "
            "post-breach peak), Scene 3 (27 Mar Descending—identical orbit 76 as Scene 1—vs. Landsat-9 26 Mar, Δt = "
            "+1.8 d), and Scene 4 (12 Apr Ascending vs. S2 12 Apr, Δt = +8 h, same-day recession)."
        ),
        rev_tag="Rev. #2, #3, #4, #7",
    )
    b.add_body_paragraph(
        R(
            "All radar, optical, and topographic layers are explicitly standardized onto a single projected coordinate "
            "reference system—WGS 84 / UTM Zone 49S (EPSG:32749)—at a uniform 10 m × 10 m grid (nominal pixel spacing). "
            "Although Sentinel-1 IW GRD products are delivered at 10 m pixel spacing in GEE, their effective "
            "spatial resolution is approximately 20 m × 22 m (range × azimuth) with ~4.4 nominal looks "
            "{{mullissa2021}}. Consequently, a 3×3 binary morphological structuring element spans 30 m × 30 m (roughly "
            "1.5 effective resolution cells), while a 5×5 speckle window spans 50 m × 50 m (~2.5 resolution cells). "
            "Sentinel-2 Band 11 (native 20 m) and Landsat-9 SR_B3/SR_B6 (native 30 m) are explicitly resampled to the "
            "10 m EPSG:32749 grid using bilinear interpolation prior to computing MNDWI = (Green − SWIR1)/(Green + "
            "SWIR1) {{xu2006}}. Both Sentinel-1 GRD (terrain-corrected in GEE via SRTM/Copernicus DEM) and Sentinel-2 "
            "L2A/Landsat-9 L2 products are natively orthorectified in UTM Zone 49S; residual sub-pixel co-registration "
            "offsets are accommodated by evaluating boundary fidelity at both 1-pixel (10 m) and 2-pixel (20 m) "
            "tolerances. Cloud, cloud-shadow, cirrus, and NoData pixels are excluded via Sentinel-2 SCL classes "
            "{0, 1, 3, 8, 9, 10} and Landsat-9 QA_PIXEL bits {1, 2, 3, 4}."
        ),
        rev_tag="Rev. #3, #6",
    )

    # TABLE II: Complete Multi-Acquisition Metadata & Mask Areas (#3, #4, #7)
    t2_headers = [
        "Scene / Composite", "Sensor & Exact Image ID (system:index)", "Orbit / Pass & Angle (°)",
        "Ref. Sensor & Date (Δt)", "Full ROI / Valid Eval (km²)", "Ref. Water (%)"
    ]
    pre_d_ang = pre_desc["angle"]
    pre_a_ang = pre_asc["angle"]
    t2_rows = [
        [
            "Pre-Flood Desc\n(Jan 2024, n=3)",
            "S1A_IW_GRDH median: 20240103, 20240115, 20240127",
            f"Orb 76 / DESC\n{pre_d_ang['angle_mean']:.2f} ± {pre_d_ang['angle_stdDev']:.2f}",
            "Used for Scenes 1 & 3\n(slope excl. " + f"{pre_desc['areas']['slope_excl_km2']:.2f} km²)",
            f"{roi_km2:.2f} / {pre_desc['areas']['valid_km2']:.2f}\n(perm excl. {pre_desc['areas']['perm_water_excl_km2']:.2f})",
            "—",
        ],
        [
            "Pre-Flood Asc\n(Jan 2024, n=3)",
            "S1A_IW_GRDH median: 20240107, 20240119, 20240131",
            f"Orb 127 / ASC\n{pre_a_ang['angle_mean']:.2f} ± {pre_a_ang['angle_stdDev']:.2f}",
            "Used for Scenes 2 & 4\n(slope excl. " + f"{pre_asc['areas']['slope_excl_km2']:.2f} km²)",
            f"{roi_km2:.2f} / {pre_asc['areas']['valid_km2']:.2f}\n(perm excl. {pre_asc['areas']['perm_water_excl_km2']:.2f})",
            "—",
        ],
        [
            "Scene 1\n(Early / Pre-Breach)",
            "S1A_IW_GRDH_1SDV_20240315T221739_..._7AD8\nRef: S2 20240323T023531_..._T49MDN",
            f"Orb 76 / DESC\n{s1['s1_angle']['angle_mean']:.2f} ± {s1['s1_angle']['angle_stdDev']:.2f}",
            "S2 SR (2024-03-23)\nΔt = −7.2 d (12.5% tile cld)",
            f"{roi_km2:.2f} / {s1['eval_intersection_km2']:.2f}\n(clear {s1['clear_area_km2']:.2f})",
            f"{s1['ref_water_prop_valid_clear']*100:.1f}%",
        ],
        [
            "Scene 2\n(Post-Breach Peak)",
            "S1A_IW_GRDH_1SDV_20240319T105853_..._0E6E\nRef: S2 20240323T023531_..._T49MDN",
            f"Orb 127 / ASC\n{s2['s1_angle']['angle_mean']:.2f} ± {s2['s1_angle']['angle_stdDev']:.2f}",
            "S2 SR (2024-03-23)\nΔt = −3.7 d (12.5% tile cld)",
            f"{roi_km2:.2f} / {s2['eval_intersection_km2']:.2f}\n(clear {s2['clear_area_km2']:.2f})",
            f"{s2['ref_water_prop_valid_clear']*100:.1f}%",
        ],
        [
            "Scene 3\n(Sustained, Same Orb)",
            "S1A_IW_GRDH_1SDV_20240327T221739_..._068A\nRef: LC09_120065_20240326",
            f"Orb 76 / DESC\n{s3['s1_angle']['angle_mean']:.2f} ± {s3['s1_angle']['angle_stdDev']:.2f}",
            "L9 OLI-2 (2024-03-26)\nΔt = +1.8 d (93.0% clear)",
            f"{roi_km2:.2f} / {s3['eval_intersection_km2']:.2f}\n(clear {s3['clear_area_km2']:.2f})",
            f"{s3['ref_water_prop_valid_clear']*100:.1f}%",
        ],
        [
            "Scene 4\n(Same-Day Recess.)",
            "S1A_IW_GRDH_1SDV_20240412T105852_..._A155\nRef: S2 20240412T023531_..._T49MDN",
            f"Orb 127 / ASC\n{s4['s1_angle']['angle_mean']:.2f} ± {s4['s1_angle']['angle_stdDev']:.2f}",
            "S2 SR (2024-04-12)\nΔt = +8.0 h (80.7% clear)",
            f"{roi_km2:.2f} / {s4['eval_intersection_km2']:.2f}\n(clear {s4['clear_area_km2']:.2f})",
            f"{s4['ref_water_prop_valid_clear']*100:.1f}%",
        ],
    ]
    b.add_full_width_table(
        caption="TABLE II. MULTI-ACQUISITION METADATA, ORBIT GEOMETRY, PROJECTION (EPSG:32749, 10 M), AND MASK COVERAGE",
        headers=t2_headers,
        rows=t2_rows,
        col_widths_cm=[2.6, 4.9, 2.3, 3.2, 3.2, 1.7],
        footnote=(
            "Note: Full archived scene IDs are stored in data/runs/sinta2_2026-12-18/full_results.json. "
            "B11 (20 m) and L9 SR_B3/SR_B6 (30 m) are bilinearly resampled to EPSG:32749 10 m. "
            "Valid Eval area represents the exact spatial intersection valid_mask ∩ clear_sky_mask."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #2, #3, #4, #7, #11",
        align_cols=["L", "L", "C", "L", "C", "C"],
    )

    b.add_subsection_heading("B. Symmetric Masking, Linear Speckle Filtering, and Factorial Design")
    b.add_body_paragraph(
        R(
            f"To isolate newly inundated floodwater symmetrically in both SAR predictions and optical reference labels, "
            f"we construct a composite validity mask (valid_mask) intersecting two binary criteria: (1) topographic "
            f"slope < 5° derived from 30 m SRTMGL1_003 {{{{farr2007}}}} to suppress radar layover/shadow (excluding "
            f"{pre_desc['areas']['slope_excl_km2']:.2f} km²), and (2) orbit-matched pre-flood permanent water "
            f"exclusion using the January 2024 median VV composite (< −16.0 dB; excluding "
            f"{pre_desc['areas']['perm_water_excl_km2']:.2f} km² on Descending Orbit 76 and "
            f"{pre_asc['areas']['perm_water_excl_km2']:.2f} km² on Ascending Orbit 127). Matching pre-flood orbit "
            f"direction and incidence angle ({pre_d_ang['angle_mean']:.2f}° Descending; {pre_a_ang['angle_mean']:.2f}° Ascending) "
            f"avoids cross-orbit viewing-geometry bias. The same valid_mask is enforced symmetrically on the reference "
            f"mask, the Otsu histogram population, and every post-morphology binary flood map so that dilation in Closing "
            f"cannot bleed into masked pixels."
        ),
        rev_tag="Rev. #4, #7",
    )
    b.add_body_paragraph(
        R(
            "Speckle reduction is performed strictly in the linear power domain on an ROI buffered outward by 250 m "
            "(25 pixels) before clipping, guaranteeing that ROI boundary pixels never suffer zero-padding or masked-"
            "neighbor distortion. Backscatter in decibels is converted to linear intensity I = 10^(σ⁰_dB / 10) "
            "{{mullissa2021}}. Three filter treatments are compared: (1) Unfiltered Raw GRD, (2) 5×5 square Median "
            "filter, and (3) a non-directional 5×5 Local Adaptive Lee filter {{lee1980,travert2026}}. Unlike the "
            "eight-direction edge-aligned Refined Lee filter in Mullissa et al. {{mullissa2021}}, the Local Adaptive "
            "Lee estimator computes isotropic local mean μ_I and variance Var(I) within a 5×5 square kernel (radius r=2) "
            "and estimates the speckle-free signal variance using the nominal Sentinel-1 IW GRD speckle variance "
            "σ_v² = 1 / 4.4:"
        ),
        rev_tag="Rev. #5",
    )
    b.add_equation("Var(R) = max( 0, [Var(I) − μ_I² · σ_v²] / [1 + σ_v²] )", "1", rev_tag="Rev. #5")
    b.add_equation("W = min( 1, max( 0, Var(R) / max(Var(I), 10⁻¹⁰) ) )", "2", rev_tag="Rev. #5")
    b.add_equation("R̂ = μ_I + W · (I − μ_I),     σ̂⁰_dB = 10 · log₁₀( max(R̂, 10⁻¹⁰) )", "3", rev_tag="Rev. #5")
    b.add_body_paragraph(
        R(
            "Zero-clipping in (1) handles negative signal variance estimates inside highly homogeneous open water "
            "(forcing W → 0 so R̂ → μ_I, maximizing smoothing), while the 10⁻¹⁰ floor in (2)–(3) prevents division-by-"
            "zero or logarithmic singularities. Near sharp land–water edges where Var(I) >> μ_I²·σ_v², W approaches 1, "
            "preserving local contrast."
        ),
        rev_tag="Rev. #5",
    )

    b.add_subsection_heading("C. Thresholding, Binary Morphology (K1–K9), and External Comparators (C1–C2)")
    b.add_body_paragraph(
        R(
            "For each filter group, Global Otsu thresholding {{otsu1979}} maximizes between-class variance over a fixed "
            "350-bucket histogram spanning [−30, +5] dB (0.1 dB bin resolution) computed strictly over valid_mask "
            "pixels. Each initial binary flood map (σ̂⁰_dB < T_Otsu ∧ valid_mask) is subjected to three 3×3 square "
            "morphological post-processing treatments—None, Opening (erosion followed by dilation, B ∘ E), and Closing "
            "(dilation followed by erosion, B • E)—followed by symmetric valid_mask intersection, yielding the nine "
            "factorial configurations K1–K9: Raw (K1 None [baseline], K2 Opening, K3 Closing), Median 5×5 (K4 None, "
            "K5 Opening, K6 Closing), and Local Adaptive Lee 5×5 (K7 None, K8 Opening, K9 Closing)."
        )
    )
    b.add_body_paragraph(
        R(
            "To benchmark the factorial matrix against replicable state-of-the-art operational methods under the exact "
            "same grid, masks, and evaluation protocol, we implement two external comparators on Local Adaptive Lee 5×5 "
            "imagery: (1) C1 — Edge Otsu {{markert2020}}, which applies a Canny edge detector to an initial coarse mask "
            "(−15 dB), buffers detected transitions by 50 m (5 pixels) to create a balanced water/land boundary sample, "
            "and derives the Otsu threshold exclusively from this edge-buffered histogram; and (2) C2 — Area-Based "
            "Post-Processing {{travert2026}}, which takes the Global Otsu binary map (K7), eliminates isolated 4-"
            "connected flood patches smaller than 50 pixels (0.50 ha), and fills interior non-flood holes smaller than "
            "50 pixels before re-applying valid_mask."
        ),
        rev_tag="Rev. #9",
    )

    b.add_subsection_heading("D. Evaluation Metrics: Accuracy, Boundary Fidelity, Connectivity, and Blind ENL")
    b.add_body_paragraph(
        R(
            "All configurations (K1–K9, C1, C2) are evaluated inside the identical clear-sky valid domain "
            "(eval_mask = valid_mask ∩ clear_sky_mask) on EPSG:32749 at 10 m, archiving exact pixel counts TP, FP, FN, "
            "TN, denominator N_eval = TP + FP + FN + TN, Precision, Recall, F1-Score, IoU, Overall Accuracy (OA), and "
            "Cohen's Kappa, alongside flood extent in both valid clear-sky area and full ROI. Because aggregate Recall "
            "cannot verify edge-preservation claims (H1), we compute the morphological 1-pixel contour of predicted "
            "(B_P) and reference (B_R) masks inside eval_mask and measure the Boundary F1-Score (BF1) {{csurka2013,cheng2021}} "
            "at both 1-pixel (10 m) and 2-pixel (20 m, matching Sentinel-1 effective resolution) dilation tolerances:"
        ),
        rev_tag="Rev. #5, #6, #7",
    )
    b.add_equation(
        "BF1_d = 2 · (BP_d · BR_d) / (BP_d + BR_d),   BP_d = |B_P ∩ (B_R ⊕ E_d)| / |B_P|,   BR_d = |B_R ∩ (B_P ⊕ E_d)| / |B_R|",
        "4",
        rev_tag="Rev. #5",
    )
    b.add_body_paragraph(
        R(
            "Spatial fragmentation and connectivity are evaluated using BOTH 4-neighbor (N_CC,4) and 8-neighbor "
            "(N_CC,8) polygon vectorization via reduceToVectors inside eval_mask, complemented by polygon area "
            "distributions: Largest Component Ratio (LCR %, share of total flooded area contained in the single largest "
            "contiguous polygon), median polygon area (ha), and isolated speck fraction (<5 pixels / <0.05 ha). "
            "Additionally, to evaluate linear infrastructure continuity directly, F1, BF1_2px, N_CC,4, and LCR are "
            "measured within three named corridor sub-ROIs (Fig. 1a): Corridor A (Pantura National Road, 110.71°–110.79°E, "
            "6.88°–6.82°S), Corridor B (Sungai Wulan Embankment, 110.76°–110.82°E, 6.89°–6.83°S), and Corridor C "
            "(Northern Agricultural Drainage Network, 110.68°–110.76°E, 6.84°–6.79°S)."
        ),
        rev_tag="Rev. #5, #6, #8",
    )
    b.add_body_paragraph(
        R(
            f"To guarantee unbiased ENL estimation (ENL = μ_lin² / σ²_lin), N = {len(enl_rois)} independent homogeneous "
            f"open-water patches (160 m × 160 m, 256 pixels each, spaced ≥0.9 km apart; Fig. 1a) were selected strictly "
            f"blind from optical imagery alone—requiring Sentinel-2 MNDWI > 0.45 and NDVI < −0.10 eroded inward by 80 m "
            f"intersected with Landsat-9 MNDWI > 0.15 eroded inward by 60 m—without inspecting any SAR image or filter "
            f"output. Identical patch geometries are applied across Raw, Median 5×5, and Local Adaptive Lee 5×5 for "
            f"Scenes 1, 2, and 3, reporting linear-scale mean, variance, and cross-patch ENL spread."
        ),
        rev_tag="Rev. #1",
    )

    b.add_subsection_heading("E. Physical Error Diagnostics and Sensitivity Protocols")
    b.add_body_paragraph(
        R(
            "Four targeted validation diagnostics address label uncertainty and parameter robustness: (1) Physical "
            "verification of Scene 1 FN blocks and southeastern FP anomalies by tracking their mean/median VV (dB) "
            "backscatter across March 15, March 19, and March 27, plus evaluating Scene 1 on an independently confirmed "
            "temporally stable subset (where Sentinel-2 Mar 23 and Landsat-9 Mar 26 agree and |VV_Mar19 − VV_Mar15| < "
            "2.0 dB); (2) MNDWI reference threshold sensitivity across {−0.10, −0.05, 0.00, +0.05, automated Otsu-MNDWI} "
            "quantified via Spearman rank correlation (ρ) of K1–K9 rankings; (3) Pre-flood permanent-water mask "
            "sensitivity comparing {−15, −16, −17, −18 dB} against JRC Global Surface Water occurrence ≥80% "
            "{{pekel2016}}; (4) Speckle filter window sensitivity (3×3, 5×5, 7×7) for Median+Closing and Local Adaptive "
            "Lee+Closing; and (5) Independent land-cover stratification using 10 m ESA WorldCover 2021 (Cropland, "
            "Built-up, Permanent Water) to characterize optical MNDWI/NDVI and radar VV uncertainty."
        ),
        rev_tag="Rev. #2, #3, #4, #5",
    )

    # FIGURE 1: Study Area RGB + Corridors + Blind ENL ROIs & ENL Boxplot
    b.add_full_width_figure(
        FIG_DIR / "fig1_study_area_and_enl.png",
        caption=(
            "Fig. 1. (a) Study area ROI (Sentinel-2 true-color RGB, 23 March 2024) overlaid with the three named "
            "corridor sub-ROIs (C-A: Pantura Corridor, C-B: Wulan Embankment, C-C: Northern Irrigation) and six "
            "optically blind 160 m × 160 m homogeneous open-water patches (E1–E6) used for ENL estimation; "
            "(b) Multi-ROI linear-scale ENL comparison across Raw, Median 5×5, and Local Adaptive Lee 5×5 for "
            "Scenes 1–3 (bars show mean ± SD across N = 6 patches; dots show individual patches; dotted line marks "
            "nominal Sentinel-1 IW GRD ENL ≈ 4.4)."
        ),
        width_cm=17.4,
        rev_tag="Rev. #1, #6",
    )

    # ==================== SECTION IV: RESULTS AND DISCUSSION ====================
    b.add_section_heading("IV. Results and Discussion")

    b.add_subsection_heading("A. Blind Multi-ROI ENL Recalibration and Otsu Threshold Stability")
    b.add_body_paragraph(
        R(
            f"Table III and Fig. 1b report linear-scale ENL across the six optically blind "
            f"160 m × 160 m open-water patches. On the post-breach peak flood acquisition (Scene 2, 19 Mar Ascending), "
            f"Raw SAR ENL averages {enl_s2['raw']['mean']:.2f} ± {enl_s2['raw']['std']:.2f} (median "
            f"{enl_s2['raw']['median']:.2f}, range {enl_s2['raw']['min']:.2f}–{enl_s2['raw']['max']:.2f}), aligning "
            f"closely with the theoretical Sentinel-1 IW GRD multi-look value (~4.4) {{{{mullissa2021}}}}. Both linear "
            f"filters suppress speckle markedly on identical patches: Median 5×5 elevates ENL to "
            f"{enl_s2['median_5x5']['mean']:.2f} ± {enl_s2['median_5x5']['std']:.2f} ({enl2_med_mult:.1f}× Raw), while Local Adaptive "
            f"Lee 5×5 reaches {enl_s2['local_adaptive_lee_5x5']['mean']:.2f} ± "
            f"{enl_s2['local_adaptive_lee_5x5']['std']:.2f} ({enl2_lee_mult:.1f}× Raw, median "
            f"{enl_s2['local_adaptive_lee_5x5']['median']:.2f}). On the earlier pre-breach Scene 1 "
            f"(15 Mar Descending) and post-peak Scene 3 (27 Mar Descending), Raw ENL is lower "
            f"({enl_s1['raw']['mean']:.2f} ± {enl_s1['raw']['std']:.2f} and {enl_s3['raw']['mean']:.2f} ± "
            f"{enl_s3['raw']['std']:.2f}) because deeper specular returns near −24 to −26 dB approach the Sentinel-1 "
            f"noise-equivalent sigma zero (NESZ) floor and localized emergent paddy stems increase linear variance; "
            f"nevertheless, both filters still improve ENL by {min(enl_other_mults):.1f}×–{max(enl_other_mults):.1f}× across the blind patches. These blind multi-ROI "
            f"measurements replace the invalid single-box ENL figures from our preliminary draft."
        ),
        rev_tag="Rev. #1",
    )

    # TABLE IV (Wait: let's number tables sequentially in order of appearance! Table I = Lit, Table II = Metadata,
    # Table III = Blind Multi-ROI ENL, Table IV = Main 4-Scene K1-K9 + Comparators, Table V = Confusion Matrix & Physical Diag,
    # Table VI = Corridor Sub-ROIs, Table VII = Sensitivity!)
    # Let's make sure the numbering is 100% strictly sequential! Let's fix the text reference above to Table III!
    enl_rows = []
    for p in data["blind_enl"]["by_scene"]["Scene2_Mar19_S2"]["patches"]:
        enl_rows.append([
            p["roi_id"],
            f"{p['center_lon']:.4f}, {p['center_lat']:.4f}",
            f"{p['size_m']}×{p['size_m']} ({p['n_pixels']})",
            f"{p['raw_db_mean']:.2f} ± {p['raw_db_std']:.2f}",
            f"{p['raw_lin_mean']:.4f} / {p['raw_lin_var']:.2e}",
            f"{p['enl_raw']:.2f}",
            f"{p['enl_med']:.2f}",
            f"{p['enl_lee']:.2f}",
        ])
    enl_rows.append([
        "Scene 2 Mean ± SD", "All 6 Blind ROIs", "160×160 m", "—", "Linear scale",
        f"{enl_s2['raw']['mean']:.2f} ± {enl_s2['raw']['std']:.2f}",
        f"{enl_s2['median_5x5']['mean']:.2f} ± {enl_s2['median_5x5']['std']:.2f}",
        f"{enl_s2['local_adaptive_lee_5x5']['mean']:.2f} ± {enl_s2['local_adaptive_lee_5x5']['std']:.2f}",
    ])
    enl_rows.append([
        "Scene 1 Mean ± SD", "Same 6 ROIs (15 Mar)", "160×160 m", "—", "Pre-breach Desc",
        f"{enl_s1['raw']['mean']:.2f} ± {enl_s1['raw']['std']:.2f}",
        f"{enl_s1['median_5x5']['mean']:.2f} ± {enl_s1['median_5x5']['std']:.2f}",
        f"{enl_s1['local_adaptive_lee_5x5']['mean']:.2f} ± {enl_s1['local_adaptive_lee_5x5']['std']:.2f}",
    ])
    enl_rows.append([
        "Scene 3 Mean ± SD", "Same 6 ROIs (27 Mar)", "160×160 m", "—", "Sustained Desc",
        f"{enl_s3['raw']['mean']:.2f} ± {enl_s3['raw']['std']:.2f}",
        f"{enl_s3['median_5x5']['mean']:.2f} ± {enl_s3['median_5x5']['std']:.2f}",
        f"{enl_s3['local_adaptive_lee_5x5']['mean']:.2f} ± {enl_s3['local_adaptive_lee_5x5']['std']:.2f}",
    ])
    b.add_full_width_table(
        caption="TABLE III. BLIND MULTI-ROI EQUIVALENT NUMBER OF LOOKS (ENL) ON OPTICALLY SELECTED OPEN-WATER PATCHES",
        headers=["Patch ID", "Center (Lon, Lat)", "Size (m / px)", "Raw VV (dB)", "Raw Lin. μ / σ²", "ENL Raw", "ENL Med 5×5", "ENL Lee 5×5"],
        rows=enl_rows,
        col_widths_cm=[2.6, 2.7, 2.2, 2.3, 3.0, 1.6, 1.7, 1.8],
        footnote=(
            "Note: All six 160 m × 160 m patches were selected purely from optical Sentinel-2 & Landsat-9 interior "
            "open-water masks without inspecting SAR filter outputs. Identical geometries were evaluated across Raw, "
            "Median 5×5, and Local Adaptive Lee 5×5 on linear intensity (I = 10^(VV/10))."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #1, #11",
        align_cols=["L", "C", "C", "C", "C", "C", "C", "C"],
        bold_row_indices={len(enl_rows) - 3},
    )

    b.add_body_paragraph(
        R(
            f"Across all four acquisitions, Global Otsu thresholds remain tightly clustered within each scene "
            f"(variation ≤ 0.30 dB across Raw, Median, and Local Adaptive Lee): Scene 1 ({s1['th_raw']:.2f} / "
            f"{s1['th_med']:.2f} / {s1['th_lee']:.2f} dB; C1 Edge Otsu = {s1['th_c1_edge_otsu']:.2f} dB), Scene 2 "
            f"({s2['th_raw']:.2f} / {s2['th_med']:.2f} / {s2['th_lee']:.2f} dB; C1 = {s2['th_c1_edge_otsu']:.2f} dB), "
            f"Scene 3 ({s3['th_raw']:.2f} / {s3['th_med']:.2f} / {s3['th_lee']:.2f} dB; C1 = {s3['th_c1_edge_otsu']:.2f} dB), "
            f"and Scene 4 ({s4['th_raw']:.2f} / {s4['th_med']:.2f} / {s4['th_lee']:.2f} dB; C1 = {s4['th_c1_edge_otsu']:.2f} dB). "
            f"Within each filter family (K1=K2=K3, K4=K5=K6, K7=K8=K9), thresholds are mathematically identical because "
            f"binary morphology operates post-thresholding; across filters, speckle reduction narrows within-class "
            f"variance without markedly shifting the water and land class means (Fig. 4, bottom row)."
        ),
        rev_tag="Rev. #7",
    )

    b.add_subsection_heading("B. Cross-Acquisition Evaluation (Scenes 1–4) and Temporal-Lag Rank Reversal")
    b.add_body_paragraph(
        R(
            f"Table IV and Fig. 2 summarize the unified evaluation across all four acquisitions (44 documented runs). "
            f"Our central empirical discovery directly addresses the temporal-lag question: under the pre-breach "
            f"7.2-day lag of Scene 1 (15 Mar vs. S2 23 Mar), Recall is depressed to "
            f"{m_s1['K2']['recall']:.4f}–{m_s1['K3']['recall']:.4f} and unfiltered K3 appears to rank first on pixel "
            f"F1 ({m_s1['K3']['f1']:.4f}) over filtered K6 ({m_s1['K6']['f1']:.4f}) and K9 ({m_s1['K9']['f1']:.4f}). "
            f"However, once the SAR acquisition captures the post-breach peak (Scene 2, 19 Mar, Δt = −3.7 d), pixel F1 "
            f"surges by +0.22 to +0.26 across all configurations, and the ranking REVERSES: filtered K6 "
            f"(F1 = {m_s2['K6']['f1']:.4f}, IoU = {m_s2['K6']['iou']:.4f}) and K9 (F1 = {m_s2['K9']['f1']:.4f}, "
            f"IoU = {m_s2['K9']['iou']:.4f}) outperform unfiltered K3 (F1 = {m_s2['K3']['f1']:.4f}, "
            f"IoU = {m_s2['K3']['iou']:.4f}) as well as baseline K1 ({m_s2['K1']['f1']:.4f})."
        ),
        rev_tag="Rev. #0, #2, #7, #8",
    )
    b.add_body_paragraph(
        R(
            f"This rank reversal is not an artifact of orbit change: on Scene 3 (27 Mar Descending—identical "
            f"Orbit 76 viewing geometry to Scene 1—validated against near-coincident 93.0%-clear Landsat-9 on 26 Mar, "
            f"Δt = +1.8 d), filtered K6 (F1 = {m_s3['K6']['f1']:.4f}) and K9 (F1 = {m_s3['K9']['f1']:.4f}) again "
            f"outperform unfiltered K3 (F1 = {m_s3['K3']['f1']:.4f}) while raising 20 m Boundary F1 from "
            f"{m_s3['K3']['bf1_2px']:.4f} (K3) to {m_s3['K9']['bf1_2px']:.4f} (K9, {s3_bf1_gain:+.4f}). On the same-day recession "
            f"acquisition (Scene 4, 12 Apr, Δt = +8 h, water fraction {s4['ref_water_prop_valid_clear']*100:.1f}%), "
            f"Global Otsu shifts bright under class imbalance, inflating false-positive land specks "
            f"(Precision = {m_s4['K1']['precision']:.4f}–{m_s4['K7']['precision']:.4f}) and inverting the morphological "
            f"ranking across all three filters: Opening (K2 = {m_s4['K2']['f1']:.4f}, K5 = {m_s4['K5']['f1']:.4f}, "
            f"K8 = {m_s4['K8']['f1']:.4f}) outperforms None and Closing (K3 = {m_s4['K3']['f1']:.4f}, "
            f"K6 = {m_s4['K6']['f1']:.4f}, K9 = {m_s4['K9']['f1']:.4f}) by pruning false-positive specks rather than "
            f"dilating them. By contrast, across all three flood-phase scenes (Scenes 1–3, water fraction 24%–41%), "
            f"Closing ranks highest in F1 and Recall in 9 of 9 filter–scene pairs, and the strict ordering "
            f"Closing > None > Opening holds across 6 of 6 speckle-filtered pairs (while Raw Opening K2 edges K1 on "
            f"Scenes 2–3 by pruning severe dark-speck FPs at the cost of −0.038 to −0.081 Recall). Small intra-filter "
            f"F1 margins (e.g., K6 − K4 = {k6_k4_s1_diff:+.4f} on Scene 1 and {k6_k4_s2_diff:+.4f} on Scene 2; "
            f"K9 − K7 = {k9_k7_s2_diff:+.4f} on Scene 2) are interpreted descriptively: individual gains are modest "
            f"(0.002–0.010), yet their cross-scene directional consistency confirms Hypotheses H2 and H3 specifically "
            f"under bimodal flood-phase regimes."
        ),
        rev_tag="Rev. #2, #5, #7",
    )
    b.add_body_paragraph(
        R(
            f"Benchmarking against external comparators reveals clear regime-dependent trade-offs (Table IV, Fig. 2). "
            f"Comparator C1 (Edge Otsu {{{{markert2020}}}}) trails Global Otsu on high-inundation Scenes 1–3 (F1 = "
            f"{m_s1['C1_EdgeOtsu']['f1']:.4f}, {m_s2['C1_EdgeOtsu']['f1']:.4f}, and {m_s3['C1_EdgeOtsu']['f1']:.4f}) "
            f"because edge-buffered thresholding shifts darker when vegetated margins dominate; conversely, during the "
            f"same-day recession phase (Scene 4, water fraction {s4['ref_water_prop_valid_clear']*100:.1f}%), C1 "
            f"resolves Global Otsu's false-positive collapse—lifting Precision to {m_s4['C1_EdgeOtsu']['precision']:.4f}, "
            f"achieving the highest 20 m Boundary F1 ({m_s4['C1_EdgeOtsu']['bf1_2px']:.4f}) of all 11 methods, and "
            f"outperforming every filtered Global Otsu Closing variant (F1 = {m_s4['C1_EdgeOtsu']['f1']:.4f} vs. K6 "
            f"{m_s4['K6']['f1']:.4f} and K9 {m_s4['K9']['f1']:.4f}), confirming theoretical predictions that edge "
            f"sampling mitigates low-water histogram imbalance {{{{markert2020,cao2019}}}}. "
            f"Comparator C2 (Area-Based Patch Removal + Hole Filling <50 px on Lee 5×5 {{{{travert2026}}}}) matches or "
            f"slightly exceeds K9 across post-breach Scenes 2–4 (F1 = {m_s2['C2_AreaPostProc']['f1']:.4f}, "
            f"{m_s3['C2_AreaPostProc']['f1']:.4f}, and {m_s4['C2_AreaPostProc']['f1']:.4f}) while yielding the lowest "
            f"polygon count across all scenes (e.g., {_fmt_int(m_s2['C2_AreaPostProc']['n_cc_4'])} components on Scene 2, "
            f"−{cc_drop_c2_s2:.1f}% vs. K1), though with slightly lower 20 m Boundary F1 on Scene 2 "
            f"({m_s2['C2_AreaPostProc']['bf1_2px']:.4f} vs. K9's {m_s2['K9']['bf1_2px']:.4f}) due to removal of valid "
            f"sub-0.5 ha flood pockets."
        ),
        rev_tag="Rev. #9",
    )

    # TABLE IV: Main Unified Evaluation Matrix (Scene 2 Primary Peak + Cross-Scene F1/BF1/CC4 Comparison — Full Width!)
    t4_headers = [
        "Code", "Treatment (Filter + Post-Proc.)",
        "S2 Prec", "S2 Rec", "S2 F1", "S2 IoU", "S2 BF1\n(20m)", "S2 N_CC4\n(N_CC8)", "S2 LCR%\n(Specks%)",
        "S1 F1\n(−7.2d)", "S3 F1\n(+1.8d L9)", "S4 F1\n(+8h S2)"
    ]
    label_short = {
        "K1": "Raw + None (Baseline)",
        "K2": "Raw + Opening 3×3",
        "K3": "Raw + Closing 3×3",
        "K4": "Median 5×5 + None",
        "K5": "Median 5×5 + Opening 3×3",
        "K6": "Median 5×5 + Closing 3×3",
        "K7": "Local Lee 5×5 + None",
        "K8": "Local Lee 5×5 + Opening 3×3",
        "K9": "Local Lee 5×5 + Closing 3×3",
        "C1_EdgeOtsu": "C1: Lee 5×5 + Edge Otsu",
        "C2_AreaPostProc": "C2: Lee 5×5 + Area Post (<50px)",
    }
    t4_rows = []
    for code, desc in label_short.items():
        r2 = m_s2[code]
        t4_rows.append([
            code.split("_")[0],
            desc,
            _fmt_f(r2["precision"]),
            _fmt_f(r2["recall"]),
            _fmt_f(r2["f1"]),
            _fmt_f(r2["iou"]),
            _fmt_f(r2["bf1_2px"]),
            f"{_fmt_int(r2['n_cc_4'])}\n({_fmt_int(r2['n_cc_8'])})",
            f"{r2['largest_comp_ratio_pct']:.1f}%\n({r2['specks_lt_5px_pct']:.0f}%)",
            _fmt_f(m_s1[code]["f1"]),
            _fmt_f(m_s3[code]["f1"]),
            _fmt_f(m_s4[code]["f1"]),
        ])
    b.add_full_width_table(
        caption="TABLE IV. UNIFIED MULTI-ACQUISITION EVALUATION OF K1–K9 AND EXTERNAL COMPARATORS (C1–C2) ON EPSG:32749 (10 M)",
        headers=t4_headers,
        rows=t4_rows,
        col_widths_cm=[1.0, 3.8, 1.25, 1.25, 1.25, 1.25, 1.3, 1.65, 1.55, 1.2, 1.2, 1.2],
        footnote=(
            f"Note: S2 columns detail peak-flood Scene 2 (19 Mar Asc vs. S2 23 Mar, N_eval = {_fmt_int(m_s2['K1']['n_eval_pixels'])} px, "
            f"valid intersection = {s2['eval_intersection_km2']:.2f} km²). Rightmost three columns compare pixel F1 across "
            f"Scene 1 (15 Mar Desc, Δt = −7.2 d), Scene 3 (27 Mar Desc vs. L9 26 Mar, Δt = +1.8 d), and Scene 4 (12 Apr Asc vs. S2 12 Apr, Δt = +8 h). "
            f"LCR% = Largest Component Ratio; Specks% = share of 4-connected polygons < 5 pixels (< 0.05 ha). Bold rows highlight top balanced configurations."
        ),
        font_size_pt=7.1,
        rev_tag="Rev. #2, #5, #6, #7, #9, #11",
        align_cols=["C", "L", "C", "C", "C", "C", "C", "C", "C", "C", "C", "C"],
        bold_row_indices={5, 8, 10},  # K6, K9, C2
    )

    # FIGURE 2: Cross-acquisition F1 & BF1 across all 4 scenes
    b.add_full_width_figure(
        FIG_DIR / "fig2_cross_acquisition_f1_bf1.png",
        caption=(
            "Fig. 2. Cross-acquisition comparison of Pixel F1-Score (blue) and 20 m Boundary F1-Score (green) across "
            "K1–K9 and external comparators C1 (Edge Otsu) and C2 (Area Post-Processing) for (a) Scene 1 (Δt = −7.2 d), "
            "(b) Scene 2 (Δt = −3.7 d), (c) Scene 3 (Δt = +1.8 d, Landsat-9), and (d) Scene 4 (Δt = +8 h, same-day S2). "
            "Filtered Closing (K6/K9) consistently outperforms unfiltered K3 whenever severe pre-breach lag is absent."
        ),
        width_cm=17.4,
        rev_tag="Rev. #2, #5, #9",
    )

    # TABLE V: Archived Confusion Matrix (TP/FP/FN/TN) & Evaluation Denominators (#7)
    t5_headers = ["Scene & Config", "N_eval (px)", "TP (px)", "FP (px)", "FN (px)", "TN (px)", "Valid Flood (km²)", "Full ROI Flood (km²)", "OA / Kappa"]
    t5_rows = []
    for sk_lbl, mset in [("S1 (15 Mar)", m_s1), ("S2 (19 Mar)", m_s2), ("S3 (27 Mar L9)", m_s3), ("S4 (12 Apr)", m_s4)]:
        for code in ["K1", "K3", "K6", "K9", "C2_AreaPostProc"]:
            r = mset[code]
            cname = code.split("_")[0]
            t5_rows.append([
                f"{sk_lbl} — {cname}",
                _fmt_int(r["n_eval_pixels"]),
                _fmt_int(r["tp"]),
                _fmt_int(r["fp"]),
                _fmt_int(r["fn"]),
                _fmt_int(r["tn"]),
                f"{r['area_valid_km2']:.2f}",
                f"{r['area_roi_km2']:.2f}",
                f"{r['oa']:.4f} / {r['kappa']:.4f}",
            ])
    b.add_full_width_table(
        caption="TABLE V. DOCUMENTED CONFUSION MATRIX COUNTS (TP, FP, FN, TN), PIXEL DENOMINATORS, AND FLOOD AREAS ACROSS SCENES 1–4",
        headers=t5_headers,
        rows=t5_rows,
        col_widths_cm=[3.1, 1.9, 1.75, 1.65, 1.65, 1.85, 1.8, 1.9, 2.3],
        footnote=(
            "Note: All pixel counts are produced by a single deterministic execution (scripts/run_sinta2_full_experiments.py; "
            "archived in data/runs/sinta2_2026-12-18/table_all_scenes_k1_k9_comparators.csv). Valid Flood (km²) is computed "
            "strictly inside eval_mask; Full ROI Flood (km²) includes cloud-obscured southern sectors where SAR detects water."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #7, #11",
        align_cols=["L", "R", "R", "R", "R", "R", "C", "C", "C"],
    )

    b.add_subsection_heading("C. Accuracy–Connectivity Trade-Off, 4-/8-Connectivity, and Component Distributions")
    b.add_body_paragraph(
        R(
            f"Fig. 3 illustrates the revised trade-off landscape between Pixel F1-Score and 4-connected polygon count "
            f"(N_CC,4) on Scene 2 and Scene 3 using distinct filter markers and collision-free leader lines. Raw imagery "
            f"(K1) fractures the flood map into {_fmt_int(m_s2['K1']['n_cc_4'])} (Scene 2) and "
            f"{_fmt_int(m_s3['K1']['n_cc_4'])} (Scene 3) polygons, of which {m_s2['K1']['specks_lt_5px_pct']:.1f}% are "
            f"tiny isolated specks (<5 pixels). Even after Closing (K3), {_fmt_int(m_s2['K3']['n_cc_4'])} polygons "
            f"remain on Scene 2 ({m_s2['K3']['specks_lt_5px_pct']:.1f}% specks) because dilation merges noisy land "
            f"specks without removing them. Inspecting N_CC,4 alone is therefore misleading: Median + Opening (K5) "
            f"reduces Scene 2 components to {_fmt_int(m_s2['K5']['n_cc_4'])} (below K6's {_fmt_int(m_s2['K6']['n_cc_4'])}), "
            f"yet simultaneously degrades F1 ({m_s2['K5']['f1']:.4f} vs. {m_s2['K6']['f1']:.4f}), Recall "
            f"({m_s2['K5']['recall']:.4f} vs. {m_s2['K6']['recall']:.4f}), and 20 m BF1 ({m_s2['K5']['bf1_2px']:.4f} "
            f"vs. {m_s2['K6']['bf1_2px']:.4f}) because initial erosion permanently deletes narrow channels ≤20 m wide. "
            f"Switching from 4-neighbor to 8-neighbor connectivity reduces component counts systematically by "
            f"{min(c8_drops):.1f}%–{max(c8_drops):.1f}% "
            f"(e.g., Scene 2 K9: {_fmt_int(m_s2['K9']['n_cc_4'])} → {_fmt_int(m_s2['K9']['n_cc_8'])}) without altering "
            f"relative configuration rankings. Meanwhile, Largest Component Ratio (LCR) rises from "
            f"{m_s2['K1']['largest_comp_ratio_pct']:.1f}% (K1) to {m_s2['K6']['largest_comp_ratio_pct']:.1f}% (K6), "
            f"{m_s2['K9']['largest_comp_ratio_pct']:.1f}% (K9), and {m_s2['C2_AreaPostProc']['largest_comp_ratio_pct']:.1f}% "
            f"(C2), confirming genuine spatial consolidation of the contiguous flood plain rather than destructive erasure."
        ),
        rev_tag="Rev. #6, #8, #12",
    )

    # FIGURE 3: Revised Trade-off Plot (ZERO OVERLAPPING LABELS — fixes Comment #12!)
    b.add_full_width_figure(
        FIG_DIR / "fig3_tradeoff_f1_vs_cc.png",
        caption=(
            "Fig. 3. Trade-off between Pixel F1-Score and 4-connected polygon fragmentation (N_CC,4, log scale) across "
            "K1–K9 and comparators C1–C2 on (a) Scene 2 (Peak Flood, 19 Mar) and (b) Scene 3 (Near-Coincident, 27 Mar "
            "vs. Landsat-9). Distinct marker shapes distinguish filter families (circles: Raw; squares: Median 5×5; "
            "triangles: Local Adaptive Lee 5×5; diamonds/stars: C1/C2), with short leader lines preventing label overlap."
        ),
        width_cm=17.6,
        rev_tag="Rev. #6, #12",
    )

    b.add_subsection_heading("D. Direct Hypothesis H1 Test: Boundary Fidelity and Named Corridor Evaluation")
    b.add_body_paragraph(
        R(
            f"Table VI directly evaluates 20 m boundary fidelity (BF1_2px) and spatial continuity inside the three "
            f"named corridor sub-ROIs (Fig. 1a) on Scene 2 and Scene 3. Inside the deeply inundated main cores of "
            f"Scene 2—Pantura National Road (C-A) and Sungai Wulan Embankment (C-B)—filtered K6 and K9 achieve high, "
            f"virtually tied boundary accuracy (Pantura: K6 BF1_2px = {corr_s2['Pantura_Corridor']['metrics']['K6']['bf1_2px']:.4f}, "
            f"K9 = {corr_s2['Pantura_Corridor']['metrics']['K9']['bf1_2px']:.4f}; Wulan: K6 = "
            f"{corr_s2['Wulan_Embankment']['metrics']['K6']['bf1_2px']:.4f}, K9 = "
            f"{corr_s2['Wulan_Embankment']['metrics']['K9']['bf1_2px']:.4f}), outperforming unfiltered K3 by "
            f"+0.029–+0.032 and area-filtered C2 by +0.011–+0.020 while reducing fragmentation nearly fivefold "
            f"(Pantura: {_fmt_int(corr_s2['Pantura_Corridor']['metrics']['K9']['n_cc_4'])} vs. "
            f"{_fmt_int(corr_s2['Pantura_Corridor']['metrics']['K3']['n_cc_4'])} polygons). By contrast, across the "
            f"narrow agricultural drainage channels of Northern Irrigation (C-C) on Scene 2 and across ALL three "
            f"corridors on sustained-flood Scene 3, Local Adaptive Lee + Closing (K9) consistently surpasses Median + "
            f"Closing (K6) on 20 m BF1: Scene 2 C-C ({corr_s2['North_Irrigation']['metrics']['K9']['bf1_2px']:.4f} vs. "
            f"{corr_s2['North_Irrigation']['metrics']['K6']['bf1_2px']:.4f}), Scene 3 Pantura "
            f"({corr_s3['Pantura_Corridor']['metrics']['K9']['bf1_2px']:.4f} vs. "
            f"{corr_s3['Pantura_Corridor']['metrics']['K6']['bf1_2px']:.4f}), Scene 3 Wulan "
            f"({corr_s3['Wulan_Embankment']['metrics']['K9']['bf1_2px']:.4f} vs. "
            f"{corr_s3['Wulan_Embankment']['metrics']['K6']['bf1_2px']:.4f}), and Scene 3 C-C "
            f"({corr_s3['North_Irrigation']['metrics']['K9']['bf1_2px']:.4f} vs. "
            f"{corr_s3['North_Irrigation']['metrics']['K6']['bf1_2px']:.4f}). Notably, comparator C2 suffers steep "
            f"boundary degradation in narrow drainage networks (Scene 3 C-C BF1_2px = "
            f"{corr_s3['North_Irrigation']['metrics']['C2_AreaPostProc']['bf1_2px']:.4f} vs. K9's "
            f"{corr_s3['North_Irrigation']['metrics']['K9']['bf1_2px']:.4f}) because removing patches <50 pixels "
            f"(0.50 ha) erases genuine narrow canal pockets, whereas unfiltered K3 retains slightly higher narrow-channel "
            f"Recall on C-C at the cost of 6.4×–6.7× more fragmented polygons. These corridor metrics provide conditional "
            f"support for Hypothesis H1: Local Adaptive Lee matches Median on broad flooded cores and preserves linear "
            f"boundaries better across narrow agricultural channels and partially receding corridors."
        ),
        rev_tag="Rev. #5, #6, #8",
    )

    # TABLE VI: Corridor Sub-ROI Boundary & Continuity Metrics
    t6_headers = [
        "Corridor Sub-ROI (Scenes 2 & 3)",
        "K1 (Raw)\nF1 / BF1 / CC4",
        "K3 (Raw+Cl)\nF1 / BF1 / CC4",
        "K5 (Med+Op)\nF1 / BF1 / CC4",
        "K6 (Med+Cl)\nF1 / BF1 / CC4",
        "K9 (Lee+Cl)\nF1 / BF1 / CC4",
        "C2 (AreaPost)\nF1 / BF1 / CC4",
    ]
    t6_rows = []
    for sk_tag, cdict in [("S2", corr_s2), ("S3", corr_s3)]:
        for ckey, short_c in [("Pantura_Corridor", "C-A: Pantura Road"), ("Wulan_Embankment", "C-B: Wulan Embank."), ("North_Irrigation", "C-C: North Irrig.")]:
            md = cdict[ckey]["metrics"]
            def _cell(c):
                x = md[c]
                return f"{x['f1']:.3f} / {x['bf1_2px']:.3f}\n({_fmt_int(x['n_cc_4'])})"
            t6_rows.append([f"{sk_tag} — {short_c}", _cell("K1"), _cell("K3"), _cell("K5"), _cell("K6"), _cell("K9"), _cell("C2_AreaPostProc")])
    b.add_full_width_table(
        caption="TABLE VI. CORRIDOR-LEVEL PIXEL F1, 20 M BOUNDARY F1 (BF1), AND 4-CONNECTED FRAGMENTATION (CC4) ON SCENES 2 & 3",
        headers=t6_headers,
        rows=t6_rows,
        col_widths_cm=[3.5, 2.4, 2.4, 2.4, 2.4, 2.4, 2.4],
        footnote=(
            "Note: Each cell reports Pixel F1 / 20 m Boundary F1 (BF1_2px) and (N_CC,4 polygon count) inside the corridor "
            "sub-ROIs outlined in Fig. 1a. K9 matches K6 on deeply flooded Scene 2 main cores (C-A, C-B) and achieves the "
            "highest BF1_2px across Scene 2 narrow irrigation (C-C) and all three Scene 3 corridors, conditionally confirming H1."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #5, #6, #11",
        align_cols=["L", "C", "C", "C", "C", "C", "C"],
    )

    b.add_subsection_heading("E. Physical Backscatter Proof of Scene 1 FN Blocks, Stable-Area Test, and SE FP Anomaly")
    b.add_body_paragraph(
        R(
            f"Fig. 4 contrasts 3-color spatial error maps (TP green, FP red, FN yellow) between Scene 1 (15 Mar) and "
            f"Scene 2 (19 Mar). Large northwestern and central yellow FN blocks in Scene 1 convert visibly to emerald "
            f"green TP in Scene 2. Beyond chronology, physical radar backscatter measurements directly prove this "
            f"flood expansion: inside Scene 1's K9 FN mask, mean VV backscatter on March 15 was {fn_vv15:.2f} dB "
            f"(typical of non-inundated moist agricultural soil, well above the {s1['th_lee']:.2f} dB Otsu threshold "
            f"and far brighter than Scene 1's TP open-water mean of {tp_vv15:.2f} dB), before plunging by "
            f"{fn_vv15 - fn_vv19:.2f} dB to {fn_vv19:.2f} dB on March 19 (and {fn_vv27:.2f} dB on March 27), with "
            f"{fn_conv_pct:.1f}% of Scene 1 FN pixels converting directly into detected floodwater on March 19. "
            f"Furthermore, when Scene 1 is evaluated strictly on the independently confirmed temporally stable subset "
            f"({st_area:.2f} km² where Sentinel-2 Mar 23 and Landsat-9 Mar 26 agree and |VV_Mar19 − VV_Mar15| < 2.0 dB), "
            f"Scene 1 accuracy rises sharply to F1 = {st_res['K3']['f1']:.4f} (K3), {st_res['K6']['f1']:.4f} (K6), and "
            f"{st_res['K9']['f1']:.4f} (K9). This proves quantitatively that Scene 1's low overall Recall (~0.42–0.52) "
            f"was predominantly driven by physical inundation expansion after the March 17 breach."
        ),
        rev_tag="Rev. #2",
    )
    b.add_body_paragraph(
        R(
            f"Multi-temporal inspection of the linear red FP zone in the southeastern ROI sector (110.76°–110.82°E, "
            f"6.90°–6.85°S) reveals the mirror-image recession mechanism of the same temporal lag. Inside these "
            f"southeastern FP pixels, radar backscatter on March 15 was strongly specular (mean VV = "
            f"{fp_se.get('VV_15_mean', 0):.2f} ± {fp_se.get('VV_15_stdDev', 0):.2f} dB, matching open water), before "
            f"rebounding by +{fp_se.get('VV_19_mean', 0) - fp_se.get('VV_15_mean', 0):.2f} dB to "
            f"{fp_se.get('VV_19_mean', 0):.2f} ± {fp_se.get('VV_19_stdDev', 0):.2f} dB on March 19 and "
            f"{fp_se.get('VV_27_mean', 0):.2f} ± {fp_se.get('VV_27_stdDev', 0):.2f} dB on March 27. Independent ESA "
            f"WorldCover 2021 overlay shows that {fp_wc.get('40', 0) / max(sum(fp_wc.values()), 1) * 100:.1f}% of "
            f"these pixels lie on agricultural cropland (class 40), and by the March 23 Sentinel-2 overpass their "
            f"optical indices had reverted to drained/emergent vegetation (MNDWI = {fp_se.get('MNDWI_mean', 0):.3f} ± "
            f"{fp_se.get('MNDWI_stdDev', 0):.3f}, NDVI = {fp_se.get('NDVI_mean', 0):.3f} ± "
            f"{fp_se.get('NDVI_stdDev', 0):.3f}). Together, the northwestern FN plunge ({fn_vv15:.2f} → {fn_vv19:.2f} dB) "
            f"and southeastern FP rebound ({fp_se.get('VV_15_mean', 0):.2f} → {fp_se.get('VV_19_mean', 0):.2f} dB) "
            f"provide direct bidirectional physical proof that floodwater expanded northwestward after March 17 while "
            f"simultaneously draining from early-flooded southeastern paddies. ROI-wide ESA WorldCover 2021 "
            f"stratification on Scene 2 further documents cross-sensor class separability and agricultural spectral "
            f"overlap: Cropland averages VV = {wc_crop['VV_19_mean']:.2f} ± {wc_crop['VV_19_stdDev']:.2f} dB "
            f"(MNDWI = {wc_crop['MNDWI_mean']:.2f} ± {wc_crop['MNDWI_stdDev']:.2f}), Built-up averages VV = "
            f"{wc_built['VV_19_mean']:.2f} ± {wc_built['VV_19_stdDev']:.2f} dB (MNDWI = "
            f"{wc_built['MNDWI_mean']:.2f} ± {wc_built['MNDWI_stdDev']:.2f}), and Permanent Water averages VV = "
            f"{wc_water['VV_19_mean']:.2f} ± {wc_water['VV_19_stdDev']:.2f} dB (MNDWI = {wc_water['MNDWI_mean']:.2f})."
        ),
        rev_tag="Rev. #2, #3",
    )

    # FIGURE 4: Error Maps (Scene 1 vs Scene 2) + Bimodal Histograms (fixes Comment #10!)
    b.add_full_width_figure(
        FIG_DIR / "fig4_error_maps_and_histograms.png",
        caption=(
            "Fig. 4. Top and middle rows: Spatial 3-color error maps (TP green, FP red, FN yellow, TN dark slate, "
            "cloud/masked gray) comparing Scene 1 (15 Mar, Δt = −7.2 d) against Scene 2 (19 Mar, Δt = −3.7 d) for "
            "K1, K3, K5, K9, and comparator C2, visually demonstrating conversion of Scene 1 yellow FN blocks to TP "
            "after the March 17 levee breach. Bottom row: 350-bucket bimodal VV backscatter histograms (−30 to 0 dB) "
            "with Global Otsu and C1 Edge Otsu thresholds."
        ),
        width_cm=17.6,
        rev_tag="Rev. #2, #7, #10",
    )

    b.add_subsection_heading("F. Sensitivity to MNDWI Threshold, Pre-Flood Masking, and Filter Kernel Size")
    b.add_body_paragraph(
        R(
            f"Table VII and Fig. 5 verify robustness across three critical protocol parameters on peak-flood Scene 2. "
            f"First, varying the Sentinel-2 MNDWI reference threshold across the standard range (−0.10, −0.05, 0.00, "
            f"+0.05) yields tightly bounded K9 F1 ({mndwi_s['scene2_by_threshold']['mndwi_+0.05']['metrics']['K9']['f1']:.4f}–"
            f"{mndwi_s['scene2_by_threshold']['mndwi_-0.05']['metrics']['K9']['f1']:.4f}) with high K1–K9 rank stability "
            f"(Spearman ρ = {min_std_rho:.3f}–1.000, p < 0.025; ρ ≥ 0.933, p < 0.001 within [−0.05, +0.05]). Under the "
            f"stricter automated Otsu-MNDWI threshold ({mndwi_otsu:.3f}), which retains only deep open-water cores and "
            f"excludes turbid paddy edges, Opening edges out Closing slightly within each filter (lowering the 9-config "
            f"rank correlation to ρ = {otsu_rho:.3f}, p = {otsu_p:.3f}), yet all filtered configurations (K4–K9, "
            f"F1 = 0.8120–0.8138) still clearly outperform unfiltered K1–K3 (0.7924–0.8060). Second, varying pre-flood "
            f"permanent-water masking from −15 to −18 dB changes excluded area from "
            f"{mask_s['sar_-15dB']['perm_water_excl_km2']:.2f} km² to {mask_s['sar_-18dB']['perm_water_excl_km2']:.2f} km² "
            f"with negligible F1 drift (≤0.0001), while replacing SAR masking with JRC Global Surface Water occurrence "
            f"≥80% {{{{pekel2016}}}} (0.00 km² excluded because narrow inland canals fall below 30 m JRC resolution) "
            f"shifts K9 F1 by only {mask_k9_drift:.4f} ({mask_k9_min:.4f}–{mask_k9_max:.4f}) without altering K6/K9 > K3. "
            f"Third, varying speckle window size across 3×3 (30 m), 5×5 (50 m), and 7×7 (70 m) demonstrates why pixel "
            f"F1 alone misses over-smoothing: expanding from 3×3 to 7×7 raises aggregate pixel F1 slightly for both "
            f"filters (Lee: {kern_s['3x3']['lee_close']['f1']:.4f} → {kern_s['7x7']['lee_close']['f1']:.4f}; Median: "
            f"{kern_s['3x3']['med_close']['f1']:.4f} → {kern_s['7x7']['med_close']['f1']:.4f}) while slashing polygon "
            f"count from {_fmt_int(kern_s['3x3']['lee_close']['n_cc_4'])} to {_fmt_int(kern_s['7x7']['lee_close']['n_cc_4'])}, "
            f"yet simultaneously reduces Recall ({kern_s['3x3']['lee_close']['recall']:.4f} → "
            f"{kern_s['7x7']['lee_close']['recall']:.4f}) and degrades 20 m Boundary F1—precipitously for Median "
            f"({kern_s['3x3']['med_close']['bf1_2px']:.4f} → {kern_s['5x5']['med_close']['bf1_2px']:.4f} → "
            f"{kern_s['7x7']['med_close']['bf1_2px']:.4f}) compared with a gentler drop for Local Adaptive Lee "
            f"({kern_s['3x3']['lee_close']['bf1_2px']:.4f} → {kern_s['5x5']['lee_close']['bf1_2px']:.4f} → "
            f"{kern_s['7x7']['lee_close']['bf1_2px']:.4f}). Across all three window sizes, Local Adaptive Lee "
            f"outperforms Median on 20 m BF1, with its edge-preservation advantage widening from +0.0033 (3×3) to "
            f"+0.0052 (5×5) and +0.0239 (7×7), confirming 5×5 as the balanced sweet spot before 7×7 boundary blur."
        ),
        rev_tag="Rev. #3, #4, #5",
    )

    # TABLE VII: Compact Sensitivity Summary Table (#3, #4, #5)
    t7_headers = ["Sensitivity Axis & Variant", "Aux. Param / Area", "K3 F1", "K6 F1 (BF1)", "K9 F1 (BF1)", "Stability / Finding"]
    t7_rows = [
        [
            "MNDWI > −0.10 (Scene 2)", "Lenient wet paddy",
            f"{mndwi_s['scene2_by_threshold']['mndwi_-0.10']['metrics']['K3']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_-0.10']['metrics']['K6']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_-0.10']['metrics']['K9']['f1']:.4f}",
            f"Rank ρ = {mndwi_s['scene2_by_threshold']['mndwi_-0.10']['spearman_rho_vs_0.00']:.3f}",
        ],
        [
            "MNDWI > 0.00 (Default)", "Baseline optical ref.",
            f"{mndwi_s['scene2_by_threshold']['mndwi_0.00']['metrics']['K3']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_0.00']['metrics']['K6']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_0.00']['metrics']['K9']['f1']:.4f}",
            "Reference baseline (ρ = 1.000)",
        ],
        [
            f"MNDWI > Otsu ({mndwi_otsu:.3f})", "Automated optical",
            f"{mndwi_s['scene2_by_threshold']['mndwi_otsu']['metrics']['K3']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_otsu']['metrics']['K6']['f1']:.4f}",
            f"{mndwi_s['scene2_by_threshold']['mndwi_otsu']['metrics']['K9']['f1']:.4f}",
            f"Rank ρ = {mndwi_s['scene2_by_threshold']['mndwi_otsu']['spearman_rho_vs_0.00']:.3f}",
        ],
        [
            "Perm. Water: SAR < −15 dB", f"Excl. {mask_s['sar_-15dB']['perm_water_excl_km2']:.2f} km²",
            f"{mask_s['sar_-15dB']['K3']['f1']:.4f}",
            f"{mask_s['sar_-15dB']['K6']['f1']:.4f}",
            f"{mask_s['sar_-15dB']['K9']['f1']:.4f}",
            "K6/K9 retain lead over K3",
        ],
        [
            "Perm. Water: SAR < −18 dB", f"Excl. {mask_s['sar_-18dB']['perm_water_excl_km2']:.2f} km²",
            f"{mask_s['sar_-18dB']['K3']['f1']:.4f}",
            f"{mask_s['sar_-18dB']['K6']['f1']:.4f}",
            f"{mask_s['sar_-18dB']['K9']['f1']:.4f}",
            f"K9 F1 drift = {mask_k9_drift:.4f}",
        ],
        [
            "Perm. Water: JRC GSW ≥80%", f"Excl. {mask_s['jrc_occ_ge_80']['perm_water_excl_km2']:.2f} km²",
            f"{mask_s['jrc_occ_ge_80']['K3']['f1']:.4f}",
            f"{mask_s['jrc_occ_ge_80']['K6']['f1']:.4f}",
            f"{mask_s['jrc_occ_ge_80']['K9']['f1']:.4f}",
            "Consistent with SAR −16 dB",
        ],
        [
            "Filter Window: 3×3 (30 m)", f"Med/Lee CC4: {_fmt_int(kern_s['3x3']['med_close']['n_cc_4'])}/{_fmt_int(kern_s['3x3']['lee_close']['n_cc_4'])}",
            "—",
            f"{kern_s['3x3']['med_close']['f1']:.4f} ({kern_s['3x3']['med_close']['bf1_2px']:.3f})",
            f"{kern_s['3x3']['lee_close']['f1']:.4f} ({kern_s['3x3']['lee_close']['bf1_2px']:.3f})",
            "Higher Recall, higher CC4",
        ],
        [
            "Filter Window: 5×5 (50 m)", f"Med/Lee CC4: {_fmt_int(kern_s['5x5']['med_close']['n_cc_4'])}/{_fmt_int(kern_s['5x5']['lee_close']['n_cc_4'])}",
            "—",
            f"{kern_s['5x5']['med_close']['f1']:.4f} ({kern_s['5x5']['med_close']['bf1_2px']:.3f})",
            f"{kern_s['5x5']['lee_close']['f1']:.4f} ({kern_s['5x5']['lee_close']['bf1_2px']:.3f})",
            "Balanced F1, BF1 & CC4",
        ],
        [
            "Filter Window: 7×7 (70 m)", f"Med/Lee CC4: {_fmt_int(kern_s['7x7']['med_close']['n_cc_4'])}/{_fmt_int(kern_s['7x7']['lee_close']['n_cc_4'])}",
            "—",
            f"{kern_s['7x7']['med_close']['f1']:.4f} ({kern_s['7x7']['med_close']['bf1_2px']:.3f})",
            f"{kern_s['7x7']['lee_close']['f1']:.4f} ({kern_s['7x7']['lee_close']['bf1_2px']:.3f})",
            "Over-smoothing lowers BF1",
        ],
    ]
    b.add_full_width_table(
        caption="TABLE VII. SENSITIVITY ANALYSES ON SCENE 2 (MNDWI THRESHOLD, PERMANENT-WATER MASK, AND FILTER WINDOW SIZE)",
        headers=t7_headers,
        rows=t7_rows,
        col_widths_cm=[3.8, 3.0, 2.2, 2.7, 2.7, 3.5],
        footnote=(
            "Note: Spearman ρ measures rank-order correlation of all nine factorial configurations (K1–K9) against "
            "baseline MNDWI > 0.00. Kernel sensitivity compares Median+Closing (K6 family) and Local Adaptive "
            "Lee+Closing (K9 family) at 3×3, 5×5, and 7×7 windows."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #3, #4, #5, #11",
        align_cols=["L", "C", "C", "C", "C", "L"],
    )

    # FIGURE 5: 3-panel Sensitivity Plot
    b.add_full_width_figure(
        FIG_DIR / "fig5_sensitivity_analyses.png",
        caption=(
            "Fig. 5. Sensitivity analyses on peak-flood Scene 2: (a) Sentinel-2 MNDWI reference threshold (−0.10 to "
            "automated Otsu-MNDWI); (b) Pre-flood permanent-water masking rules (SAR −15 to −18 dB vs. JRC GSW ≥80%); "
            "and (c) Speckle filter window size (3×3, 5×5, 7×7) illustrating the over-smoothing trade-off between 20 m "
            "Boundary F1-Score (solid) and 4-connected polygon count (dashed)."
        ),
        width_cm=17.6,
        rev_tag="Rev. #3, #4, #5",
    )

    b.add_subsection_heading("G. Limitations and Scope of Conclusions")
    b.add_body_paragraph(
        R(
            "Four methodological limitations bound the interpretation of these findings. First, although adding "
            "Landsat-9 (Δt = +1.8 d) and same-day Sentinel-2 (Δt = +8 h) resolves the pre-breach 7.2-day lag critique, "
            "Landsat-9's native 30 m bands require bilinear upsampling to 10 m, slightly smoothing fine reference edges "
            "on Scene 3. Second, optical MNDWI labels remain sensitive to dense emergent rice canopies and turbid water "
            "fringes, as reflected in the wide cropland variance (WorldCover class 40) and rapid drainage transitions "
            "observed in the southeastern sector. Third, our evaluation covers one alluvial floodplain "
            "basin in Central Java; transferability to steep urban canyons or forested wetlands requires separate "
            "validation. Fourth, while K6, K9, and C2 demonstrate superior empirical accuracy–connectivity balance "
            "relative to raw segmentation on post-breach acquisitions, we explicitly refrain from issuing operational "
            "road-closure or emergency-routing recommendations until flood maps are field-verified along surveyed "
            "corridors and calibrated against stakeholder false-positive versus false-negative error costs."
        ),
        rev_tag="Rev. #2, #3, #8",
    )

    # ==================== SECTION V: CONCLUSION ====================
    b.add_section_heading("V. Conclusion")
    b.add_body_paragraph(
        R(
            f"This study conducted a unified, reproducible multi-acquisition evaluation of linear-domain speckle "
            f"filtering and binary morphology (K1–K9) alongside Edge Otsu (C1) and area-based post-processing (C2) "
            f"for Sentinel-1 SAR flood mapping across four acquisitions of the 2024 Demak flood. Answering RQ1, "
            f"blind multi-ROI calibration across six optically selected open-water patches confirmed that both Median "
            f"5×5 and Local Adaptive Lee 5×5 substantially increase linear-scale ENL (by {enl2_med_mult:.1f}×–{enl2_lee_mult:.1f}× on peak-flood "
            f"Scene 2, from {enl_s2['raw']['mean']:.2f} to {enl_s2['median_5x5']['mean']:.2f} and "
            f"{enl_s2['local_adaptive_lee_5x5']['mean']:.2f}) while keeping Global Otsu thresholds stable within "
            f"±0.3 dB. Direct contour evaluation (20 m BF1) across full ROI and three named corridors conditionally "
            f"supported H1: Local Adaptive Lee matches Median on deeply inundated cores and preserves flood boundaries "
            f"better across narrow drainage channels and receding Scene 3 corridors, whereas expanding the kernel to "
            f"7×7 induces boundary over-smoothing."
        ),
        rev_tag="Rev. #1, #5",
    )
    b.add_body_paragraph(
        R(
            "Answering RQ2, binary morphology exhibits a clear regime-dependent boundary: across all three flood-phase "
            "acquisitions (Scenes 1–3, water fraction 24%–41%), 3×3 Closing achieves the highest Recall and F1 in 9 of "
            "9 filter–scene pairs by sealing interior speckle holes (confirming H2), whereas 3×3 Opening degrades "
            "Recall and narrow corridors ≤20 m wide (confirming H3). Conversely, during low-water recession (Scene 4, "
            "16% water), Global Otsu over-segments moist land specks, inverting morphology in favor of Opening and "
            "highlighting the superiority of Edge Otsu (C1) in boundary fidelity (BF1 = 0.6171). Component counts alone "
            "are insufficient proxies for spatial quality unless paired with Largest Component Ratio, speck fraction, "
            "and boundary F1; comparator C2 (patch removal and hole filling <50 px) matches K6/K9 on full-ROI pixel F1 "
            "while achieving the lowest polygon fragmentation, albeit degrading boundary fidelity in narrow irrigation "
            "corridors by deleting valid sub-0.5 ha flood pockets."
        ),
        rev_tag="Rev. #6, #9",
    )
    b.add_body_paragraph(
        R(
            "Answering RQ3, cross-acquisition validation revealed an important methodological caveat: single-date "
            "validation across a 7.2-day pre-breach temporal lag (Scene 1) severely depressed Recall and inverted the "
            "apparent method ranking in favor of unfiltered K3. Once evaluated on post-breach peak (Scene 2, −3.7 d), "
            "near-coincident same-orbit Landsat-9 (Scene 3, +1.8 d), and same-day recession (Scene 4, +8 h)—and "
            "verified under MNDWI threshold and pre-flood mask sensitivity tests—speckle-filtered Closing pipelines "
            "(K6, K9) and area-based post-processing (C2) consistently achieved the best empirical trade-off between "
            "pixel overlap, boundary fidelity, and polygon cohesion. Future work should integrate field-surveyed "
            "corridor benchmarks, dual-polarization (VV+VH) coherence features, and user-calibrated error-cost analysis "
            "before operational disaster-response deployment."
        ),
        rev_tag="Rev. #2, #8",
    )

    # ==================== REFERENCES (IEEE Sequential) ====================
    b.add_section_heading("References")
    audit = cm.audit()
    assert len(audit["unused_keys"]) == 0, f"Uncited keys in bibliography: {audit['unused_keys']}"
    for idx, key in enumerate(cm.order, 1):
        parts = format_ieee_parts(idx, cm.db[key])
        b.add_reference_entry(parts)

    b.save(out_path)
    return audit


def main() -> int:
    data = json.loads((RUN_DIR / "full_results.json").read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    clean_path = OUT_DIR / "01_Manuscript_Clean_SINTA2.docx"
    hl_path = OUT_DIR / "02_Manuscript_Highlighted_Tracked_SINTA2.docx"

    print("Building Clean SINTA 2 Manuscript...", flush=True)
    audit_clean = build_manuscript(data, highlight_mode=False, out_path=clean_path)
    print(f"  Saved {clean_path.name} ({clean_path.stat().st_size} bytes)", flush=True)

    print("Building Highlighted / Tracked-Revision SINTA 2 Manuscript...", flush=True)
    audit_hl = build_manuscript(data, highlight_mode=True, out_path=hl_path)
    print(f"  Saved {hl_path.name} ({hl_path.stat().st_size} bytes)", flush=True)

    assert audit_clean == audit_hl
    stats_path = OUT_DIR / "ref_audit_stats.json"
    stats_path.write_text(json.dumps(audit_clean, indent=2), encoding="utf-8")
    print("\n=== REFERENCE INTEGRITY AUDIT ===")
    print(json.dumps(audit_clean, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
