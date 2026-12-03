# Segmentasi Banjir Sentinel-1 SAR — Dashboard Dinamis GEE (K1–K9)

Antarmuka Streamlit dark-mode minimalis dan modular untuk menjalankan serta memvisualisasikan pipeline **Google Earth Engine (`gee-v6`)** pada studi kasus banjir **Kecamatan Karanganyar & Gajah, Kabupaten Demak** (Maret 2024).

---

## Fitur Utama

- **Integrasi Dinamis Google Earth Engine (`src/gee/pipeline.py`)**: Porting Python langsung dari skrip `gee-v6` untuk menghitung ENL, histogram & ambang Global Otsu, operasi morfologi $3\times3$, serta seluruh metrik **K1–K9** (`Precision`, `Recall`, `F1-Score`, `IoU`, `Luas Banjir km²`, dan `Connected Components`).
- **Peta Interaktif Leaflet / Folium (`src/ui/map_view.py`)**: Overlay tile langsung dari GEE dengan mode peta tunggal maupun **perbandingan berdampingan** (_side-by-side_).
- **Eksperimen Faktorial $3 \times 3$ (`K1–K9`)**: Pilihan interaktif _Speckle Filter_ (Tanpa Filter, Median $5\times5$, Refined Lee $5\times5$) dan _Operasi Morfologi_ (Tanpa Morfologi, Opening $3\times3$, Closing $3\times3$).
- **Analisis Thresholding & ENL**: Visualisasi distribusi backscatter VV (dB) dengan garis ambang Otsu dan perbandingan nilai ENL pada skala intensitas linear.

---

## Struktur Proyek

```text
pratubes/
├── app.py                        # Entrypoint utama & orkestrasi sesi GEE
├── requirements.txt              # Dependensi Python terukur
├── .streamlit/
│   └── config.toml               # Tema dark-mode minimalis
├── data/
│   └── experiment_results.json   # Data lokal baseline / fallback offline
├── src/
│   ├── config/
│   │   └── constants.py          # Konstanta ROI, parameter GEE-v6, & spesifikasi layer
│   ├── data/
│   │   └── repository.py         # Loader JSON, resolver K1–K9, & pembentuk DataFrame
│   ├── gee/
│   │   └── pipeline.py           # Porting Python 1:1 skrip gee-v6 (earthengine-api)
│   └── ui/
│       ├── styles.py             # Penyesuaian CSS minimalis
│       ├── sidebar.py            # Panel Konfigurasi, parameter GEE, & tombol Hitung
│       ├── kpi_header.py         # Header judul & 5 metrik KPI ringkas
│       ├── map_view.py           # Renderer peta Folium + tile GEE
│       └── tabs/
│           ├── tab_map.py        # Tab Peta (tunggal / berdampingan)
│           ├── tab_metrics.py    # Tab Metrik K1–K9 & grafik komparasi
│           ├── tab_thresholding.py # Tab Global Otsu & histogram VV (dB)
│           ├── tab_enl.py        # Tab ENL & reduksi speckle
│           └── tab_morphology.py # Tab Operasi Morfologi & konektivitas
└── tests/
    └── test_repository.py        # Unit test & Streamlit AppTest
```

---

## Cara Menjalankan

1. Instal dependensi:

   ```powershell
   pip install -r requirements.txt
   ```

2. Autentikasi Google Earth Engine (sekali saja untuk mode Live GEE):

   ```powershell
   earthengine authenticate
   ```

   Atau unggah file JSON **Service Account** langsung melalui menu **Koneksi Google Earth Engine** di sidebar.

3. Jalankan aplikasi Streamlit:

   ```powershell
   streamlit run app.py
   ```

4. Klik tombol **Hitung** di bagian bawah sidebar untuk mengeksekusi pipeline GEE secara dinamis (atau gunakan tampilan awal berbasis data lokal saat offline).

---

## Verifikasi / Pengujian

```powershell
python -m unittest discover -s tests -v
```
