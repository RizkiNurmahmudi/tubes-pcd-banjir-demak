# Audit Referensi & Checklist Pengumpulan — Tubes PCD Kelompok 6 (Revisi SINTA 2 Bahasa Indonesia)

**Tanggal:** 18 Desember 2026  
**Penulis:** Afriza Choirie Saputra (241524002), Muhamad Dino Dermawan (241524015), Rizki Nurmahmudi (241524027)  
**Template Jurnal Target SINTA 2 (Bahasa Indonesia):** *Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi)* — Terakreditasi SINTA 2, Bahasa Indonesia (abstrak bilingual), tata letak 2-kolom A4, sitasi IEEE.

---

## 1. Paket File Siap Unggah (`revision_sinta2_id_2026-12-18/`)

| No | Syarat Pengumpulan Dosen | File Hasil Revisi | Status |
|---|---|---|---|
| 1 | Naskah revisi bersih sesuai template jurnal SINTA 2 | `01_Naskah_Revisi_Bersih_RESTI_SINTA2.docx` | **Siap** (Bahasa Indonesia, 7 tabel full-width, **6 gambar 300 DPI termasuk panel citra satelit asli S1/S2**, 38 referensi IEEE, 0 highlight/tag — **file ini untuk Turnitin**) |
| 2 | Versi Highlighted / Tracked-Changes | `02_Naskah_Revisi_Highlighted_Tracked_RESTI_SINTA2.docx` | **Siap** (Sorotan kuning + kode biru `[Rev. #0]`–`[Rev. #12]` di seluruh bagian yang direvisi) |
| 3 | Tabel Response-to-Reviewers | `03_Tabel_Response_to_Reviewers_Kelompok6_ID.docx` | **Siap** (Tabel 4 kolom A4 Landscape dalam Bahasa Indonesia menjawab komentar `#0`–`#12` + syarat referensi/template) |
| 4 | Kesiapan cek Turnitin (plagiarisme ≤ 20%, AI ≤ 50%) | Diuji dosen pada `01_Naskah_Revisi_Bersih_RESTI_SINTA2.docx` | **Siap** (Prosa akademik Bahasa Indonesia asli berbasis angka eksperimen baru, tanpa salin-tempel) |
| 5 | Bukti reproduksibilitas satu eksekusi GEE (`#7`) | `data/runs/sinta2_2026-12-18/` (`full_results.json`, CSV, `run_log.txt`, `gee_thumbs/`, `figures_id/`) | **Diarsipkan** lengkap dari `scripts/run_sinta2_full_experiments.py` |

---

## 2. Daftar Gambar Citra Satelit & Grafik 300 DPI (`data/runs/sinta2_2026-12-18/figures_id/`)

1. **Gambar 1 (`gambar1_wilayah_dan_enl.png`):** Peta citra optik **Sentinel-2 RGB (23 Mar 2024)** dengan batas 3 koridor uji (`K-A` Pantura, `K-B` Tanggul Wulan, `K-C` Irigasi Utara) + 6 petak ENL blind (`E1–E6`), disandingkan grafik ENL multi-ROI.
2. **Gambar 2 (`gambar2_citra_satelit_sar_optik.png`):** **Panel 6 Citra Satelit Asli** pada grid `EPSG:32749` (10 m):
   - `(a)` Citra **Sentinel-1 VV mentah 15 Mar 2024** (pra-jebol tanggul)
   - `(b)` Citra **Sentinel-1 VV mentah 19 Mar 2024** (puncak banjir pasca-jebol 17 Mar)
   - `(c)` Citra **Sentinel-1 Median 5×5 (19 Mar)**
   - `(d)` Citra **Sentinel-1 Lee adaptif lokal 5×5 (19 Mar)**
   - `(e)` Citra **Sentinel-2 RGB alami (23 Mar)**
   - `(f)` Peta **Referensi Air MNDWI > 0 Sentinel-2 (23 Mar)**
3. **Gambar 3 (`gambar3_lintas_akuisisi_f1_bf1.png`):** Perbandingan F1 Piksel & Boundary F1 (20 m) lintas 4 akuisisi (`Scene 1–4`, `K1–K9 + C1 + C2`).
4. **Gambar 4 (`gambar4_tradeoff_f1_vs_cc.png`):** Grafik trade-off F1 vs $N_{CC,4}$ bebas tumpang-tindih label (menjawab `#12`).
5. **Gambar 5 (`gambar5_peta_galat_dan_histogram.png`):** 10 Peta galat spasial 3-warna (TP/FP/FN Scene 1 vs Scene 2) + 2 histogram bimodal VV & ambang Otsu (menjawab `#10`).
6. **Gambar 6 (`gambar6_uji_sensitivitas.png`):** Uji sensitivitas 3-panel (ambang MNDWI, masker prabanjir, dan ukuran kernel `3×3`/`5×5`/`7×7`).

---

## 3. Audit Kepatuhan Referensi (100% Terverifikasi CrossRef)

| Kriteria | Syarat Dosen | Capaian | Status |
|---|---|---|---|
| Total referensi | ≥ 30 | **38** | **LULUS** |
| Sumber primer (jurnal/prosiding) | ≥ 80% | **35 / 38 (92,1%)** | **LULUS** |
| Terbit 5 tahun terakhir (2022–2026) | ≥ 60% | **27 / 38 (71,1%)** | **LULUS** |
| Gaya sitasi & DOI | IEEE konsisten + DOI | **IEEE urut `[1]`–`[38]`, 35/35 primer ber-DOI** | **LULUS** |
| Kecocokan sitasi teks ↔ Daftar Pustaka | 100% | **38 dikutip = 38 terdaftar (0 tak dikutip, 0 hilang)** | **LULUS** |
| Keragaman jurnal | Tidak dominan 1 jurnal | **27 jurnal/prosiding berbeda (maks 5 di *Remote Sensing* = 13,2%)** | **LULUS** |

---

## 4. Perbaikan Bibliografi & Catatan Akses Full-Text (Hasil Audit Sejawat)

1. **Koreksi Metadata Bibliografi yang Sudah Diterapkan:**
   - **`[26]` Ruuhulhaq et al. (2025), *IJDDI* Vol. 5, No. 1:** Diperbaiki dari `pp. 223–245` menjadi **`pp. 24–46`** sesuai PDF resmi jurnal.
   - **`[31]` Cheng et al. (2021), *CVPR*:** Diperbaiki dari `pp. 15329–15337` menjadi **`pp. 15334–15342`** sesuai PDF resmi CVF Open Access.
   - **`[34]` Parhad et al., *Multimedia Tools and Applications* Vol. 83, No. 18, pp. 54615–54636:** Tahun terbit edisi volume diperbaiki dari `2023` menjadi **`2024`** (dan kapitalisasi `SAR` dirapikan).
   - **`[8]–[10]` (RDI Global, Sentinel Asia/BRIN, Kompas.com):** Duplikasi tahun (misalnya `Mar. 2024, 2024`) sudah diperbaiki menjadi format tanggal tunggal rapi (`Mar. 2024.` / `Mar. 17, 2024.`), dan **ketiga URL telah diverifikasi aktif (HTTP 200)** pada 18 Desember 2026.
   - **`[29]` Travert et al. (2026):** Spasi ganda pada judul telah dirapikan.
2. **Status Ketersediaan PDF Full-Text (35 Paper Akademik):**
   - **29 paper** tersedia terbuka penuh (MDPI, PLOS ONE, ScienceDirect OA, CVF, NHESS, BMVA, repositori DLR/TU Wien/PMC/Utah, & jurnal nasional terbuka).
   - **1 paper (`[5]` Tripathy & Malladi, 2022):** tersedia tautan berbagi penulis (ReadCube via GitHub resmi penulis).
   - **5 paper (`[14]` Novresiandi 2024, `[15]` Otsu 1979, `[19]` Xu 2006, `[34]` Parhad 2024, `[38]` Pekel 2016):** DOI valid dan merupakan rujukan inti/fondasi; full-text dapat diunduh tim melalui akses perpustakaan institusi (POLBAN/PNRI) atau salinan repositori (ResearchGate/Semantic Scholar) untuk disimpan dalam folder arsip PDF lokal sebelum submit jurnal.
