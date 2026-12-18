# Reference Audit & Submission Package Checklist — Tubes PCD Kelompok 6 (SINTA 2 Revision)

**Date:** 18 December 2026  
**Authors:** Afriza Choirie Saputra (241524002), Muhamad Dino Dermawan (241524015), Rizki Nurmahmudi (241524027)  
**Target SINTA 2 Journal Template:** *JOIV: International Journal on Informatics Visualization* (English, IEEE two-column A4 layout)

---

## 1. Submission Deliverables (Ready for Class Upload)

| # | Lecturer Requirement | Deliverable File | Status |
|---|---|---|---|
| 1 | Revised manuscript in selected SINTA 2 English journal template (Clean) | `revision_sinta2_2026-12-18/01_Manuscript_Clean_SINTA2.docx` | **Ready** (JOIV IEEE 2-column A4, 7 full-width tables, 5 300-DPI figures, 0 highlights/tags) |
| 2 | Highlighted / tracked-revision version of the manuscript | `revision_sinta2_2026-12-18/02_Manuscript_Highlighted_Tracked_SINTA2.docx` | **Ready** (Yellow highlights + `[Rev. #0]`–`[Rev. #12]` blue revision markers across all modified sections) |
| 3 | Response-to-Reviewers table explaining every comment | `revision_sinta2_2026-12-18/03_Response_to_Reviewers_Kelompok6.docx` | **Ready** (Landscape A4 4-column table addressing Comments `#0`–`#12` + Admin/Template/Reference criteria) |
| 4 | Turnitin Plagiarism (≤ 20%) & AI Detection (≤ 50%) readiness | Run by lecturer via Turnitin on `01_Manuscript_Clean_SINTA2.docx` | **Prepared** (100% original data-grounded English prose, freshly computed metrics & tables, verified IEEE citations; zero copy-paste paragraphs) |
| 5 | Reproducible GEE execution archive (Comment `#7`) | `data/runs/sinta2_2026-12-18/` (`full_results.json`, `table_all_scenes_k1_k9_comparators.csv`, `run_log.txt`, `verified_38_refs.json`, `figures/`, `gee_thumbs/`) | **Archived** from single deterministic run (`scripts/run_sinta2_full_experiments.py`) |

---

## 2. Reference Compliance Audit (100% CrossRef-Verified)

| Criterion (Lecturer Requirement) | Target | Achieved | Status |
|---|---|---|---|
| Total references | ≥ 30 | **38** | **PASS** |
| Primary sources (journal articles / conference papers) | ≥ 80% | **35 / 38 (92.1%)** | **PASS** |
| Published within last 5 years (2022–2026) | ≥ 60% | **27 / 38 (71.1%)** | **PASS** |
| Citation style | Consistent IEEE | **Strict sequential IEEE `[1]`–`[38]`** | **PASS** |
| DOIs included where available | All primary sources | **35 / 35 primary sources (100%)** | **PASS** |
| Bidirectional citation match (in-text ↔ References) | 100% match | **38 cited in text = 38 in References (0 unused, 0 missing)** | **PASS** |
| Fabricated / unverifiable references | 0 | **0** (all 35 DOIs queried & verified via CrossRef API; 3 chronology sources carry exact URLs + access dates) | **PASS** |
| Journal diversity (no single-journal over-reliance) | Diverse | **27 distinct peer-reviewed venues** (max 5 in *Remote Sensing* = 13.2%) | **PASS** |

### Top Venues Distribution (35 Primary Sources)
- *Remote Sensing* (MDPI): 5 articles (13.2%)
- *Water* (MDPI): 2 articles (5.3%)
- *International Journal of Applied Earth Observation and Geoinformation* (Elsevier): 2 articles (5.3%)
- *IEEE Transactions on Geoscience and Remote Sensing*: 2 articles (5.3%)
- *IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing*: 2 articles (5.3%)
- **22 other distinct journals / conferences** (1 article each, including *Nature*, *IEEE TPAMI*, *IEEE TSMC*, *CVPR*, *BMVC*, *NHESS*, *Water Resources Research*, *Reviews of Geophysics*, *PLOS ONE*, *Natural Hazards*, *Remote Sensing Applications: Society and Environment*, and 4 Indonesian geoscience/disaster journals).
- **3 secondary event-chronology sources** (used exclusively for March 2024 Demak flood dates in Section I): RDI (2024), Sentinel Asia / BRIN (2024), and Kompas.com (2024).

---

## 3. Verification Summary of All 13 Reviewer Comments

| ID | Severity | Core Issue | Resolution Implemented & Verified |
|---|---|---|---|
| `#0` | Decision | Single lagged scene, invalid ENL, weak continuity proof | 4 cross-acquisition scenes (`Δt = −7.2 d` to `+8 h`), blind multi-ROI ENL, BF1 + corridors, C1 & C2 comparators, single archived run. |
| `#1` | Critical | Invalid ENL (`0.2081`/`0.1678`) in Abstract vs §4.1 | Removed old numbers; recomputed ENL on 6 optically blind 160 m × 160 m water patches (Scene 2: Raw `3.30 ± 1.44` → Median `10.51 ± 6.04` → Local Adaptive Lee `11.49 ± 6.96`; Table III, Fig. 1). |
| `#2` | Critical | 8-day lag across 17 Mar levee breach | Added Scene 2 (`−3.7 d`), Scene 3 (same-orbit vs Landsat-9 `+1.8 d`), Scene 4 (`+8 h` same-day S2) + bidirectional physical VV proof (NW FN plunged `−9.88 → −15.08 dB`, 69.3% flooded; SE FP rebounded `−19.75 → −12.49 dB`) + stable-subset F1 (`0.7823–0.8049`). |
| `#3` | Major | S2/MNDWI metadata, B11 resampling, sensitivity | Archived exact IDs, EPSG:32749 10 m, bilinear B11/L9 resampling, SCL/QA rules, valid areas (Table II), 5-way MNDWI sensitivity (`ρ = 0.733–1.000` on `[−0.10, +0.05]`), ESA WorldCover 2021 strata (Table VII, Fig. 5a). |
| `#4` | Major | Pre-flood `−16 dB` seasonal paddy bias & mask symmetry | Orbit-matched Jan 2024 composites + incidence angles, symmetric `valid_mask` (including post-Closing & Otsu), 5-way sensitivity (`−15` to `−18 dB` vs JRC GSW ≥80%, K9 drift `0.0073`; Table VII, Fig. 5b). |
| `#5` | Major | Local Adaptive Lee naming, formula, & H1 edge test | Consistent "Local Adaptive Lee" terminology, Eqs. (1)–(4) with zero-clipping & 250 m buffer, 10 m/20 m BF1 across full ROI & 3 corridors + `3×3`/`5×5`/`7×7` kernel test (Tables IV, VI, VII, Figs. 2, 5c). |
| `#6` | Major | Component count ambiguity & effective SAR resolution | Unified EPSG:32749 10 m grid, 4- vs 8-connectivity, LCR%, median area, specks <5 px, 3 corridor sub-ROIs, explicit 10 m spacing vs ~20×22 m effective resolution discussion (Tables IV, VI, Fig. 3). |
| `#7` | Major | Single execution traceability & TP/FP/FN/TN | Single deterministic script + archived JSON/CSV/log; Table V reports exact TP/FP/FN/TN, `N_eval`, valid vs full-ROI areas; descriptive framing of tiny intra-filter F1 deltas. |
| `#8` | Major | Premature operational road-closure recommendation | Removed operational claims; framed strictly as conditional empirical trade-offs pending field corridor & error-cost validation. |
| `#9` | Major | Foundational primary refs & external comparators | Added Otsu (1979), Lee (1980), Xu (2006), Csurka (2013), Cheng (2021); implemented C1 (Edge Otsu) & C2 (Area Patch Removal + Hole Filling <50 px) on identical protocol. |
| `#10` | Minor | Editorial, wrong "Table 5", missing Fig. 3, news refs | Unified English JOIV template, verified Tables I–VII & Figs. 1–5, inserted 300-DPI Fig. 4 (10 error maps + 2 histograms), completed chronology-only news refs. |
| `#11` | Visual | Split table header & wrapped decimals | All 7 tables rendered full-width (17.9 cm) with `w:tblLayout="fixed"`, explicit widths, `w:cantSplit`, `w:tblHeader`, and `keep_with_next`. |
| `#12` | Visual | Overlapping K4/K7/K9 labels in trade-off plot | Regenerated as 2-panel Fig. 3 with enlarged log-x canvas, distinct filter markers, and collision-free leader lines (visually inspected). |

---

## 4. Quick Pre-Upload Checklist for Today's Class

1. Open `01_Manuscript_Clean_SINTA2.docx` in Microsoft Word and do a 1-minute scroll check to confirm page breaks look clean on your local Word installation (update Table of Contents / page fields automatically on open).
2. Open `02_Manuscript_Highlighted_Tracked_SINTA2.docx` to confirm yellow highlights and blue `[Rev. #X]` tags are clearly visible.
3. Open `03_Response_to_Reviewers_Kelompok6.docx` to verify the landscape 4-column reviewer table fits cleanly across pages with repeating dark header row.
4. Upload all three `.docx` files as requested by the lecturer; the lecturer will run Turnitin plagiarism (≤20%) and AI detection (≤50%) directly on `01_Manuscript_Clean_SINTA2.docx`.
5. Keep `data/runs/sinta2_2026-12-18/` handy as supporting reproducibility evidence if asked during Q&A.
