"""Build Clean & Highlighted/Tracked-Revision BAHASA INDONESIA SINTA 2 manuscripts
(Template Jurnal RESTI — Rekayasa Sistem dan Teknologi Informasi, SINTA 2, 2-kolom A4, sitasi IEEE)
directly from archived GEE outputs (data/runs/sinta2_2026-12-18/full_results.json),
6 high-DPI Indonesian figures (termasuk panel citra satelit asli S1 & S2), and 38 CrossRef-verified IEEE references."""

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
FIG_DIR = RUN_DIR / "figures_id"
OUT_DIR = PROJECT_ROOT / "revision_sinta2_id_2026-12-18"


def _id_int(val: Any) -> str:
    """Format integer with Indonesian dot thousands separator (e.g., 9.316)."""
    return f"{int(round(float(val))):,}".replace(",", ".")


def _id_f(val: Any, dec: int = 4) -> str:
    """Format float with Indonesian comma decimal separator (e.g., 0,8330)."""
    return f"{float(val):.{dec}f}".replace(".", ",")


def _id_sf(val: Any, dec: int = 4) -> str:
    """Format signed float with Indonesian comma decimal separator (e.g., +0,0950 or −0,0347)."""
    v = float(val)
    sign = "+" if v >= 0 else "−"
    return f"{sign}{abs(v):.{dec}f}".replace(".", ",")


def build_manuscript_id(data: dict[str, Any], highlight_mode: bool, out_path: Path) -> dict[str, Any]:
    cm = CitationManager()
    R = cm.resolve_text

    s1 = data["scenes"]["Scene1_Mar15_S2"]["results"]
    s2 = data["scenes"]["Scene2_Mar19_S2"]["results"]
    s3 = data["scenes"]["Scene3_Mar27_L9"]["results"]
    s4 = data["scenes"]["Scene4_Apr12_S2"]["results"]
    roi_km2 = float(data["roi_area_km2"])

    pre_desc = data["preflood_metadata"]["DESCENDING"]
    pre_asc = data["preflood_metadata"]["ASCENDING"]
    pre_d_ang = pre_desc["angle"]
    pre_a_ang = pre_asc["angle"]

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
    fp_crop_pct = fp_wc.get("40", 0) / max(sum(fp_wc.values()), 1) * 100.0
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

    b = JournalDocBuilder(
        highlight_mode=highlight_mode,
        header_title="Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi — Template SINTA 2) — Naskah Revisi Kelompok 6",
    )
    b.add_revision_banner(
        "SALINAN REVISI DISOROT (TRACKED REVISIONS): Bagian yang disorot kuning beserta penanda biru [Rev. #0]–[Rev. #12] "
        "menunjukkan seluruh penambahan eksperimen lintas akuisisi, kalibrasi ulang ENL blind, visualisasi citra satelit asli, "
        "uji metrik batas (BF1), pembanding eksternal (C1–C2), serta perbaikan tata letak tabel/grafik untuk menjawab seluruh "
        "komentar reviewer dan syarat minimal 30 referensi SINTA 2. Versi bersih siap Turnitin disediakan secara terpisah."
    )

    # ABSTRAK BAHASA INDONESIA (utama) + ABSTRACT BAHASA INGGRIS (standar Jurnal RESTI SINTA 2)
    abstrak_id = (
        f"Pemetaan genangan banjir di dataran pertanian tropis kerap terhambat tutupan awan pekat sehingga citra Synthetic "
        f"Aperture Radar (SAR) Sentinel-1 menjadi sumber data utama segala cuaca. Meski demikian, derau speckle multiplikatif "
        f"pada citra SAR memicu kesalahan deteksi di daratan serta fragmentasi poligon genangan saat disegmentasi otomatis. "
        f"Penelitian ini melaksanakan evaluasi faktorial 3×3 yang terkontrol (K1–K9) bersama dua pembanding eksternal yang "
        f"dapat direplikasi—Edge Otsu (C1) dan penghapusan bercak sekaligus pengisian lubang berbasis luas area (C2)—pada "
        f"empat pasangan akuisisi SAR–optik peristiwa banjir Demak Maret–April 2024 di koridor Pantura Karanganyar–Gajah "
        f"({roi_km2:.1f} km²). Seluruh pengolahan diseragamkan pada grid UTM Zona 49S (EPSG:32749) 10 m menggunakan masker "
        f"air prabanjir selaras orbit, penyaringan speckle skala daya linear (Tanpa Filter, Median 5×5, Lee adaptif lokal "
        f"5×5), segmentasi Global Otsu, serta morfologi biner 3×3 (Tanpa Morfologi, Opening, Closing). Validasi lintas "
        f"akuisisi mencakup pasangan pra-jebol berjeda (Scene 1, Δt = −7,2 hari), puncak banjir pasca-jebol (Scene 2, "
        f"Δt = −3,7 hari), pasangan hampir bersamaan pada orbit identik terhadap Landsat-9 (Scene 3, Δt = +1,8 hari), dan "
        f"fase surut di hari yang sama terhadap Sentinel-2 (Scene 4, Δt = +8 jam). Pada enam petak air terbuka homogen "
        f"(160 m × 160 m) yang dipilih secara blind dari citra optik, nilai Equivalent Number of Looks (ENL) puncak banjir "
        f"meningkat dari {_id_f(enl_s2['raw']['mean'],2)} ± {_id_f(enl_s2['raw']['std'],2)} (Mentah) menjadi "
        f"{_id_f(enl_s2['median_5x5']['mean'],2)} ± {_id_f(enl_s2['median_5x5']['std'],2)} (Median) dan "
        f"{_id_f(enl_s2['local_adaptive_lee_5x5']['mean'],2)} ± {_id_f(enl_s2['local_adaptive_lee_5x5']['std'],2)} "
        f"(Lee adaptif lokal). Penghilangan jeda pra-jebol menaikkan F1-Score dari {_id_f(m_s1['K9']['f1'])} (Scene 1) "
        f"menjadi {_id_f(m_s2['K9']['f1'])} (Scene 2) sekaligus membalik peringkat metode: berbeda dari Scene 1 di mana "
        f"K3 tanpa filter tampak unggul semu ({_id_f(m_s1['K3']['f1'])}), konfigurasi berfilter K6 dan K9 mengungguli K3 "
        f"baik pada Scene 2 ({_id_f(m_s2['K6']['f1'])} dan {_id_f(m_s2['K9']['f1'])} vs. {_id_f(m_s2['K3']['f1'])}) maupun "
        f"Scene 3 ({_id_f(m_s3['K6']['f1'])} dan {_id_f(m_s3['K9']['f1'])} vs. {_id_f(m_s3['K3']['f1'])}), meningkatkan "
        f"Boundary F1 20 m hingga {_id_sf(s3_bf1_gain)}, serta memangkas jumlah komponen terhubung 4-tetangga sebesar "
        f"{_id_f(cc_drop_k6_s2,1)}%–{_id_f(cc_drop_k9_s2,1)}%. Pada fase banjir bimodal (Scene 1–3), Closing meningkatkan "
        f"Recall dan F1 sedangkan Opening menggerus koridor sempit; sebaliknya, pada fase surut berproporsi air rendah "
        f"(Scene 4, 16%), Opening dan Edge Otsu (C1, BF1 = {_id_f(m_s4['C1_EdgeOtsu']['bf1_2px'])}) menahan ledakan positif "
        f"semu. Pembanding C2 meraih F1 puncak kompetitif ({_id_f(m_s2['C2_AreaPostProc']['f1'])}) dengan poligon paling "
        f"sedikit ({_id_int(m_s2['C2_AreaPostProc']['n_cc_4'])}), namun mengurangi akurasi batas di saluran irigasi sempit. "
        f"Temuan ini menegaskan bahwa kompromi akurasi, ketajaman batas, dan konektivitas bergantung pada fase genangan "
        f"serta rentan bias bila dinilai hanya dari satu pasangan citra berjeda waktu."
    )
    abstract_en = (
        f"All-weather Sentinel-1 SAR imagery is vital for flood mapping across cloud-prone tropical plains, yet multiplicative "
        f"speckle degrades automated thresholding and fragments flood polygons. We conduct a controlled 3×3 factorial "
        f"evaluation (K1–K9) with two replicable comparators—Edge Otsu (C1) and area-based patch removal/hole filling (C2)—"
        f"across four SAR-optical acquisition pairs of the 2024 Demak flood ({roi_km2:.1f} km²) on a unified EPSG:32749 "
        f"10 m grid. Blind optical multi-ROI calibration (N = 6, 160 m × 160 m) raises peak-flood ENL from "
        f"{enl_s2['raw']['mean']:.2f} ± {enl_s2['raw']['std']:.2f} (Raw) to {enl_s2['median_5x5']['mean']:.2f} ± "
        f"{enl_s2['median_5x5']['std']:.2f} (Median 5×5) and {enl_s2['local_adaptive_lee_5x5']['mean']:.2f} ± "
        f"{enl_s2['local_adaptive_lee_5x5']['std']:.2f} (Local Adaptive Lee 5×5). Resolving the 7.2-day pre-breach lag "
        f"lifts F1 from {m_s1['K9']['f1']:.4f} to {m_s2['K9']['f1']:.4f} and reverses the method ranking so filtered K6/K9 "
        f"outperform unfiltered K3 across peak Scene 2 ({m_s2['K6']['f1']:.4f}/{m_s2['K9']['f1']:.4f} vs. "
        f"{m_s2['K3']['f1']:.4f}) and near-coincident Landsat-9 Scene 3 ({m_s3['K6']['f1']:.4f}/{m_s3['K9']['f1']:.4f} vs. "
        f"{m_s3['K3']['f1']:.4f}) while cutting 4-connected fragmentation by {cc_drop_k6_s2:.1f}%–{cc_drop_k9_s2:.1f}%."
    )
    b.add_title_block(
        title=(
            "Evaluasi Kompromi Filter Speckle dan Morfologi Biner terhadap Akurasi, Pelestarian Batas, "
            "dan Konektivitas Spasial Segmentasi Banjir Sentinel-1 SAR: Studi Lintas Akuisisi di Kabupaten Demak"
        ),
        authors=[
            ("Afriza Choirie Saputra", "1"),
            ("Muhamad Dino Dermawan", "2"),
            ("Rizki Nurmahmudi", "3,*"),
        ],
        affiliation=(
            "1,2,3 Program Studi D-4 Teknik Informatika, Jurusan Teknik Komputer dan Informatika, "
            "Politeknik Negeri Bandung, Jl. Gegerkalong Hilir, Bandung 40559, Indonesia"
        ),
        emails=(
            "NIM: 241524002 (A. C. Saputra), 241524015 (M. D. Dermawan), 241524027 (R. Nurmahmudi)  |  "
            "*Email korespondensi: rizkinurmahmudi@gmail.com"
        ),
        abstract=abstrak_id,
        keywords=(
            "Sentinel-1 SAR; segmentasi banjir; filter Lee adaptif lokal; Global Otsu; morfologi biner; "
            "Boundary F1-Score; konektivitas spasial; Google Earth Engine"
        ),
        abstract_rev_tag="Rev. #0, #1, #2, #8",
        abstract_label="Abstrak—",
        keywords_label="Kata Kunci—",
        secondary_abstract=(
            "Abstract—",
            abstract_en,
            "Keywords—",
            "Sentinel-1 SAR; flood segmentation; local adaptive Lee filter; Global Otsu; binary morphology; boundary F1-score; spatial connectivity",
        ),
    )

    # Beralih ke 2 kolom
    b.switch_columns(2)

    # ==================== 1. PENDAHULUAN ====================
    b.add_section_heading("1. Pendahuluan")
    b.add_body_paragraph(
        R(
            "Banjir besar di dataran rendah pertanian tropis umumnya berlangsung bersamaan dengan tutupan awan hujan "
            "yang tebal selama berhari-hari, sehingga sensor satelit optik tidak mampu mengamati puncak genangan secara "
            "langsung {{tiwari2020,tran2022,halder2024}}. Sensor aktif Synthetic Aperture Radar (SAR) pita-C (5,405 GHz) "
            "pada satelit Sentinel-1 mengatasi kendala atmosfer tersebut karena gelombang mikro menembus awan baik siang "
            "maupun malam {{markert2020,tripathy2022}}. Genangan air terbuka yang tenang memantulkan gelombang radar "
            "secara spekular menjauhi sensor sehingga menghasilkan nilai hambur-balik (backscatter) rendah dan tampak "
            "gelap dibanding daratan kasar atau bangunan {{cao2019,islam2022}}. Pada Maret 2024, jebolnya tanggul Sungai "
            "Wulan merendam kawasan persawahan dan permukiman di sepanjang koridor Jalan Nasional Pantura pada Kecamatan "
            "Karanganyar dan Gajah, Kabupaten Demak, Jawa Tengah {{rdi2024,sentinelasia2024}}. Khususnya, jebolnya "
            "kembali tanggul Sungai Wulan pada 17 Maret 2024 memperluas genangan secara cepat melintasi jalur utama "
            "Pantura Demak–Kudus {{kompas2024}}."
        ),
        rev_tag="Rev. #10",
    )
    b.add_body_paragraph(
        R(
            "Meskipun andal menembus awan, citra Sentinel-1 Ground Range Detected (GRD) polarisasi tunggal mengandung "
            "derau speckle multiplikatif akibat interferensi koheren pantulan gelombang dalam tiap sel resolusi "
            "{{lee1980,mullissa2021}}. Pada lanskap pertanian campuran Asia Tenggara yang terdiri atas petak sawah, "
            "pematang, saluran irigasi sempit, tanggul, serta permukiman tepi jalan, riak angin di permukaan air, batang "
            "padi yang masih menyembul, dan pantulan ganda (double-bounce) dinding bangunan menimbulkan bintik terang di "
            "tengah genangan serta bintik gelap di daratan kering {{cao2019,kumar2022,novresiandi2024}}. Jika segmentasi "
            "ambang otomatis seperti Global Otsu {{otsu1979}} diterapkan langsung pada citra SAR mentah, bintik gelap "
            "daratan memicu positif semu (false positive) yang padat sementara bintik terang air memecah poligon banjir "
            "menjadi ribuan fragmen terpisah {{tiwari2020,phiri2025}}."
        )
    )
    b.add_body_paragraph(
        R(
            "Beragam penelitian pemetaan banjir SAR telah memadukan penyaringan domain linear, penentuan ambang, "
            "penapisan topografi, dan pascapemrosesan spasial. Mullissa et al. {{mullissa2021}} merekomendasikan agar "
            "nilai hambur-balik Sentinel-1 dipertahankan pada skala intensitas linear sebelum penyaringan speckle di "
            "Google Earth Engine (GEE) demi menjaga statistik radiometrik; studi terbaru di lahan sawah Indonesia juga "
            "menegaskan tingginya kepekaan kestabilan backscatter terhadap pemilihan filter speckle "
            "{{novresiandi2024,ksenak2026}}. Tiwari et al. {{tiwari2020}} menggabungkan filter Lee 5×5 dengan Global Otsu "
            "pada polarisasi VV, sedangkan Markert et al. {{markert2020}} mengusulkan Edge Otsu dan Bmax Otsu di lahan "
            "pertanian Asia Tenggara. Cao et al. {{cao2019}} memadukan penapisan badan air permanen prabanjir, masker "
            "lereng Shuttle Radar Topography Mission (SRTM) {{farr2007}}, serta validasi optik berbasis Modified "
            "Normalized Difference Water Index (MNDWI) {{xu2006}}. Walaupun pendekatan deep learning menunjukkan akurasi "
            "piksel tinggi pada dataset terlatih {{zhao2022,bereczky2022,drakonakis2022,jamali2024,zhang2025}}, rantai "
            "pengolahan berbasis ambang otomatis tanpa data latih tetap penting untuk pemetaan cepat banjir mendadak di "
            "berbagai wilayah Indonesia {{irbah2024,ruuhulhaq2025,nadzir2026,dewantara2026}}."
        ),
        rev_tag="Rev. #9",
    )
    b.add_body_paragraph(
        R(
            "Kajian pembanding terbaru oleh Travert et al. {{travert2026}} membuktikan bahwa pilihan prapemrosesan, "
            "metode ambang, dan pascapemrosesan menggeser estimasi luas banjir secara nyata. Namun, masih terdapat dua "
            "celah metodologis penting. Pertama, penyaringan spasial dan penghalusan morfologi yang kuat memang menekan "
            "bintik derau, tetapi berisiko menggerus fitur banjir sempit seperti saluran drainase atau ruas jalan yang "
            "tergenang; sebagaimana dicatat Travert et al. {{travert2026}}, ketajaman batas tepi dan keutuhan koridor "
            "jarang diukur secara kuantitatif bersama metrik tumpang-tindih piksel (F1-Score dan IoU). Literatur evaluasi "
            "segmentasi menekankan bahwa metrik overlap global kurang peka terhadap distorsi kontur sehingga perlu "
            "didampingi metrik batas khusus seperti Boundary F1 (BF-score) {{csurka2013}} dan Boundary IoU "
            "{{cheng2021}}. Kedua, validasi banjir SAR tropis sering bertumpu pada satu citra optik bebas awan yang "
            "terpaut beberapa hari dari lintasan SAR {{tupas2023,jarrett2023}}, sehingga perubahan genangan antartanggal "
            "berpotensi membiaskan peringkat metode."
        ),
        rev_tag="Rev. #2, #5, #6, #9",
    )
    b.add_body_paragraph(
        R(
            "Alih-alih mengusulkan pengklasifikasi kotak-hitam baru, artikel ini menyajikan evaluasi faktorial 3×3 lintas "
            "akuisisi yang dapat direplikasi pada grid seragam UTM 10 m (K1–K9, dengan K1 mentah sebagai baseline "
            "internal) bersama dua pembanding eksternal—Edge Otsu (C1) {{markert2020}} dan penghapusan bercak sekaligus "
            "pengisian lubang berbasis luas area (C2) {{travert2026}}. Tiga pertanyaan penelitian (RQ) dikaji: (RQ1) "
            "Bagaimana pengaruh Median (5×5) dan Lee adaptif lokal (5×5) pada intensitas linear terhadap kehalusan "
            "radiometrik (ENL), akurasi piksel, dan pelestarian batas (BF1) dibanding citra mentah? (RQ2) Bagaimana "
            "perbandingan Opening dan Closing (3×3) terhadap pascapemrosesan berbasis luas dalam menyeimbangkan akurasi "
            "piksel, akurasi batas, serta konektivitas spasial (jumlah komponen 4-/8-tetangga dan distribusi ukuran)? "
            "(RQ3) Seberapa stabil peringkat konfigurasi lintas fase banjir, arah orbit, jeda waktu SAR–optik, ambang "
            "referensi MNDWI, aturan masker air permanen, dan ukuran jendela filter? Tiga hipotesis kerja diuji: (H1) "
            "Lee adaptif lokal mempertahankan tepi banjir lebih baik daripada Median sebagaimana diukur oleh BF1 dan "
            "evaluasi koridor, meski penghalusan 5×5 berpotensi menurunkan Recall saluran dangkal; (H2) Closing menaikkan "
            "Recall, F1-Score, dan kekompakan poligon dengan menutup lubang speckle; serta (H3) Opening mengurangi bercak "
            "terisolasi tetapi menggerus jalur sempit sehingga menurunkan Recall dan F1-Score."
        ),
        rev_tag="Rev. #0, #2, #5, #6, #9",
    )

    # ==================== 2. TINJAUAN PUSTAKA ====================
    b.add_section_heading("2. Tinjauan Pustaka")
    b.add_subsection_heading("2.1. Penyaringan Speckle SAR, Segmentasi Ambang, dan Pascapemrosesan")
    b.add_body_paragraph(
        R(
            "Derau speckle multiplikatif pada citra intensitas SAR memiliki varians yang sebanding dengan kuadrat rerata "
            "lokal, sehingga mendorong Lee {{lee1980}} merumuskan estimator minimum mean-square error (MMSE) adaptif lokal "
            "berbasis statistik jendela. Dalam alur Analysis Ready Data (ARD) Sentinel-1 di GEE, Mullissa et al. "
            "{{mullissa2021}} menyusun tahapan koreksi border-noise, penyaringan speckle skala linear (Boxcar, Lee, "
            "Gamma MAP, Refined Lee direksional, dan Improved Lee-Sigma), serta perataan topografi dengan ENL sebagai "
            "indikator kehalusan area homogen. Secara matematis, estimator Lee adaptif lokal 5×5 nondireksional berbeda "
            "dari implementasi Refined Lee delapan-arah yang menyejajarkan jendela tepi {{lee1980,mullissa2021,parhad2023}}. "
            "Evaluasi terbaru menegaskan bahwa jenis filter dan ukuran jendela secara langsung mengubah kestabilan ENL "
            "maupun ketajaman tepi pada kawasan persawahan Indonesia {{novresiandi2024,mestre2025,ksenak2026}}."
        ),
        rev_tag="Rev. #5, #9",
    )
    b.add_body_paragraph(
        R(
            "Pada tahap pemisahan air dan daratan tanpa supervisi, pemaksimalan varians antar-kelas Otsu {{otsu1979}} "
            "tetap menjadi metode paling populer untuk pemetaan banjir cepat karena tidak membutuhkan sampel latih "
            "{{tiwari2020,tran2022,tripathy2022}}. Namun, Global Otsu melemah saat proporsi air di citra terlalu kecil, "
            "sehingga dikembangkan pencarian petak bimodal {{cao2019}}, Edge Otsu dan Bmax Otsu {{markert2020}}, "
            "inferensi probabilistik Bayesian {{bauer2022}}, serta perbandingan deteksi perubahan SAR "
            "{{tupas2023,nguyen2022,jarrett2023}}. Meski arsitektur jaringan saraf dalam seperti Urban-Aware U-Net "
            "{{zhao2022}}, OmbriaNet {{drakonakis2022}}, dan Wave Vision U-Net {{jamali2024}} meraih skor tinggi ketika "
            "label latih tersedia, perbandingan terhadap rantai operasional berbasis aturan {{bereczky2022}} memperlihatkan "
            "bahwa jalur statistik terkalibrasi tetap kompetitif dan siap diterapkan di berbagai daerah aliran sungai "
            "Indonesia—seperti Lamongan {{irbah2024}}, Bandung {{ruuhulhaq2025}}, Surabaya–Gresik {{nadzir2026}}, dan "
            "Makassar {{dewantara2026}}."
        )
    )
    b.add_subsection_heading("2.2. Ketidakpastian Acuan Optik, Metrik Batas, dan Celah Penelitian")
    b.add_body_paragraph(
        R(
            "Validasi lintas sensor umumnya menyusun peta air acuan optik menggunakan indeks MNDWI Xu {{xu2006}} dari "
            "kanal hijau dan shortwave-infrared (SWIR1), dipadukan dengan pengeluaran badan air permanen prabanjir "
            "{{cao2019,pekel2016}} serta masker lereng SRTM {{farr2007}}. Di sawah tropis yang tergenang, sedimen "
            "tersuspensi dan tajuk padi yang muncul ke permukaan dapat menggeser nilai MNDWI ke bawah nol "
            "{{kumar2022,nadzir2026}}, sehingga masker optik ambang nol harus diperlakukan sebagai acuan dengan "
            "ketidakpastian, bukan kebenaran mutlak. Selain itu, skor overlap area (F1, IoU) didominasi bagian dalam "
            "genangan luas dan kurang peka terhadap gerusan tepi jalan atau saluran sempit. Studi evaluasi segmentasi "
            "citra merekomendasikan metrik kontur khusus seperti Boundary F1 (BF-score) {{csurka2013}} dan Boundary IoU "
            "{{cheng2021}}. Tabel I merangkum literatur acuan utama dan memposisikan kebaruan rancangan kami."
        ),
        rev_tag="Rev. #3, #5, #6, #9",
    )

    # TABEL I: Ringkasan Baseline Literatur (Full-Width, 1 halaman utuh)
    t1_headers = ["Referensi", "Data & Wilayah Uji", "Filter Speckle", "Segmentasi & Pascaproses", "Kinerja Dilaporkan", "Kaitan dengan Penelitian Ini"]
    t1_rows = [
        [
            R("Otsu (1979) {{otsu1979}}; Lee (1980) {{lee1980}}; Xu (2006) {{xu2006}}"),
            "Studi fondasi citra skala abu-abu, SAR, dan indeks air optik",
            R("Estimator adaptif MMSE lokal (Lee) {{lee1980}}"),
            "Ambang bimodal Otsu; indeks optik MNDWI = (Hijau−SWIR)/(Hijau+SWIR)",
            "Derivasi matematis primer (bukan uji banjir S1)",
            "Sumber primer langsung untuk modul Otsu, Lee adaptif lokal, dan MNDWI.",
        ],
        [
            R("Cao et al. (2019) {{cao2019}}"),
            "S1 IW GRD VV/VH (10 m), Sungai Jialing, Tiongkok; acuan Landsat-8 MNDWI",
            "Refined Lee 3×3",
            "Target Region Search + ambang KI/LM + region growing + SRTM (>15°) + median 3×3",
            "VV OA 98,82%–99,05%; Kappa 0,91–0,925; Global Otsu Kappa 0,34",
            "Memotivasi ROI bimodal terfokus, pengeluaran air permanen prabanjir, SRTM, & MNDWI.",
        ],
        [
            R("Markert et al. (2020) {{markert2020}}"),
            "S1 IW VV (10 m), Myanmar & Kamboja; 3.787 sampel PlanetScope",
            "Lee-Sigma pada GRD & RTC",
            "Bmax Otsu & Edge Otsu + HAND < 30 m (tanpa uji Opening/Closing)",
            "F1: Edge-RTC 0,879 ± 0,009; Edge-GRD 0,846 ± 0,012; OA 0,943",
            "Acuan pertanian Asia Tenggara kanal VV; Edge Otsu direplikasi sebagai pembanding C1.",
        ],
        [
            R("Tiwari et al. (2020) {{tiwari2020}}"),
            "S1 GRD VV (10 m), Kerala, India 2018; acuan visual S2 MSI",
            "Lee Filter 5×5 di GEE",
            "Segmentasi otomatis Global Otsu (tanpa morfologi biner)",
            "OA bagian hasil 94,73% / 94,71%; Kappa 0,87 / 0,88 (tanpa F1/IoU)",
            "Baseline operasional terdekat (Lee 5×5 + Global Otsu di GEE) tanpa uji konektivitas.",
        ],
        [
            R("Mullissa et al. (2021) {{mullissa2021}}"),
            "S1 GRD IW ARD di GEE (spasi 10 m; res. efektif ~20×22 m), Kalimantan",
            "Boxcar, Lee, Gamma MAP, Refined Lee, Lee-Sigma (skala linear)",
            "Kerangka prapemrosesan ARD (tanpa segmentasi banjir/morfologi)",
            "Definisi ENL & CV untuk uji filter (tanpa F1 banjir)",
            "Protokol penyaringan skala linear; memperjelas beda dari Refined Lee direksional.",
        ],
        [
            R("Csurka et al. (2013) {{csurka2013}}; Cheng et al. (2021) {{cheng2021}}"),
            "Benchmark segmentasi semantik & instans (BMVC / CVPR)",
            "Tidak berlaku (metrik evaluasi)",
            "Boundary F1 (BF-score) & Boundary IoU berbasis kontur",
            "Membuktikan IoU area kurang peka pada galat batas tipis",
            "Landasan uji ketajaman tepi BF1 (10 m & 20 m) untuk menguji Hipotesis H1.",
        ],
        [
            R("Novresiandi et al. (2024) {{novresiandi2024}}; Kseňak et al. (2026) {{ksenak2026}}"),
            "S1 GRD ARD di GEE (sawah Indonesia; variasi tutupan lahan)",
            "Boxcar, Median, Lee, Gamma MAP, Refined Lee (3×3–7×7)",
            "Kestabilan backscatter & klasifikasi lahan (ENL, PSNR, SSIM)",
            "Jenis filter & ukuran kernel mengubah ENL dan ketajaman tepi",
            "Memperkuat uji ENL & sensitivitas ukuran kernel di lanskap pertanian Indonesia.",
        ],
        [
            R("Travert et al. (2026) {{travert2026}}"),
            "S1 GRD VH (10 m), Sungai Garonne, Prancis (2019 & 2021); model hidrodinamika",
            "Tanpa filter, Median, Lee, Lee-Sigma, Frost (3/5/7), SAR2SAR (26 konfigurasi)",
            "Otsu, KI, quad-tree, active contour, CNN, RF + hole filling & patch removal",
            "CNN F1 0,80–0,94; RF 0,76–0,93; SAR2SAR ENL tertinggi",
            "Dasar rancangan faktorial & celah evaluasi; pascaproses luas direplikasi sbg C2.",
        ],
    ]
    b.add_full_width_table(
        caption="TABEL I. PERBANDINGAN STUDI ACUAN DAN LITERATUR PRIMER PEMETAAN BANJIR SAR",
        headers=t1_headers,
        rows=t1_rows,
        col_widths_cm=[2.6, 3.1, 2.4, 3.3, 3.0, 3.5],
        footnote=R(
            "Catatan: Angka kinerja lintas studi tidak dibandingkan secara langsung karena perbedaan jenis acuan "
            "(simulasi hidrodinamika, PlanetScope, Landsat-8, Sentinel-2) dan tutupan lahan. Edge Otsu {{markert2020}} "
            "dan penghapusan bercak/pengisian lubang {{travert2026}} dijalankan ulang pada data dan protokol Demak yang "
            "identik di Bagian 3–4 sebagai pembanding langsung C1 dan C2."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #9, #11",
        align_cols=["L", "L", "L", "L", "L", "L"],
    )

    # ==================== 3. METODE PENELITIAN ====================
    b.add_section_heading("3. Metode Penelitian")

    b.add_subsection_heading("3.1. Wilayah Uji, Data Lintas Akuisisi, dan Penyeragaman Grid")
    b.add_body_paragraph(
        R(
            f"Wilayah uji mencakup koridor Jalan Nasional Pantura di Kecamatan Karanganyar dan Gajah, Kabupaten Demak, "
            f"dengan batas koordinat 110,68°–110,82° BT dan 6,90°–6,79° LS (luas ROI penuh = {_id_f(roi_km2,2)} km², "
            f"sekitar 15,5 km × 12,2 km). Lanskapnya didominasi persawahan aluvial datar, saluran irigasi, sistem tanggul "
            f"Sungai Wulan, serta permukiman memanjang di sepanjang jalan Pantura {{{{rdi2024,kompas2024}}}} (Gambar 1a). "
            f"Pemilihan koridor daratan ini menghindari tambak pesisir di barat (misalnya Sayung) yang dapat mencampur "
            f"air payau permanen dengan genangan banjir sungai, sambil mempertahankan proporsi air banjir yang cukup "
            f"(>15%) untuk pemisahan bimodal Otsu {{{{cao2019}}}}."
        )
    )
    b.add_body_paragraph(
        R(
            "Untuk mengatasi bias jeda waktu pada evaluasi satu tanggal, kami mengaudit seluruh katalog Sentinel-1 IW GRD "
            "VV, Sentinel-2 SR Harmonized (tile 49MDN), dan Landsat-9 OLI-2 Collection 2 Level-2 pada periode Januari–April "
            "2024. Tutupan awan tebal membuat seluruh akuisisi Sentinel-2 antara 3 hingga 18 Maret 2024 memiliki area bebas "
            "awan 0,0% di atas ROI, sehingga 23 Maret (78,4% cerah) menjadi citra Sentinel-2 pertama pasca-jebolnya "
            "tanggul. Namun, penelusuran arsip menemukan citra Landsat-9 yang 93,0% bebas awan pada 26 Maret (hanya "
            "terpaut 1,8 hari dari Sentinel-1 Descending 27 Maret) serta Sentinel-2 yang 80,7% bebas awan pada 12 April "
            "(hanya terpaut 8,0 jam dari Sentinel-1 Ascending di hari yang sama). Oleh karena itu, kami membentuk empat "
            "pasangan lintas akuisisi yang mencakup seluruh fase hidrologi dan kedua arah lintasan orbit (Tabel II): "
            "Scene 1 (15 Mar Descending vs. S2 23 Mar, Δt = −7,2 hari, diagnosis jeda pra-jebol), Scene 2 (19 Mar "
            "Ascending vs. S2 23 Mar, Δt = −3,7 hari, puncak banjir pasca-jebol), Scene 3 (27 Mar Descending—orbit 76 "
            "identik dengan Scene 1—vs. Landsat-9 26 Mar, Δt = +1,8 hari), dan Scene 4 (12 Apr Ascending vs. S2 12 Apr, "
            "Δt = +8 jam, fase surut di hari yang sama). Contoh visual citra satelit SAR asli, hasil penyaringan speckle, "
            "citra optik RGB, serta peta masker referensi MNDWI disajikan berdampingan pada Gambar 2."
        ),
        rev_tag="Rev. #2, #3, #4, #7",
    )
    b.add_body_paragraph(
        R(
            "Seluruh lapisan radar, optik, dan topografi diseragamkan ke satu sistem proyeksi metrik—WGS 84 / UTM Zona "
            "49S (EPSG:32749)—dengan grid seragam 10 m × 10 m (jarak piksel nominal). Perlu ditegaskan bahwa walau produk "
            "Sentinel-1 IW GRD di GEE memiliki spasi piksel 10 m, resolusi spasial efektif fisiknya berada di kisaran "
            "20 m × 22 m (arah range × azimuth) dengan jumlah look nominal ~4,4 {{mullissa2021}}. Akibatnya, elemen "
            "struktur morfologi biner 3×3 mencakup 30 m × 30 m (~1,5 sel resolusi efektif), sedangkan jendela filter "
            "speckle 5×5 mencakup 50 m × 50 m (~2,5 sel resolusi efektif). Kanal B11 Sentinel-2 (resolusi asli 20 m) dan "
            "SR_B3/SR_B6 Landsat-9 (asli 30 m) di-resample secara eksplisit ke grid 10 m EPSG:32749 memakai interpolasi "
            "bilinear sebelum menghitung MNDWI = (Hijau − SWIR1)/(Hijau + SWIR1) {{xu2006}}. Baik produk Sentinel-1 GRD "
            "(terkoreksi medan di GEE via SRTM/Copernicus DEM) maupun Sentinel-2 L2A/Landsat-9 L2 telah terortorektifikasi "
            "pada UTM Zona 49S; sisa pergeseran ko-registrasi subpiksel ditampung melalui evaluasi ketajaman batas pada "
            "toleransi 1 piksel (10 m) dan 2 piksel (20 m). Piksel awan, bayangan awan, sirrus, serta NoData disingkirkan "
            "melalui kelas SCL Sentinel-2 {0, 1, 3, 8, 9, 10} dan bit QA_PIXEL Landsat-9 {1, 2, 3, 4}."
        ),
        rev_tag="Rev. #3, #6",
    )

    # TABEL II: Metadata Lintas Akuisisi
    t2_headers = [
        "Scene / Komposit", "Sensor & ID Citra Eksak (system:index)", "Orbit / Lintasan & Sudut (°)",
        "Sensor & Tanggal Acuan (Δt)", "ROI Penuh / Irisan Valid (km²)", "Air Acuan (%)"
    ]
    t2_rows = [
        [
            "Prabanjir Desc\n(Jan 2024, n=3)",
            "Median S1A_IW_GRDH: 20240103, 20240115, 20240127",
            f"Orb 76 / DESC\n{_id_f(pre_d_ang['angle_mean'],2)} ± {_id_f(pre_d_ang['angle_stdDev'],2)}",
            f"Untuk Scene 1 & 3\n(lereng dikecualikan {_id_f(pre_desc['areas']['slope_excl_km2'],2)} km²)",
            f"{_id_f(roi_km2,2)} / {_id_f(pre_desc['areas']['valid_km2'],2)}\n(air perm. {_id_f(pre_desc['areas']['perm_water_excl_km2'],2)})",
            "—",
        ],
        [
            "Prabanjir Asc\n(Jan 2024, n=3)",
            "Median S1A_IW_GRDH: 20240107, 20240119, 20240131",
            f"Orb 127 / ASC\n{_id_f(pre_a_ang['angle_mean'],2)} ± {_id_f(pre_a_ang['angle_stdDev'],2)}",
            f"Untuk Scene 2 & 4\n(lereng dikecualikan {_id_f(pre_asc['areas']['slope_excl_km2'],2)} km²)",
            f"{_id_f(roi_km2,2)} / {_id_f(pre_asc['areas']['valid_km2'],2)}\n(air perm. {_id_f(pre_asc['areas']['perm_water_excl_km2'],2)})",
            "—",
        ],
        [
            "Scene 1\n(Awal / Pra-Jebol)",
            "S1A_IW_GRDH_1SDV_20240315T221739_..._7AD8\nRef: S2 20240323T023531_..._T49MDN",
            f"Orb 76 / DESC\n{_id_f(s1['s1_angle']['angle_mean'],2)} ± {_id_f(s1['s1_angle']['angle_stdDev'],2)}",
            "S2 SR (2024-03-23)\nΔt = −7,2 hari (12,5% awan tile)",
            f"{_id_f(roi_km2,2)} / {_id_f(s1['eval_intersection_km2'],2)}\n(cerah {_id_f(s1['clear_area_km2'],2)})",
            f"{_id_f(s1['ref_water_prop_valid_clear']*100,1)}%",
        ],
        [
            "Scene 2\n(Puncak Pasca-Jebol)",
            "S1A_IW_GRDH_1SDV_20240319T105853_..._0E6E\nRef: S2 20240323T023531_..._T49MDN",
            f"Orb 127 / ASC\n{_id_f(s2['s1_angle']['angle_mean'],2)} ± {_id_f(s2['s1_angle']['angle_stdDev'],2)}",
            "S2 SR (2024-03-23)\nΔt = −3,7 hari (12,5% awan tile)",
            f"{_id_f(roi_km2,2)} / {_id_f(s2['eval_intersection_km2'],2)}\n(cerah {_id_f(s2['clear_area_km2'],2)})",
            f"{_id_f(s2['ref_water_prop_valid_clear']*100,1)}%",
        ],
        [
            "Scene 3\n(Bertahan, Orbit Sama)",
            "S1A_IW_GRDH_1SDV_20240327T221739_..._068A\nRef: LC09_120065_20240326",
            f"Orb 76 / DESC\n{_id_f(s3['s1_angle']['angle_mean'],2)} ± {_id_f(s3['s1_angle']['angle_stdDev'],2)}",
            "L9 OLI-2 (2024-03-26)\nΔt = +1,8 hari (93,0% cerah)",
            f"{_id_f(roi_km2,2)} / {_id_f(s3['eval_intersection_km2'],2)}\n(cerah {_id_f(s3['clear_area_km2'],2)})",
            f"{_id_f(s3['ref_water_prop_valid_clear']*100,1)}%",
        ],
        [
            "Scene 4\n(Surut, Hari Sama)",
            "S1A_IW_GRDH_1SDV_20240412T105852_..._A155\nRef: S2 20240412T023531_..._T49MDN",
            f"Orb 127 / ASC\n{_id_f(s4['s1_angle']['angle_mean'],2)} ± {_id_f(s4['s1_angle']['angle_stdDev'],2)}",
            "S2 SR (2024-04-12)\nΔt = +8,0 jam (80,7% cerah)",
            f"{_id_f(roi_km2,2)} / {_id_f(s4['eval_intersection_km2'],2)}\n(cerah {_id_f(s4['clear_area_km2'],2)})",
            f"{_id_f(s4['ref_water_prop_valid_clear']*100,1)}%",
        ],
    ]
    b.add_full_width_table(
        caption="TABEL II. METADATA LINTAS AKUISISI, GEOMETRI ORBIT, PROYEKSI (EPSG:32749, 10 M), DAN LUAS MASKER",
        headers=t2_headers,
        rows=t2_rows,
        col_widths_cm=[2.6, 4.9, 2.3, 3.2, 3.2, 1.7],
        footnote=(
            "Catatan: ID citra lengkap diarsipkan pada data/runs/sinta2_2026-12-18/full_results.json. Kanal B11 (20 m) "
            "dan SR_B3/SR_B6 L9 (30 m) di-resample secara bilinear ke EPSG:32749 10 m. Irisan Valid menyatakan luas "
            "eksak valid_mask ∩ clear_sky_mask."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #2, #3, #4, #7, #11",
        align_cols=["L", "L", "C", "L", "C", "C"],
    )

    # GAMBAR 2 (CITRA SATELIT ASLI S1 MENTAH, FILTERED, S2 RGB & MNDWI)
    b.add_full_width_figure(
        FIG_DIR / "gambar2_citra_satelit_sar_optik.png",
        caption=(
            "Gambar 2. Visualisasi citra satelit asli wilayah uji Demak pada grid EPSG:32749 (10 m): "
            "(a) Sentinel-1 VV mentah 15 Maret 2024 (pra-jebol tanggul, genangan baru terlihat di sektor tenggara); "
            "(b) Sentinel-1 VV mentah 19 Maret 2024 (puncak banjir pasca-jebolnya tanggul 17 Maret, hamparan gelap "
            "meluas ke tengah–barat laut mengapit Jalan Pantura); (c) hasil filter Median 5×5 (19 Mar); (d) hasil "
            "filter Lee adaptif lokal 5×5 (19 Mar); (e) citra optik warna alami Sentinel-2 RGB (23 Mar); serta "
            "(f) peta masker referensi air MNDWI > 0 Sentinel-2 (23 Mar)."
        ),
        width_cm=17.6,
        rev_tag="Rev. #2, #3, #5",
    )

    b.add_subsection_heading("3.2. Masker Simetris, Filter Speckle Linear, dan Rancangan Faktorial")
    b.add_body_paragraph(
        R(
            f"Agar kelas positif mewakili genangan banjir tambahan secara simetris pada label optik maupun prediksi SAR, "
            f"disusun masker validitas gabungan (valid_mask) yang mengiriskan dua kriteria: (1) kemiringan lereng < 5° "
            f"dari SRTMGL1_003 30 m {{{{farr2007}}}} guna menekan bayangan radar (mengeluarkan "
            f"{_id_f(pre_desc['areas']['slope_excl_km2'],2)} km²), dan (2) pengeluaran badan air permanen prabanjir "
            f"selaras orbit menggunakan komposit median VV Januari 2024 (< −16,0 dB; mengeluarkan "
            f"{_id_f(pre_desc['areas']['perm_water_excl_km2'],2)} km² pada Descending Orbit 76 dan "
            f"{_id_f(pre_asc['areas']['perm_water_excl_km2'],2)} km² pada Ascending Orbit 127). Penyelarasan arah "
            f"orbit serta sudut datang ({_id_f(pre_d_ang['angle_mean'],2)}° Descending; "
            f"{_id_f(pre_a_ang['angle_mean'],2)}° Ascending) mencegah bias geometri pandang antar-orbit. Masker "
            f"valid_mask yang identik diterapkan secara simetris pada peta referensi, populasi histogram Otsu, dan "
            f"setiap peta banjir pasca-morfologi agar dilasi Closing tidak merembes ke piksel bertopeng."
        ),
        rev_tag="Rev. #4, #7",
    )
    b.add_body_paragraph(
        R(
            "Penyaringan speckle dijalankan murni pada domain intensitas daya linear dengan ROI diperluas keluar "
            "sejauh 250 m (25 piksel) sebelum pemotongan akhir, sehingga piksel tepi ROI bebas dari artefak batas atau "
            "tetangga bertopeng. Nilai backscatter dalam desibel dikonversi ke daya linear I = 10^(σ⁰_dB / 10) "
            "{{mullissa2021}}. Tiga perlakuan dibandingkan: (1) Tanpa Filter (GRD mentah), (2) Median 5×5 persegi, dan "
            "(3) filter Lee adaptif lokal 5×5 nondireksional {{lee1980,travert2026}}. Berbeda dari Refined Lee "
            "direksional delapan-arah milik Mullissa et al. {{mullissa2021}}, estimator Lee adaptif lokal menghitung "
            "rerata lokal μ_I dan varians lokal Var(I) pada jendela persegi 5×5 (radius r=2) lalu menaksir varians "
            "sinyal bebas speckle menggunakan varians speckle nominal Sentinel-1 IW GRD σ_v² = 1 / 4,4:"
        ),
        rev_tag="Rev. #5",
    )
    b.add_equation("Var(R) = max( 0, [Var(I) − μ_I² · σ_v²] / [1 + σ_v²] )", "1", rev_tag="Rev. #5")
    b.add_equation("W = min( 1, max( 0, Var(R) / max(Var(I), 10⁻¹⁰) ) )", "2", rev_tag="Rev. #5")
    b.add_equation("R̂ = μ_I + W · (I − μ_I),     σ̂⁰_dB = 10 · log₁₀( max(R̂, 10⁻¹⁰) )", "3", rev_tag="Rev. #5")
    b.add_body_paragraph(
        R(
            "Pemotongan nol pada (1) menangani estimasi varians sinyal negatif di dalam petak air homogen (mengarahkan "
            "W → 0 sehingga R̂ → μ_I untuk penghalusan maksimal), sementara batas bawah 10⁻¹⁰ pada (2)–(3) mencegah "
            "pembagian nol maupun singularitas logaritma. Di sekitar tepi darat–air yang tajam (Var(I) >> μ_I²·σ_v²), "
            "bobot W mendekati 1 sehingga kontras tepi tetap terjaga."
        ),
        rev_tag="Rev. #5",
    )

    b.add_subsection_heading("3.3. Ambang Otsu, Morfologi Biner (K1–K9), dan Pembanding Eksternal (C1–C2)")
    b.add_body_paragraph(
        R(
            "Pada tiap kelompok filter, segmentasi Global Otsu {{otsu1979}} memaksimalkan varians antar-kelas pada "
            "histogram tetap 350 kelas berentang [−30, +5] dB (resolusi 0,1 dB) yang dihitung khusus di atas piksel "
            "valid_mask. Peta biner awal (σ̂⁰_dB < T_Otsu ∧ valid_mask) kemudian dikenai tiga perlakuan morfologi biner "
            "persegi 3×3—Tanpa Morfologi, Opening (erosi diikuti dilasi, B ∘ E), dan Closing (dilasi diikuti erosi, "
            "B • E)—diikuti irisan ulang valid_mask, membentuk sembilan konfigurasi faktorial K1–K9: Mentah (K1 Tanpa "
            "[baseline], K2 Opening, K3 Closing), Median 5×5 (K4 Tanpa, K5 Opening, K6 Closing), dan Lee adaptif lokal "
            "5×5 (K7 Tanpa, K8 Opening, K9 Closing)."
        )
    )
    b.add_body_paragraph(
        R(
            "Untuk membandingkan matriks faktorial terhadap metode operasional lain pada grid, masker, dan protokol uji "
            "yang persis sama, kami mengimplementasikan dua pembanding eksternal pada citra Lee adaptif lokal 5×5: "
            "(1) C1 — Edge Otsu {{markert2020}}, yang menjalankan detektor tepi Canny atas masker kasar awal (−15 dB), "
            "memberi penyangga 50 m (5 piksel) di sekitar tepi air–darat agar populasi histogram seimbang, lalu "
            "menghitung ambang Otsu pada zona penyangga tepi tersebut; serta (2) C2 — Pascapemrosesan Berbasis Luas "
            "{{travert2026}}, yang mengambil peta biner K7, menghapus bercak banjir 4-tetangga berukuran <50 piksel "
            "(0,50 ha), dan mengisi lubang daratan di dalam banjir berukuran <50 piksel sebelum mengiriskan ulang "
            "valid_mask."
        ),
        rev_tag="Rev. #9",
    )

    b.add_subsection_heading("3.4. Metrik Evaluasi: Akurasi, Batas (BF1), Konektivitas, dan ENL Blind")
    b.add_body_paragraph(
        R(
            "Seluruh sebelas konfigurasi (K1–K9, C1, C2) dievaluasi pada domain evaluasi bebas awan yang identik "
            "(eval_mask = valid_mask ∩ clear_sky_mask) di EPSG:32749 10 m, dengan mengarsipkan jumlah piksel eksak TP, "
            "FP, FN, TN, penyebut N_eval = TP + FP + FN + TN, Precision, Recall, F1-Score, IoU, Overall Accuracy (OA), "
            "dan Kappa, serta luas genangan pada domain valid maupun ROI penuh. Karena Recall agregat tidak dapat "
            "menguji klaim ketajaman tepi (H1), kami mengekstraksi kontur morfologi 1 piksel dari prediksi (B_P) dan "
            "acuan (B_R) di dalam eval_mask untuk menghitung Boundary F1-Score (BF1) {{csurka2013,cheng2021}} pada "
            "toleransi dilasi 1 piksel (10 m) dan 2 piksel (20 m, selaras resolusi efektif Sentinel-1):"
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
            "Fragmentasi dan konektivitas spasial diukur secara berpasangan memakai vektorisasi poligon 4-tetangga "
            "(N_CC,4) sekaligus 8-tetangga (N_CC,8) via reduceToVectors di dalam eval_mask, dilengkapi distribusi ukuran "
            "komponen: Largest Component Ratio (LCR %, pangsa luas komponen tunggal terbesar terhadap total luas "
            "banjir), median luas poligon (ha), dan proporsi bercak kecil (<5 piksel / <0,05 ha). Untuk menilai "
            "keutuhan koridor infrastruktur secara langsung, F1, BF1_2px, N_CC,4, dan LCR juga dihitung pada tiga "
            "sub-ROI koridor berlabel (Gambar 1a): Koridor K-A (Jalan Nasional Pantura, 110,71°–110,79° BT, "
            "6,88°–6,82° LS), Koridor K-B (Tanggul Sungai Wulan, 110,76°–110,82° BT, 6,89°–6,83° LS), dan Koridor K-C "
            "(Jaringan Irigasi Pertanian Utara, 110,68°–110,76° BT, 6,84°–6,79° LS)."
        ),
        rev_tag="Rev. #5, #6, #8",
    )
    b.add_body_paragraph(
        R(
            f"Untuk kalibrasi ENL yang bebas bias (ENL = μ_lin² / σ²_lin), sebanyak N = {len(enl_rois)} petak air terbuka "
            f"homogen independen (160 m × 160 m, 256 piksel per petak, berjarak ≥0,9 km; Gambar 1a) dipilih murni "
            f"secara blind dari citra optik—yaitu irisan interior air Sentinel-2 (MNDWI > 0,45 dan NDVI < −0,10, "
            f"dierosi ke dalam 80 m) dengan Landsat-9 (MNDWI > 0,15, dierosi 60 m)—tanpa melihat citra SAR maupun hasil "
            f"filter. Geometri petak yang persis sama diterapkan pada citra Mentah, Median 5×5, dan Lee adaptif lokal "
            f"5×5 untuk Scene 1, 2, dan 3, dengan melaporkan rerata/varians daya linear serta sebaran ENL antarpetak."
        ),
        rev_tag="Rev. #1",
    )

    b.add_subsection_heading("3.5. Diagnostik Fisik Galat dan Protokol Uji Sensitivitas")
    b.add_body_paragraph(
        R(
            "Lima pengujian lanjutan dijalankan guna memverifikasi ketahanan temuan: (1) Bukti fisik non-kronologis atas "
            "blok FN Scene 1 dan anomali FP tenggara dengan melacak evolusi backscatter VV (dB) pada 15, 19, dan 27 "
            "Maret serta menguji Scene 1 pada subset area stabil terkonfirmasi (tempat acuan S2 23 Mar dan L9 26 Mar "
            "sepakat sekaligus |VV_19Mar − VV_15Mar| < 2,0 dB); (2) Sensitivitas ambang MNDWI pada {−0,10; −0,05; 0,00; "
            "+0,05; Otsu-MNDWI otomatis} diukur dengan korelasi peringkat Spearman (ρ); (3) Sensitivitas masker air "
            "permanen prabanjir {−15; −16; −17; −18 dB} melawan JRC Global Surface Water occurrence ≥80% {{pekel2016}}; "
            "(4) Sensitivitas ukuran jendela filter (3×3, 5×5, 7×7) bagi Median+Closing dan Lee+Closing; serta "
            "(5) Stratifikasi tutupan lahan independen ESA WorldCover 2021 (Sawah, Permukiman, Air Permanen) untuk "
            "menilai ketidakpastian label optik."
        ),
        rev_tag="Rev. #2, #3, #4, #5",
    )

    # GAMBAR 1: Peta Wilayah & ENL Multi-ROI
    b.add_full_width_figure(
        FIG_DIR / "gambar1_wilayah_dan_enl.png",
        caption=(
            "Gambar 1. (a) Peta wilayah uji (citra warna alami Sentinel-2, 23 Maret 2024) yang menampilkan batas tiga "
            "sub-ROI koridor (K-A: Jalan Pantura, K-B: Tanggul Sungai Wulan, K-C: Irigasi Utara) serta lokasi enam "
            "petak air terbuka homogen 160 m × 160 m (E1–E6) yang dipilih secara blind dari optik untuk ENL; "
            "(b) Perbandingan ENL skala linear lintas Tanpa Filter, Median 5×5, dan Lee adaptif lokal 5×5 pada "
            "Scene 1–3 (batang menunjukkan rerata ± simpangan baku dari N = 6 petak; garis titik menandai ENL nominal "
            "Sentinel-1 IW GRD ≈ 4,4)."
        ),
        width_cm=17.4,
        rev_tag="Rev. #1, #6",
    )

    # ==================== 4. HASIL DAN PEMBAHASAN ====================
    b.add_section_heading("4. Hasil dan Pembahasan")

    b.add_subsection_heading("4.1. Kalibrasi Ulang ENL Multi-ROI Blind dan Kestabilan Ambang Otsu")
    b.add_body_paragraph(
        R(
            f"Tabel III dan Gambar 1b melaporkan hasil pengukuran ENL skala linear pada enam petak air terbuka blind "
            f"160 m × 160 m. Pada akuisisi puncak banjir pasca-jebol (Scene 2, 19 Mar Ascending), ENL citra mentah "
            f"mencapai rerata {_id_f(enl_s2['raw']['mean'],2)} ± {_id_f(enl_s2['raw']['std'],2)} (median "
            f"{_id_f(enl_s2['raw']['median'],2)}, rentang {_id_f(enl_s2['raw']['min'],2)}–{_id_f(enl_s2['raw']['max'],2)}), "
            f"mendekati nilai teoretis multi-look Sentinel-1 IW GRD (~4,4) {{{{mullissa2021}}}}. Kedua filter skala "
            f"linear meredam speckle secara nyata pada geometri petak yang identik: Median 5×5 menaikkan ENL ke "
            f"{_id_f(enl_s2['median_5x5']['mean'],2)} ± {_id_f(enl_s2['median_5x5']['std'],2)} ({_id_f(enl2_med_mult,1)}× "
            f"Mentah), sedangkan Lee adaptif lokal 5×5 mencapai {_id_f(enl_s2['local_adaptive_lee_5x5']['mean'],2)} ± "
            f"{_id_f(enl_s2['local_adaptive_lee_5x5']['std'],2)} ({_id_f(enl2_lee_mult,1)}× Mentah, median "
            f"{_id_f(enl_s2['local_adaptive_lee_5x5']['median'],2)}). Pada Scene 1 pra-jebol (15 Mar Descending) dan "
            f"Scene 3 pasca-puncak (27 Mar Descending), ENL mentah lebih rendah ({_id_f(enl_s1['raw']['mean'],2)} ± "
            f"{_id_f(enl_s1['raw']['std'],2)} dan {_id_f(enl_s3['raw']['mean'],2)} ± {_id_f(enl_s3['raw']['std'],2)}) "
            f"karena pantulan spekular mendekati lantai derau NESZ (−24 s.d. −26 dB) dan genangan lebih dangkal "
            f"sehingga batang padi yang muncul menaikkan varians linear; kendati demikian, kedua filter tetap "
            f"meningkatkan ENL sebesar {_id_f(min(enl_other_mults),1)}×–{_id_f(max(enl_other_mults),1)}×. Kalibrasi "
            f"multi-ROI blind ini menggantikan seluruh angka ENL lama yang tidak valid."
        ),
        rev_tag="Rev. #1",
    )

    # TABEL III: Blind Multi-ROI ENL
    enl_rows = []
    for p in data["blind_enl"]["by_scene"]["Scene2_Mar19_S2"]["patches"]:
        enl_rows.append([
            p["roi_id"],
            f"{_id_f(p['center_lon'],4)}; {_id_f(p['center_lat'],4)}",
            f"{p['size_m']}×{p['size_m']} ({p['n_pixels']})",
            f"{_id_f(p['raw_db_mean'],2)} ± {_id_f(p['raw_db_std'],2)}",
            f"{_id_f(p['raw_lin_mean'],4)} / {p['raw_lin_var']:.2e}".replace(".", ","),
            _id_f(p["enl_raw"], 2),
            _id_f(p["enl_med"], 2),
            _id_f(p["enl_lee"], 2),
        ])
    enl_rows.append([
        "Rerata ± SB Scene 2", "6 Petak Blind (19 Mar)", "160×160 m", "—", "Skala linear",
        f"{_id_f(enl_s2['raw']['mean'],2)} ± {_id_f(enl_s2['raw']['std'],2)}",
        f"{_id_f(enl_s2['median_5x5']['mean'],2)} ± {_id_f(enl_s2['median_5x5']['std'],2)}",
        f"{_id_f(enl_s2['local_adaptive_lee_5x5']['mean'],2)} ± {_id_f(enl_s2['local_adaptive_lee_5x5']['std'],2)}",
    ])
    enl_rows.append([
        "Rerata ± SB Scene 1", "6 Petak Sama (15 Mar)", "160×160 m", "—", "Pra-jebol Desc",
        f"{_id_f(enl_s1['raw']['mean'],2)} ± {_id_f(enl_s1['raw']['std'],2)}",
        f"{_id_f(enl_s1['median_5x5']['mean'],2)} ± {_id_f(enl_s1['median_5x5']['std'],2)}",
        f"{_id_f(enl_s1['local_adaptive_lee_5x5']['mean'],2)} ± {_id_f(enl_s1['local_adaptive_lee_5x5']['std'],2)}",
    ])
    enl_rows.append([
        "Rerata ± SB Scene 3", "6 Petak Sama (27 Mar)", "160×160 m", "—", "Bertahan Desc",
        f"{_id_f(enl_s3['raw']['mean'],2)} ± {_id_f(enl_s3['raw']['std'],2)}",
        f"{_id_f(enl_s3['median_5x5']['mean'],2)} ± {_id_f(enl_s3['median_5x5']['std'],2)}",
        f"{_id_f(enl_s3['local_adaptive_lee_5x5']['mean'],2)} ± {_id_f(enl_s3['local_adaptive_lee_5x5']['std'],2)}",
    ])
    b.add_full_width_table(
        caption="TABEL III. HASIL KALIBRASI ENL MULTI-ROI PADA ENAM PETAK AIR TERBUKA BLIND (SKALA DAYA LINEAR)",
        headers=["ID Petak", "Pusat (Bujur; Lintang)", "Ukuran (m / px)", "VV Mentah (dB)", "Linear μ / σ²", "ENL Mentah", "ENL Med 5×5", "ENL Lee 5×5"],
        rows=enl_rows,
        col_widths_cm=[2.6, 2.7, 2.2, 2.3, 3.0, 1.6, 1.7, 1.8],
        footnote=(
            "Catatan: Keenam petak 160 m × 160 m dipilih murni dari masker optik Sentinel-2 & Landsat-9 tanpa melihat "
            "keluaran filter SAR. Geometri identik diuji untuk Mentah, Median 5×5, dan Lee adaptif lokal 5×5 (I = 10^(VV/10))."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #1, #11",
        align_cols=["L", "C", "C", "C", "C", "C", "C", "C"],
        bold_row_indices={len(enl_rows) - 3},
    )

    b.add_body_paragraph(
        R(
            f"Pada seluruh empat akuisisi, ambang batas Global Otsu tetap stabil di dalam setiap tanggal (selisih antarfilter "
            f"≤ 0,30 dB): Scene 1 ({_id_f(s1['th_raw'],2)} / {_id_f(s1['th_med'],2)} / {_id_f(s1['th_lee'],2)} dB; "
            f"C1 Edge Otsu = {_id_f(s1['th_c1_edge_otsu'],2)} dB), Scene 2 ({_id_f(s2['th_raw'],2)} / "
            f"{_id_f(s2['th_med'],2)} / {_id_f(s2['th_lee'],2)} dB; C1 = {_id_f(s2['th_c1_edge_otsu'],2)} dB), Scene 3 "
            f"({_id_f(s3['th_raw'],2)} / {_id_f(s3['th_med'],2)} / {_id_f(s3['th_lee'],2)} dB; C1 = "
            f"{_id_f(s3['th_c1_edge_otsu'],2)} dB), dan Scene 4 ({_id_f(s4['th_raw'],2)} / {_id_f(s4['th_med'],2)} / "
            f"{_id_f(s4['th_lee'],2)} dB; C1 = {_id_f(s4['th_c1_edge_otsu'],2)} dB). Di dalam satu rumpun filter "
            f"(K1=K2=K3, K4=K5=K6, K7=K8=K9), ambang identik karena morfologi bekerja pasca-segmentasi; sedangkan antarfilter, "
            f"peredaman speckle menyempitkan sebaran tiap kelas tanpa menggeser rata-rata puncak air dan darat (Gambar 5, "
            f"baris bawah)."
        ),
        rev_tag="Rev. #7",
    )

    b.add_subsection_heading("4.2. Evaluasi Lintas Akuisisi (Scene 1–4) dan Pembalikan Peringkat Jeda Waktu")
    b.add_body_paragraph(
        R(
            f"Tabel IV dan Gambar 3 merangkum evaluasi terpadu pada empat akuisisi (44 hasil eksperimen terdokumentasi). "
            f"Temuan inti penelitian menjawab langsung persoalan jeda waktu: pada Scene 1 pra-jebol berjeda 7,2 hari "
            f"(15 Mar vs. S2 23 Mar), Recall tertekan di kisaran {_id_f(m_s1['K2']['recall'])}–{_id_f(m_s1['K3']['recall'])} "
            f"sehingga K3 tanpa filter tampak memuncaki F1 piksel ({_id_f(m_s1['K3']['f1'])}) di atas K6 "
            f"({_id_f(m_s1['K6']['f1'])}) dan K9 ({_id_f(m_s1['K9']['f1'])}). Begitu lintasan SAR merekam puncak banjir "
            f"pasca-jebol (Scene 2, 19 Mar, Δt = −3,7 hari), F1 piksel melonjak +0,22 hingga +0,26 di seluruh konfigurasi "
            f"dan peringkat metode BERBALIK: konfigurasi berfilter K6 (F1 = {_id_f(m_s2['K6']['f1'])}; IoU = "
            f"{_id_f(m_s2['K6']['iou'])}) dan K9 (F1 = {_id_f(m_s2['K9']['f1'])}; IoU = {_id_f(m_s2['K9']['iou'])}) "
            f"mengungguli K3 tanpa filter (F1 = {_id_f(m_s2['K3']['f1'])}; IoU = {_id_f(m_s2['K3']['iou'])}) maupun "
            f"baseline K1 ({_id_f(m_s2['K1']['f1'])})."
        ),
        rev_tag="Rev. #0, #2, #7, #8",
    )
    b.add_body_paragraph(
        R(
            f"Pembalikan peringkat tersebut bukan sekadar efek pergantian orbit: pada Scene 3 (27 Mar Descending—orbit 76 "
            f"yang identik dengan Scene 1—divalidasi terhadap Landsat-9 26 Mar yang 93,0% bebas awan, Δt = +1,8 hari), "
            f"K6 (F1 = {_id_f(m_s3['K6']['f1'])}) dan K9 (F1 = {_id_f(m_s3['K9']['f1'])}) kembali mengungguli K3 "
            f"({_id_f(m_s3['K3']['f1'])}) sekaligus mendongkrak Boundary F1 20 m dari {_id_f(m_s3['K3']['bf1_2px'])} (K3) "
            f"menjadi {_id_f(m_s3['K9']['bf1_2px'])} (K9, {_id_sf(s3_bf1_gain)}). Sebaliknya, pada akuisisi fase surut "
            f"di hari yang sama (Scene 4, 12 Apr, Δt = +8 jam, proporsi air {_id_f(s4['ref_water_prop_valid_clear']*100,1)}%), "
            f"ketidakseimbangan histogram mendorong ambang Global Otsu bergeser lebih terang sehingga memicu positif semu "
            f"padat di lahan lembap (Precision = {_id_f(m_s4['K1']['precision'])}–{_id_f(m_s4['K7']['precision'])}) dan "
            f"membalik urutan morfologi pada seluruh filter: Opening (K2 = {_id_f(m_s4['K2']['f1'])}, K5 = "
            f"{_id_f(m_s4['K5']['f1'])}, K8 = {_id_f(m_s4['K8']['f1'])}) mengungguli Tanpa Morfologi dan Closing "
            f"(K3 = {_id_f(m_s4['K3']['f1'])}, K6 = {_id_f(m_s4['K6']['f1'])}, K9 = {_id_f(m_s4['K9']['f1'])}) karena "
            f"erosi memangkas bintik positif semu alih-alih memperbesarnya. Sementara itu, pada ketiga akuisisi fase "
            f"banjir bimodal (Scene 1–3, proporsi air 24%–41%), Closing selalu meraih F1 dan Recall tertinggi pada 9 dari "
            f"9 pasangan filter–scene, dan urutan ketat Closing > Tanpa Morfologi > Opening berlaku pada 6 dari 6 "
            f"pasangan berfilter (sedangkan K2 sedikit melampaui K1 pada Scene 2–3 akibat pemangkasan FP mentah dengan "
            f"penurunan Recall −0,038 s.d. −0,081). Selisih sempit antar-perlakuan dalam satu filter (misalnya K6 − K4 = "
            f"{_id_sf(k6_k4_s1_diff)} di Scene 1 dan {_id_sf(k6_k4_s2_diff)} di Scene 2; K9 − K7 = {_id_sf(k9_k7_s2_diff)} "
            f"di Scene 2) ditafsirkan secara deskriptif: besarannya kecil (0,002–0,010), namun arahnya konsisten lintas "
            f"scene sehingga mengonfirmasi Hipotesis H2 dan H3 khusus pada rezim banjir bimodal."
        ),
        rev_tag="Rev. #2, #5, #7",
    )
    b.add_body_paragraph(
        R(
            f"Pembandingan terhadap metode eksternal menyingkap keunggulan yang bergantung pada kondisi genangan "
            f"(Tabel IV, Gambar 3). Pembanding C1 (Edge Otsu {{{{markert2020}}}}) tertinggal dari Global Otsu pada "
            f"Scene 1–3 (F1 = {_id_f(m_s1['C1_EdgeOtsu']['f1'])}, {_id_f(m_s2['C1_EdgeOtsu']['f1'])}, dan "
            f"{_id_f(m_s3['C1_EdgeOtsu']['f1'])}) karena ambang berbasis tepi bergeser lebih gelap saat batas didominasi "
            f"sawah bervegetasi; namun pada fase surut Scene 4 (proporsi air {_id_f(s4['ref_water_prop_valid_clear']*100,1)}%), "
            f"C1 mengatasi jatuhnya Precision Global Otsu—menaikkan Precision ke {_id_f(m_s4['C1_EdgeOtsu']['precision'])}, "
            f"meraih Boundary F1 20 m tertinggi dari seluruh 11 metode ({_id_f(m_s4['C1_EdgeOtsu']['bf1_2px'])}), dan "
            f"mengungguli semua konfigurasi Closing berfilter (F1 = {_id_f(m_s4['C1_EdgeOtsu']['f1'])} vs. K6 "
            f"{_id_f(m_s4['K6']['f1'])} dan K9 {_id_f(m_s4['K9']['f1'])}), selaras dengan prediksi teoretis efektivitas "
            f"pencuplikan tepi saat histogram tak seimbang {{{{markert2020,cao2019}}}}. Adapun pembanding C2 (Pascaproses "
            f"Luas <50 px pada Lee 5×5 {{{{travert2026}}}}) menyamai K6/K9 pada Scene 2–4 (F1 = "
            f"{_id_f(m_s2['C2_AreaPostProc']['f1'])}, {_id_f(m_s3['C2_AreaPostProc']['f1'])}, dan "
            f"{_id_f(m_s4['C2_AreaPostProc']['f1'])}) dengan jumlah poligon paling rendah ({_id_int(m_s2['C2_AreaPostProc']['n_cc_4'])} "
            f"komponen di Scene 2, turun {_id_f(cc_drop_c2_s2,1)}% dari K1), tetapi menurunkan BF1 20 m "
            f"({_id_f(m_s2['C2_AreaPostProc']['bf1_2px'])} vs. K9 {_id_f(m_s2['K9']['bf1_2px'])}) karena menghapus kantong "
            f"banjir nyata yang luasnya di bawah 0,50 ha."
        ),
        rev_tag="Rev. #9",
    )

    # TABEL IV: Matriks Evaluasi Terpadu Lintas 4 Akuisisi
    t4_headers = [
        "Kode", "Perlakuan (Filter + Pascaproses)",
        "S2 Prec", "S2 Rec", "S2 F1", "S2 IoU", "S2 BF1\n(20m)", "S2 N_CC4\n(N_CC8)", "S2 LCR%\n(Bercak%)",
        "S1 F1\n(−7,2h)", "S3 F1\n(+1,8h L9)", "S4 F1\n(+8j S2)"
    ]
    label_short = {
        "K1": "Mentah + Tanpa (Baseline)",
        "K2": "Mentah + Opening 3×3",
        "K3": "Mentah + Closing 3×3",
        "K4": "Median 5×5 + Tanpa",
        "K5": "Median 5×5 + Opening 3×3",
        "K6": "Median 5×5 + Closing 3×3",
        "K7": "Lee Lokal 5×5 + Tanpa",
        "K8": "Lee Lokal 5×5 + Opening 3×3",
        "K9": "Lee Lokal 5×5 + Closing 3×3",
        "C1_EdgeOtsu": "C1: Lee 5×5 + Edge Otsu",
        "C2_AreaPostProc": "C2: Lee 5×5 + Pasca-Area (<50px)",
    }
    t4_rows = []
    for code, desc in label_short.items():
        r2 = m_s2[code]
        t4_rows.append([
            code.split("_")[0],
            desc,
            _id_f(r2["precision"]),
            _id_f(r2["recall"]),
            _id_f(r2["f1"]),
            _id_f(r2["iou"]),
            _id_f(r2["bf1_2px"]),
            f"{_id_int(r2['n_cc_4'])}\n({_id_int(r2['n_cc_8'])})",
            f"{_id_f(r2['largest_comp_ratio_pct'],1)}%\n({_id_f(r2['specks_lt_5px_pct'],0)}%)",
            _id_f(m_s1[code]["f1"]),
            _id_f(m_s3[code]["f1"]),
            _id_f(m_s4[code]["f1"]),
        ])
    b.add_full_width_table(
        caption="TABEL IV. MATRIKS EVALUASI TERPADU K1–K9 DAN PEMBANDING EKSTERNAL (C1–C2) PADA EPSG:32749 (10 M)",
        headers=t4_headers,
        rows=t4_rows,
        col_widths_cm=[1.0, 3.8, 1.25, 1.25, 1.25, 1.25, 1.3, 1.65, 1.55, 1.2, 1.2, 1.2],
        footnote=(
            f"Catatan: Kolom S2 merinci puncak banjir Scene 2 (19 Mar Asc vs. S2 23 Mar, N_eval = {_id_int(m_s2['K1']['n_eval_pixels'])} px, "
            f"irisan valid = {_id_f(s2['eval_intersection_km2'],2)} km²). Tiga kolom kanan membandingkan F1 piksel pada "
            f"Scene 1 (15 Mar Desc, Δt = −7,2 hari), Scene 3 (27 Mar Desc vs. L9 26 Mar, Δt = +1,8 hari), dan Scene 4 "
            f"(12 Apr Asc vs. S2 12 Apr, Δt = +8 jam). LCR% = rasio luas komponen terbesar; Bercak% = pangsa poligon <5 piksel. "
            f"Baris tebal menandai konfigurasi paling seimbang."
        ),
        font_size_pt=7.1,
        rev_tag="Rev. #2, #5, #6, #7, #9, #11",
        align_cols=["C", "L", "C", "C", "C", "C", "C", "C", "C", "C", "C", "C"],
        bold_row_indices={5, 8, 10},
    )

    # GAMBAR 3: F1 & BF1 Lintas 4 Akuisisi
    b.add_full_width_figure(
        FIG_DIR / "gambar3_lintas_akuisisi_f1_bf1.png",
        caption=(
            "Gambar 3. Perbandingan F1-Score Piksel (biru) dan Boundary F1 toleransi 20 m (hijau) untuk K1–K9 serta "
            "pembanding C1 (Edge Otsu) dan C2 (Pascaproses Luas) pada: (a) Scene 1 (Δt = −7,2 hari), (b) Scene 2 "
            "(Δt = −3,7 hari), (c) Scene 3 (Δt = +1,8 hari, Landsat-9), dan (d) Scene 4 (Δt = +8 jam, fase surut S2)."
        ),
        width_cm=17.4,
        rev_tag="Rev. #2, #5, #9",
    )

    # TABEL V: Matriks Kebingungan (TP/FP/FN/TN) & Luas Valid vs ROI Penuh
    t5_headers = ["Scene & Konfigurasi", "N_eval (px)", "TP (px)", "FP (px)", "FN (px)", "TN (px)", "Luas Valid (km²)", "Luas ROI Penuh (km²)", "OA / Kappa"]
    t5_rows = []
    for sk_lbl, mset in [("S1 (15 Mar)", m_s1), ("S2 (19 Mar)", m_s2), ("S3 (27 Mar L9)", m_s3), ("S4 (12 Apr)", m_s4)]:
        for code in ["K1", "K3", "K6", "K9", "C2_AreaPostProc"]:
            r = mset[code]
            cname = code.split("_")[0]
            t5_rows.append([
                f"{sk_lbl} — {cname}",
                _id_int(r["n_eval_pixels"]),
                _id_int(r["tp"]),
                _id_int(r["fp"]),
                _id_int(r["fn"]),
                _id_int(r["tn"]),
                _id_f(r["area_valid_km2"], 2),
                _id_f(r["area_roi_km2"], 2),
                f"{_id_f(r['oa'])} / {_id_f(r['kappa'])}",
            ])
    b.add_full_width_table(
        caption="TABEL V. RINCIAN PIKSEL TP, FP, FN, TN, PENYEBUT EVALUASI (N_eval), DAN LUAS BANJIR LINTAS SCENE 1–4",
        headers=t5_headers,
        rows=t5_rows,
        col_widths_cm=[3.1, 1.9, 1.75, 1.65, 1.65, 1.85, 1.8, 1.9, 2.3],
        footnote=(
            "Catatan: Seluruh hitungan piksel berasal dari satu eksekusi deterministik (scripts/run_sinta2_full_experiments.py; "
            "diarsipkan di data/runs/sinta2_2026-12-18/table_all_scenes_k1_k9_comparators.csv). Luas Valid dihitung khusus di "
            "dalam eval_mask bebas awan; Luas ROI Penuh mencakup pula area tertutup awan di selatan tempat radar tetap mendeteksi air."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #7, #11",
        align_cols=["L", "R", "R", "R", "R", "R", "C", "C", "C"],
    )

    b.add_subsection_heading("4.3. Kompromi Akurasi–Konektivitas, 4-/8-Tetangga, dan Distribusi Ukuran")
    b.add_body_paragraph(
        R(
            f"Gambar 4 memetakan kompromi antara F1-Score piksel dan jumlah komponen 4-tetangga (N_CC,4) pada Scene 2 "
            f"dan Scene 3 dengan penanda bentuk berbeda per kelompok filter serta garis penunjuk bebas tumpang-tindih. "
            f"Citra mentah (K1) memecah peta genangan menjadi {_id_int(m_s2['K1']['n_cc_4'])} (Scene 2) dan "
            f"{_id_int(m_s3['K1']['n_cc_4'])} (Scene 3) poligon, dengan {_id_f(m_s2['K1']['specks_lt_5px_pct'],1)}% "
            f"berupa bercak terisolasi (<5 piksel). Bahkan setelah Closing (K3), masih tersisa "
            f"{_id_int(m_s2['K3']['n_cc_4'])} poligon pada Scene 2 ({_id_f(m_s2['K3']['specks_lt_5px_pct'],1)}% bercak) "
            f"karena dilasi hanya menggabungkan derau berdekatan tanpa menghapusnya. Melihat N_CC,4 secara tunggal "
            f"terbukti menyesatkan: Median + Opening (K5) menekan komponen Scene 2 menjadi {_id_int(m_s2['K5']['n_cc_4'])} "
            f"(lebih rendah dari K6 sebesar {_id_int(m_s2['K6']['n_cc_4'])}), namun menurunkan F1 ({_id_f(m_s2['K5']['f1'])} "
            f"vs. {_id_f(m_s2['K6']['f1'])}), Recall ({_id_f(m_s2['K5']['recall'])} vs. {_id_f(m_s2['K6']['recall'])}), "
            f"dan BF1 20 m ({_id_f(m_s2['K5']['bf1_2px'])} vs. {_id_f(m_s2['K6']['bf1_2px'])}) karena erosi awal "
            f"menghapus saluran sempit selebar ≤20 m. Pengalihan dari konektivitas 4-tetangga ke 8-tetangga menurunkan "
            f"jumlah komponen secara sistematis sebesar {_id_f(min(c8_drops),1)}%–{_id_f(max(c8_drops),1)}% (misalnya "
            f"K9 Scene 2: {_id_int(m_s2['K9']['n_cc_4'])} → {_id_int(m_s2['K9']['n_cc_8'])}) tanpa mengubah urutan relatif "
            f"konfigurasi. Sementara itu, Largest Component Ratio (LCR) naik dari {_id_f(m_s2['K1']['largest_comp_ratio_pct'],1)}% "
            f"(K1) menjadi {_id_f(m_s2['K6']['largest_comp_ratio_pct'],1)}% (K6), {_id_f(m_s2['K9']['largest_comp_ratio_pct'],1)}% "
            f"(K9), dan {_id_f(m_s2['C2_AreaPostProc']['largest_comp_ratio_pct'],1)}% (C2), memastikan penyatuan tubuh "
            f"banjir utama alih-alih penghapusan fitur nyata."
        ),
        rev_tag="Rev. #6, #8, #12",
    )

    # GAMBAR 4: Trade-Off Plot Bebas Tumpang-Tindih (Menjawab #12)
    b.add_full_width_figure(
        FIG_DIR / "gambar4_tradeoff_f1_vs_cc.png",
        caption=(
            "Gambar 4. Pemetaan kompromi antara F1-Score piksel dan jumlah komponen terhubung 4-tetangga (N_CC,4, "
            "skala logaritmik) untuk K1–K9 serta pembanding C1–C2 pada (a) Scene 2 (Puncak Banjir, 19 Mar) dan "
            "(b) Scene 3 (Hampir Bersamaan, 27 Mar vs. Landsat-9). Bentuk penanda membedakan rumpun filter (lingkaran: "
            "Mentah; persegi: Median 5×5; segitiga: Lee adaptif lokal 5×5; belah ketupat/bintang: C1/C2) dengan garis "
            "penunjuk pendek tanpa tumpang-tindih label."
        ),
        width_cm=17.6,
        rev_tag="Rev. #6, #12",
    )

    b.add_subsection_heading("4.4. Pengujian Langsung Hipotesis H1: Ketajaman Batas dan Evaluasi Koridor")
    b.add_body_paragraph(
        R(
            f"Tabel VI mengevaluasi akurasi batas 20 m (BF1_2px) dan keterhubungan spasial pada tiga sub-ROI koridor "
            f"berlabel (Gambar 1a) untuk Scene 2 dan Scene 3. Di dalam inti banjir luas Scene 2—Koridor Jalan Pantura "
            f"(K-A) dan Tanggul Sungai Wulan (K-B)—konfigurasi berfilter K6 dan K9 mencatat akurasi batas tinggi yang "
            f"hampir identik (Pantura: K6 BF1_2px = {_id_f(corr_s2['Pantura_Corridor']['metrics']['K6']['bf1_2px'])}, "
            f"K9 = {_id_f(corr_s2['Pantura_Corridor']['metrics']['K9']['bf1_2px'])}; Wulan: K6 = "
            f"{_id_f(corr_s2['Wulan_Embankment']['metrics']['K6']['bf1_2px'])}, K9 = "
            f"{_id_f(corr_s2['Wulan_Embankment']['metrics']['K9']['bf1_2px'])}), mengungguli K3 tanpa filter sebesar "
            f"+0,029–+0,032 dan C2 sebesar +0,011–+0,020 sambil memangkas fragmentasi hampir lima kali lipat (Pantura: "
            f"{_id_int(corr_s2['Pantura_Corridor']['metrics']['K9']['n_cc_4'])} vs. "
            f"{_id_int(corr_s2['Pantura_Corridor']['metrics']['K3']['n_cc_4'])} poligon). Sebaliknya, pada jaringan "
            f"saluran sempit Irigasi Utara (K-C) di Scene 2 serta pada KETIGA koridor di Scene 3, Lee adaptif lokal + "
            f"Closing (K9) secara konsisten mengungguli Median + Closing (K6) dalam BF1 20 m: Scene 2 K-C "
            f"({_id_f(corr_s2['North_Irrigation']['metrics']['K9']['bf1_2px'])} vs. "
            f"{_id_f(corr_s2['North_Irrigation']['metrics']['K6']['bf1_2px'])}), Scene 3 Pantura "
            f"({_id_f(corr_s3['Pantura_Corridor']['metrics']['K9']['bf1_2px'])} vs. "
            f"{_id_f(corr_s3['Pantura_Corridor']['metrics']['K6']['bf1_2px'])}), Scene 3 Wulan "
            f"({_id_f(corr_s3['Wulan_Embankment']['metrics']['K9']['bf1_2px'])} vs. "
            f"{_id_f(corr_s3['Wulan_Embankment']['metrics']['K6']['bf1_2px'])}), dan Scene 3 K-C "
            f"({_id_f(corr_s3['North_Irrigation']['metrics']['K9']['bf1_2px'])} vs. "
            f"{_id_f(corr_s3['North_Irrigation']['metrics']['K6']['bf1_2px'])}). Perlu dicatat bahwa pembanding C2 "
            f"mengalami penurunan batas tajam di koridor saluran sempit (Scene 3 K-C BF1_2px = "
            f"{_id_f(corr_s3['North_Irrigation']['metrics']['C2_AreaPostProc']['bf1_2px'])} vs. K9 "
            f"{_id_f(corr_s3['North_Irrigation']['metrics']['K9']['bf1_2px'])}) karena penghapusan poligon <50 piksel "
            f"menghilangkan genangan saluran sempit yang nyata, sedangkan K3 mentah mempertahankan Recall saluran "
            f"sedikit lebih tinggi dengan konsekuensi fragmentasi 6,4×–6,7× lipat. Hasil ini memberi dukungan bersyarat "
            f"atas Hipotesis H1: Lee adaptif lokal menyamai Median di inti banjir luas dan menjaga kontur batas lebih "
            f"baik pada saluran pertanian sempit serta koridor fase bertahan."
        ),
        rev_tag="Rev. #5, #6, #8",
    )

    # TABEL VI: Evaluasi Koridor
    t6_headers = [
        "Sub-ROI Koridor (Scene 2 & 3)",
        "K1 (Mentah)\nF1 / BF1 / CC4",
        "K3 (Mth+Cl)\nF1 / BF1 / CC4",
        "K5 (Med+Op)\nF1 / BF1 / CC4",
        "K6 (Med+Cl)\nF1 / BF1 / CC4",
        "K9 (Lee+Cl)\nF1 / BF1 / CC4",
        "C2 (PascaArea)\nF1 / BF1 / CC4",
    ]
    t6_rows = []
    for sk_tag, cdict in [("S2", corr_s2), ("S3", corr_s3)]:
        for ckey, short_c in [("Pantura_Corridor", "K-A: Jalan Pantura"), ("Wulan_Embankment", "K-B: Tanggul Wulan"), ("North_Irrigation", "K-C: Irigasi Utara")]:
            md = cdict[ckey]["metrics"]
            def _cell(c):
                x = md[c]
                return f"{_id_f(x['f1'],3)} / {_id_f(x['bf1_2px'],3)}\n({_id_int(x['n_cc_4'])})"
            t6_rows.append([f"{sk_tag} — {short_c}", _cell("K1"), _cell("K3"), _cell("K5"), _cell("K6"), _cell("K9"), _cell("C2_AreaPostProc")])
    b.add_full_width_table(
        caption="TABEL VI. EVALUASI F1 PIKSEL, BOUNDARY F1 (20 M), DAN FRAGMENTASI (CC4) PADA TIGA KORIDOR UJI",
        headers=t6_headers,
        rows=t6_rows,
        col_widths_cm=[3.5, 2.4, 2.4, 2.4, 2.4, 2.4, 2.4],
        footnote=(
            "Catatan: Tiap sel memuat F1 Piksel / Boundary F1 toleransi 20 m (BF1_2px) dan (jumlah komponen N_CC,4) "
            "di dalam sub-ROI koridor pada Gambar 1a. K9 menyamai K6 di inti banjir Scene 2 (K-A, K-B) dan mencatat "
            "BF1_2px tertinggi di saluran sempit K-C serta seluruh koridor Scene 3."
        ),
        font_size_pt=7.3,
        rev_tag="Rev. #5, #6, #11",
        align_cols=["L", "C", "C", "C", "C", "C", "C"],
    )

    b.add_subsection_heading("4.5. Bukti Fisik Backscatter Dua Arah pada Blok FN/FP Scene 1 dan Uji Area Stabil")
    b.add_body_paragraph(
        R(
            f"Gambar 5 membandingkan peta galat spasial 3-warna (TP hijau, FP merah, FN kuning) antara Scene 1 (15 Mar) "
            f"dan Scene 2 (19 Mar). Blok FN kuning yang besar di bagian barat laut dan tengah Scene 1 berubah nyata "
            f"menjadi TP hijau pada Scene 2. Di luar kronologi berita, pengukuran fisik hambur-balik radar membuktikan "
            f"perluasan genangan ini secara langsung: di dalam area FN konfigurasi K9 pada Scene 1, rerata VV tanggal "
            f"15 Maret adalah {_id_f(fn_vv15,2)} dB (khas tanah pertanian lembap yang belum tergenang, jauh di atas ambang "
            f"Otsu {_id_f(s1['th_lee'],2)} dB dan +{_id_f(fn_vv15 - tp_vv15,2)} dB lebih terang dari rerata air TP "
            f"Scene 1 sebesar {_id_f(tp_vv15,2)} dB), lalu anjlok sebesar {_id_f(fn_vv15 - fn_vv19,2)} dB menjadi "
            f"{_id_f(fn_vv19,2)} dB pada 19 Maret (sebelum naik lagi ke {_id_f(fn_vv27,2)} dB saat mulai surut pada 27 "
            f"Maret), dengan {_id_f(fn_conv_pct,1)}% piksel FN Scene 1 berubah langsung menjadi genangan terdeteksi pada "
            f"19 Maret. Saat Scene 1 dievaluasi khusus pada subset area stabil terkonfirmasi ({_id_f(st_area,2)} km² "
            f"tempat acuan S2 23 Mar dan L9 26 Mar sepakat serta |VV_19Mar − VV_15Mar| < 2,0 dB), akurasi Scene 1 "
            f"melonjak tajam ke F1 = {_id_f(st_res['K3']['f1'])} (K3), {_id_f(st_res['K6']['f1'])} (K6), dan "
            f"{_id_f(st_res['K9']['f1'])} (K9), memastikan bahwa rendahnya Recall penuh Scene 1 (~0,42–0,52) terutama "
            f"disebabkan oleh perluasan fisik genangan pasca-17 Maret."
        ),
        rev_tag="Rev. #2",
    )
    b.add_body_paragraph(
        R(
            f"Pemeriksaan multitemporal atas jalur FP merah di sektor tenggara ROI (110,76°–110,82° BT, 6,90°–6,85° LS) "
            f"menunjukkan mekanisme cerminan (penyurutan) dari jeda waktu yang sama. Pada piksel FP tenggara tersebut, "
            f"hambur-balik radar 15 Maret bersifat sangat spekular (rerata VV = {_id_f(fp_se.get('VV_15_mean',0),2)} ± "
            f"{_id_f(fp_se.get('VV_15_stdDev',0),2)} dB, khas air genangan awal), kemudian menguat kembali sebesar "
            f"+{_id_f(fp_se.get('VV_19_mean',0) - fp_se.get('VV_15_mean',0),2)} dB menjadi "
            f"{_id_f(fp_se.get('VV_19_mean',0),2)} ± {_id_f(fp_se.get('VV_19_stdDev',0),2)} dB pada 19 Maret dan "
            f"{_id_f(fp_se.get('VV_27_mean',0),2)} ± {_id_f(fp_se.get('VV_27_stdDev',0),2)} dB pada 27 Maret. Tumpang-susun "
            f"independen ESA WorldCover 2021 mencatat {_id_f(fp_crop_pct,1)}% piksel tersebut berada di lahan sawah "
            f"(kelas 40), dan pada lintasan Sentinel-2 tanggal 23 Maret indeks optiknya telah kembali mencerminkan lahan "
            f"mengering/bervegetasi (MNDWI = {_id_f(fp_se.get('MNDWI_mean',0),3)} ± {_id_f(fp_se.get('MNDWI_stdDev',0),3)}; "
            f"NDVI = {_id_f(fp_se.get('NDVI_mean',0),3)} ± {_id_f(fp_se.get('NDVI_stdDev',0),3)}). Gabungan penurunan "
            f"FN barat laut ({_id_f(fn_vv15,2)} → {_id_f(fn_vv19,2)} dB) dan kenaikan FP tenggara "
            f"({_id_f(fp_se.get('VV_15_mean',0),2)} → {_id_f(fp_se.get('VV_19_mean',0),2)} dB) merupakan bukti fisik dua "
            f"arah bahwa genangan meluas ke barat laut seusai 17 Maret sekaligus surut di petak sawah tenggara. "
            f"Stratifikasi ESA WorldCover 2021 se-ROI pada Scene 2 turut mengonfirmasi sebaran spektral antar-kelas: "
            f"Sawah bererata VV = {_id_f(wc_crop['VV_19_mean'],2)} ± {_id_f(wc_crop['VV_19_stdDev'],2)} dB "
            f"(MNDWI = {_id_f(wc_crop['MNDWI_mean'],2)} ± {_id_f(wc_crop['MNDWI_stdDev'],2)}), Permukiman VV = "
            f"{_id_f(wc_built['VV_19_mean'],2)} ± {_id_f(wc_built['VV_19_stdDev'],2)} dB (MNDWI = "
            f"{_id_f(wc_built['MNDWI_mean'],2)} ± {_id_f(wc_built['MNDWI_stdDev'],2)}), dan Air Permanen VV = "
            f"{_id_f(wc_water['VV_19_mean'],2)} ± {_id_f(wc_water['VV_19_stdDev'],2)} dB (MNDWI = "
            f"{_id_f(wc_water['MNDWI_mean'],2)})."
        ),
        rev_tag="Rev. #2, #3",
    )

    # GAMBAR 5: Peta Galat Spasial 3-Warna + Histogram Bimodal (Menjawab #10)
    b.add_full_width_figure(
        FIG_DIR / "gambar5_peta_galat_dan_histogram.png",
        caption=(
            "Gambar 5. Baris atas dan tengah: Peta galat spasial 3-warna (TP hijau, FP merah, FN kuning, TN gelap, "
            "awan/masker abu-abu) yang membandingkan Scene 1 (15 Mar, Δt = −7,2 hari) terhadap Scene 2 (19 Mar, "
            "Δt = −3,7 hari) pada K1, K3, K5, K9, dan pembanding C2, memperlihatkan perubahan blok FN kuning Scene 1 "
            "menjadi TP hijau pasca-jebolnya tanggul 17 Maret. Baris bawah: Histogram VV 350 kelas (−30 s.d. 0 dB) "
            "beserta posisi ambang Global Otsu dan C1 Edge Otsu."
        ),
        width_cm=17.6,
        rev_tag="Rev. #2, #7, #10",
    )

    b.add_subsection_heading("4.6. Uji Sensitivitas Ambang MNDWI, Masker Prabanjir, dan Ukuran Kernel")
    b.add_body_paragraph(
        R(
            f"Tabel VII dan Gambar 6 menguji ketahanan temuan terhadap tiga parameter kunci pada puncak banjir Scene 2. "
            f"Pertama, variasi ambang referensi MNDWI Sentinel-2 pada rentang lazim (−0,10; −0,05; 0,00; +0,05) "
            f"mempertahankan F1 konfigurasi K9 di kisaran sempit "
            f"({_id_f(mndwi_s['scene2_by_threshold']['mndwi_+0.05']['metrics']['K9']['f1'])}–"
            f"{_id_f(mndwi_s['scene2_by_threshold']['mndwi_-0.05']['metrics']['K9']['f1'])}) dengan kestabilan peringkat "
            f"K1–K9 yang tinggi (Spearman ρ = {_id_f(min_std_rho,3)}–1,000, p < 0,025; dan ρ ≥ 0,933, p < 0,001 pada "
            f"[−0,05; +0,05]). Pada ambang otomatis Otsu-MNDWI yang lebih ketat ({_id_f(mndwi_otsu,3)}), yang hanya "
            f"melabeli inti air terbuka dalam dan mengeluarkan pinggiran sawah keruh, Opening sedikit melampaui Closing "
            f"di dalam tiap kelompok filter (menurunkan ρ sembilan konfigurasi menjadi {_id_f(otsu_rho,3)}, p = "
            f"{_id_f(otsu_p,3)}), namun seluruh konfigurasi berfilter (K4–K9, F1 = 0,8120–0,8138) tetap jelas "
            f"mengungguli citra tanpa filter K1–K3 (0,7924–0,8060). Kedua, variasi ambang masker air permanen prabanjir "
            f"dari −15 ke −18 dB mengubah luas area termasker dari {_id_f(mask_s['sar_-15dB']['perm_water_excl_km2'],2)} km² "
            f"ke {_id_f(mask_s['sar_-18dB']['perm_water_excl_km2'],2)} km² dengan pergeseran F1 nyaris nol (≤0,0001), "
            f"sementara penggantian ke JRC Global Surface Water ≥80% {{{{pekel2016}}}} (0,00 km² karena sungai/saluran "
            f"daratan lebih sempit dari piksel JRC 30 m) hanya menggeser F1 K9 sebesar {_id_f(mask_k9_drift)} "
            f"({_id_f(mask_k9_min)}–{_id_f(mask_k9_max)}) tanpa mengubah keunggulan K6/K9 atas K3. Ketiga, uji ukuran "
            f"jendela filter 3×3 (30 m), 5×5 (50 m), dan 7×7 (70 m) membuktikan mengapa F1 piksel tunggal luput "
            f"mendeteksi penghalusan berlebih: perluasan ke 7×7 justru sedikit menaikkan F1 piksel (Lee: "
            f"{_id_f(kern_s['3x3']['lee_close']['f1'])} → {_id_f(kern_s['7x7']['lee_close']['f1'])}; Median: "
            f"{_id_f(kern_s['3x3']['med_close']['f1'])} → {_id_f(kern_s['7x7']['med_close']['f1'])}) sambil menekan "
            f"poligon ({_id_int(kern_s['3x3']['lee_close']['n_cc_4'])} → {_id_int(kern_s['7x7']['lee_close']['n_cc_4'])}), "
            f"tetapi menurunkan Recall ({_id_f(kern_s['3x3']['lee_close']['recall'])} → "
            f"{_id_f(kern_s['7x7']['lee_close']['recall'])}) dan menjatuhkan Boundary F1 20 m secara tajam pada Median "
            f"({_id_f(kern_s['3x3']['med_close']['bf1_2px'])} → {_id_f(kern_s['5x5']['med_close']['bf1_2px'])} → "
            f"{_id_f(kern_s['7x7']['med_close']['bf1_2px'])}) dibanding penurunan lebih landai pada Lee adaptif lokal "
            f"({_id_f(kern_s['3x3']['lee_close']['bf1_2px'])} → {_id_f(kern_s['5x5']['lee_close']['bf1_2px'])} → "
            f"{_id_f(kern_s['7x7']['lee_close']['bf1_2px'])}). Di ketiga ukuran kernel, Lee adaptif lokal selalu "
            f"mengungguli Median dalam BF1 20 m dengan selisih melebar dari +0,0033 (3×3), +0,0052 (5×5), hingga "
            f"+0,0239 (7×7), mengukuhkan jendela 5×5 sebagai titik kompromi sebelum pengaburan batas di 7×7."
        ),
        rev_tag="Rev. #3, #4, #5",
    )

    # TABEL VII: Ringkasan Uji Sensitivitas
    t7_headers = ["Sumbu & Varian Sensitivitas", "Parameter / Luas", "K3 F1", "K6 F1 (BF1)", "K9 F1 (BF1)", "Kestabilan / Temuan"]
    t7_rows = [
        [
            "MNDWI > −0,10 (Scene 2)", "Sawah basah longgar",
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_-0.10"]["metrics"]["K3"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_-0.10"]["metrics"]["K6"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_-0.10"]["metrics"]["K9"]["f1"]),
            f"ρ = {_id_f(mndwi_s['scene2_by_threshold']['mndwi_-0.10']['spearman_rho_vs_0.00'],3)} (p=0,025)",
        ],
        [
            "MNDWI > 0,00 (Baku)", "Acuan optik utama",
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_0.00"]["metrics"]["K3"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_0.00"]["metrics"]["K6"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_0.00"]["metrics"]["K9"]["f1"]),
            "Baseline referensi (ρ = 1,000)",
        ],
        [
            f"MNDWI > Otsu ({_id_f(mndwi_otsu,3)})", "Ambang optik otomatis",
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_otsu"]["metrics"]["K3"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_otsu"]["metrics"]["K6"]["f1"]),
            _id_f(mndwi_s["scene2_by_threshold"]["mndwi_otsu"]["metrics"]["K9"]["f1"]),
            f"ρ = {_id_f(otsu_rho,3)}; K4–K9 > K1–K3",
        ],
        [
            "Air Perm.: SAR < −15 dB", f"Keluarkan {_id_f(mask_s['sar_-15dB']['perm_water_excl_km2'],2)} km²",
            _id_f(mask_s["sar_-15dB"]["K3"]["f1"]),
            _id_f(mask_s["sar_-15dB"]["K6"]["f1"]),
            _id_f(mask_s["sar_-15dB"]["K9"]["f1"]),
            "K6/K9 tetap unggul atas K3",
        ],
        [
            "Air Perm.: SAR < −18 dB", f"Keluarkan {_id_f(mask_s['sar_-18dB']['perm_water_excl_km2'],2)} km²",
            _id_f(mask_s["sar_-18dB"]["K3"]["f1"]),
            _id_f(mask_s["sar_-18dB"]["K6"]["f1"]),
            _id_f(mask_s["sar_-18dB"]["K9"]["f1"]),
            f"Pergeseran F1 K9 = {_id_f(mask_k9_drift)}",
        ],
        [
            "Air Perm.: JRC GSW ≥80%", f"Keluarkan {_id_f(mask_s['jrc_occ_ge_80']['perm_water_excl_km2'],2)} km²",
            _id_f(mask_s["jrc_occ_ge_80"]["K3"]["f1"]),
            _id_f(mask_s["jrc_occ_ge_80"]["K6"]["f1"]),
            _id_f(mask_s["jrc_occ_ge_80"]["K9"]["f1"]),
            "Selaras dengan SAR −16 dB",
        ],
        [
            "Jendela Filter: 3×3 (30 m)", f"CC4 Med/Lee: {_id_int(kern_s['3x3']['med_close']['n_cc_4'])}/{_id_int(kern_s['3x3']['lee_close']['n_cc_4'])}",
            "—",
            f"{_id_f(kern_s['3x3']['med_close']['f1'])} ({_id_f(kern_s['3x3']['med_close']['bf1_2px'],3)})",
            f"{_id_f(kern_s['3x3']['lee_close']['f1'])} ({_id_f(kern_s['3x3']['lee_close']['bf1_2px'],3)})",
            "Recall & BF1 tinggi, CC4 tinggi",
        ],
        [
            "Jendela Filter: 5×5 (50 m)", f"CC4 Med/Lee: {_id_int(kern_s['5x5']['med_close']['n_cc_4'])}/{_id_int(kern_s['5x5']['lee_close']['n_cc_4'])}",
            "—",
            f"{_id_f(kern_s['5x5']['med_close']['f1'])} ({_id_f(kern_s['5x5']['med_close']['bf1_2px'],3)})",
            f"{_id_f(kern_s['5x5']['lee_close']['f1'])} ({_id_f(kern_s['5x5']['lee_close']['bf1_2px'],3)})",
            "Kompromi F1, BF1 & CC4 terbaik",
        ],
        [
            "Jendela Filter: 7×7 (70 m)", f"CC4 Med/Lee: {_id_int(kern_s['7x7']['med_close']['n_cc_4'])}/{_id_int(kern_s['7x7']['lee_close']['n_cc_4'])}",
            "—",
            f"{_id_f(kern_s['7x7']['med_close']['f1'])} ({_id_f(kern_s['7x7']['med_close']['bf1_2px'],3)})",
            f"{_id_f(kern_s['7x7']['lee_close']['f1'])} ({_id_f(kern_s['7x7']['lee_close']['bf1_2px'],3)})",
            "Penghalusan berlebih jatuhkan BF1",
        ],
    ]
    b.add_full_width_table(
        caption="TABEL VII. RINGKASAN UJI SENSITIVITAS SCENE 2 (AMBANG MNDWI, MASKER AIR PERMANEN, & UKURAN KERNEL)",
        headers=t7_headers,
        rows=t7_rows,
        col_widths_cm=[3.8, 3.0, 2.2, 2.7, 2.7, 3.5],
        footnote=(
            "Catatan: Korelasi Spearman ρ mengukur kestabilan urutan peringkat K1–K9 terhadap ambang baku MNDWI > 0,00. "
            "Uji ukuran kernel membandingkan Median+Closing (rumpun K6) dan Lee adaptif lokal+Closing (rumpun K9)."
        ),
        font_size_pt=7.2,
        rev_tag="Rev. #3, #4, #5, #11",
        align_cols=["L", "C", "C", "C", "C", "L"],
    )

    # GAMBAR 6: Grafik Sensitivitas 3-Panel
    b.add_full_width_figure(
        FIG_DIR / "gambar6_uji_sensitivitas.png",
        caption=(
            "Gambar 6. Analisis sensitivitas pada puncak banjir Scene 2: (a) variasi ambang referensi MNDWI Sentinel-2 "
            "(−0,10 hingga Otsu-MNDWI otomatis); (b) variasi aturan masker air permanen prabanjir (SAR −15 s.d. −18 dB "
            "vs. JRC GSW ≥80%); serta (c) pengaruh ukuran jendela filter speckle (3×3, 5×5, 7×7) terhadap Boundary F1 "
            "20 m (garis penuh) dan jumlah komponen 4-tetangga (garis putus-putus)."
        ),
        width_cm=17.6,
        rev_tag="Rev. #3, #4, #5",
    )

    b.add_subsection_heading("4.7. Keterbatasan Penelitian dan Batas Ruang Lingkup Kesimpulan")
    b.add_body_paragraph(
        R(
            "Empat keterbatasan membatasi penafsiran hasil studi ini. Pertama, meskipun penambahan Landsat-9 (Δt = +1,8 "
            "hari) dan Sentinel-2 hari yang sama (Δt = +8 jam) menuntaskan bias jeda 7,2 hari pra-jebol, resolusi asli "
            "30 m kanal Landsat-9 mengharuskan interpolasi bilinear ke 10 m yang sedikit menghaluskan tepi acuan pada "
            "Scene 3. Kedua, peta referensi MNDWI optik tetap peka terhadap tajuk padi rapat dan air keruh dangkal, "
            "tercermin dari besarnya simpangan baku kelas sawah WorldCover serta transisi penyurutan cepat di tenggara. "
            "Ketiga, pengujian terfokus pada satu cekungan banjir aluvial di Jawa Tengah sehingga penerapan pada kawasan "
            "perkotaan berbangunan rapat atau hutan rawa memerlukan uji terpisah. Keempat, kendati K6, K9, dan C2 "
            "menunjukkan kompromi empiris akurasi–konektivitas yang lebih baik dibanding citra mentah pasca-jebol, kami "
            "secara sadar menahan diri dari rekomendasi operasional penutupan ruas jalan atau navigasi darurat sebelum "
            "dilakukan validasi lapangan pada koridor terukur bersama penilaian biaya galat FP/FN bersama pengguna peta."
        ),
        rev_tag="Rev. #2, #3, #8",
    )

    # ==================== 5. KESIMPULAN ====================
    b.add_section_heading("5. Kesimpulan")
    b.add_body_paragraph(
        R(
            f"Penelitian ini menyajikan evaluasi lintas akuisisi yang terpadu dan terdokumentasi atas penyaringan "
            f"speckle domain linear serta morfologi biner (K1–K9) bersama pembanding Edge Otsu (C1) dan pascapemrosesan "
            f"berbasis luas (C2) pada empat pasangan citra banjir Demak 2024. Menjawab RQ1, kalibrasi ENL multi-ROI "
            f"blind pada enam petak air terbuka memastikan bahwa Median 5×5 dan Lee adaptif lokal 5×5 meningkatkan ENL "
            f"skala linear secara substansial ({_id_f(enl2_med_mult,1)}×–{_id_f(enl2_lee_mult,1)}× pada puncak banjir "
            f"Scene 2, dari {_id_f(enl_s2['raw']['mean'],2)} menjadi {_id_f(enl_s2['median_5x5']['mean'],2)} dan "
            f"{_id_f(enl_s2['local_adaptive_lee_5x5']['mean'],2)}) dengan ambang Global Otsu stabil dalam ±0,3 dB. "
            f"Pengujian kontur 20 m (BF1) se-ROI maupun di tiga koridor memberi dukungan bersyarat atas H1: Lee adaptif "
            f"lokal menyamai Median di inti banjir luas dan menjaga ketajaman batas lebih baik di saluran irigasi sempit "
            f"serta koridor Scene 3, sedangkan perluasan kernel ke 7×7 memicu pengaburan batas."
        ),
        rev_tag="Rev. #1, #5",
    )
    b.add_body_paragraph(
        R(
            "Menjawab RQ2, efek morfologi biner bergantung pada keseimbangan fase genangan: pada ketiga akuisisi fase "
            "banjir bimodal (Scene 1–3, proporsi air 24%–41%), Closing 3×3 konsisten meraih Recall dan F1 tertinggi "
            "(9/9 pasangan) dengan menutup lubang speckle internal (mengonfirmasi H2), sedangkan Opening 3×3 menggerus "
            "jalur sempit ≤20 m dan menurunkan Recall (mengonfirmasi H3). Sebaliknya, pada fase surut berproporsi air "
            "rendah (Scene 4, 16%), kelebihan positif semu Global Otsu membalik keunggulan ke Opening serta mengangkat "
            "Edge Otsu (C1) ke Boundary F1 tertinggi (0,6171). Jumlah komponen tunggal tidak memadai sebagai ukuran "
            "kualitas spasial tanpa LCR, pangsa bercak, dan BF1; pembanding C2 menyamai K6/K9 dalam F1 se-ROI dengan "
            "fragmentasi terendah, tetapi mengorbankan akurasi batas di saluran sempit karena menghapus kantong <0,50 ha."
        ),
        rev_tag="Rev. #6, #9",
    )
    b.add_body_paragraph(
        R(
            "Menjawab RQ3, pengujian lintas akuisisi mengungkap pelajaran metodologis utama: validasi tunggal berjeda "
            "7,2 hari melintasi jebolnya tanggul (Scene 1) menekan Recall dan membalik peringkat semu ke K3 mentah. "
            "Ketika dievaluasi pada puncak banjir pasca-jebol (Scene 2, −3,7 hari), orbit identik terhadap Landsat-9 "
            "(Scene 3, +1,8 hari), serta fase surut hari sama (Scene 4, +8 jam)—dan dikuatkan uji sensitivitas MNDWI "
            "maupun masker prabanjir—kombinasi berfilter Closing (K6, K9) dan pascaproses luas (C2) konsisten "
            "memberikan kompromi empiris terbaik antara tumpang-tindih piksel, ketajaman batas, dan keutuhan poligon. "
            "Studi lanjutan disarankan mengintegrasikan survei lapangan ruas koridor, fitur polarisasi ganda (VV+VH), "
            "serta analisis biaya galat sebelum adopsi operasional tanggap darurat."
        ),
        rev_tag="Rev. #2, #8",
    )

    # ==================== DAFTAR PUSTAKA (IEEE Sequential) ====================
    b.add_section_heading("Daftar Pustaka")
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

    clean_path = OUT_DIR / "01_Naskah_Revisi_Bersih_RESTI_SINTA2.docx"
    hl_path = OUT_DIR / "02_Naskah_Revisi_Highlighted_Tracked_RESTI_SINTA2.docx"

    print("Building Clean Indonesian SINTA 2 Manuscript (RESTI template)...", flush=True)
    audit_clean = build_manuscript_id(data, highlight_mode=False, out_path=clean_path)
    print(f"  Saved {clean_path.name} ({clean_path.stat().st_size} bytes)", flush=True)

    print("Building Highlighted / Tracked-Revision Indonesian SINTA 2 Manuscript...", flush=True)
    audit_hl = build_manuscript_id(data, highlight_mode=True, out_path=hl_path)
    print(f"  Saved {hl_path.name} ({hl_path.stat().st_size} bytes)", flush=True)

    assert audit_clean == audit_hl
    stats_path = OUT_DIR / "ref_audit_stats.json"
    stats_path.write_text(json.dumps(audit_clean, indent=2), encoding="utf-8")
    print("\n=== AUDIT INTEGRITAS REFERENSI (ID) ===")
    print(json.dumps(audit_clean, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
