# XianxiaUniverse — Data Warehouse & Business Intelligence

Proyek **Data Warehouse & Business Intelligence** untuk platform pembaca novel digital **XianxiaUniverse** (model **WuxiaWorld**), mengikuti arsitektur `XianxiaUniverse - Project Plan Data Warehouse.docx` dan memenuhi prasyarat `Petunjuk_Tugas_DWH_BI.docx`.

## Anggota Kelompok
- **Dzakanov Inshoofi** — `F1D02310110`
- **Wicaksono Hadidul Mannan** — `F1D02310095`
- **Rakasya Yoga Surya Pratama** — `F1D02310022`

## Struktur File Proyek
- **`XianxiaUniverse_DWH_BI.ipynb`** — Notebook pemrosesan data DWH berbasis **Pandas DataFrame** & SQLite yang dipisah ke dalam **22 tahap terstruktur** (45 cell lengkap dengan header markdown & komentar detail tiap langkah):
  - DDL **Star Schema** (`dim_readers` **SCD Type 2**, `dim_writers`, `dim_novels`, `dim_date`, `dim_rank_benefits`, `fact_readtime`, `fact_transactions`), **4 Data Mart Views**, dan **3 Metadata** (`meta_business`, `meta_technical`, `meta_process_log`).
  - **Extract -> Audit Data Sebelum Diproses -> Load Raw -> Pembersihan & Transformasi Pandas (SCD Type 2 & Point-in-Time Merge) -> Data Mart & Metadata -> Audit Sesudah Diproses (Perbandingan Sebelum vs Sesudah) -> Verifikasi** yang menghasilkan `xianxia_dwh.db`.
- **`streamlit_app.py`** — Dashboard BI interaktif (**Streamlit + Plotly**) yang murni menampilkan hasil akhir Data Warehouse yang sudah bersih (3 tab: **Rank & Jam Baca (SCD Type 2)**, **Transaksi & Benefit Rank**, dan **Performa Novel, Genre & Penulis**).
- **`.streamlit/config.toml`** — Konfigurasi tema Modern Clean BI untuk Streamlit.
- **`setup.bat`** — Script batch Windows untuk membuat `.venv`, menginstall `requirements.txt`, dan mengeksekusi notebook hingga `xianxia_dwh.db` terbentuk.
- **`run.bat`** — Script batch Windows untuk menjalankan dashboard BI Streamlit.
- **`.gitignore`** — Mengabaikan file yang tidak perlu masuk repositori (`.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `data_raw/`, `*.db`, log, file IDE/OS).
- **`requirements.txt`** — Daftar dependensi Python.

## Cara Menjalankan (Windows)
```bat
REM 1. Setup environment & bangun Data Warehouse (xianxia_dwh.db)
setup.bat

REM 2. Jalankan Dashboard BI Streamlit
run.bat
```
Atau langsung setup sekaligus jalankan dashboard:
```bat
setup.bat --run
```
