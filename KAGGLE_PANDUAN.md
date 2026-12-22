# Panduan Menjalankan Proyek di Kaggle (GPU T4)

Untuk semua anggota Kelompok Rizqi. Tidak perlu laptop dengan GPU, cukup akun Kaggle.
Belum paham alur proyeknya? Baca dulu `ALUR_END_TO_END.md` (urutan kerja dari unduh dataset sampai dashboard).

## Isi di Kaggle (akun pemilik: `rizqimakarim`, semuanya **Private**)
| Nama | Jenis | Fungsi |
|---|---|---|
| `Case B: Multi-label Hate Speech Indonesian Twitter` | **Dataset** | 5 file input dengan nama aslinya (`re_dataset.csv`, `new_kamusalay.csv`, `abusive.csv`, `label_policy_v1.0.md`, `IDHSD_RIO_unbalanced_713_2017.txt`) dan folder `tbp_project` (kode, dokumen, lembar human review, **hasil run resmi** GPU T4) |
| `Case B: Multilabel Hate Speech Indonesian Twitter` | **Notebook 1: eksperimen** | Proses lengkap dari import library sampai output akhir dan jawaban P1–P15. Semua hasil dipaketkan ke `tbp_output.zip` |
| `Streamlit - Case B: Hate Speech Indonesian Twitter` | **Notebook 2: demo aplikasi** | Menjalankan API + Streamlit memakai **output notebook 1** (tanpa melatih ulang), lalu membuat link publik |

## Syarat akun
1. **Verifikasi nomor HP** (Kaggle → Settings → Phone verification). Tanpa ini GPU dan Internet tidak bisa dinyalakan.
2. Anggota tim lain: minta pemilik menambahkan Anda sebagai **collaborator** di dataset dan notebook (tombol *Share*).
   Dataset bersifat **private** karena data OOD (Alfina 2017) dilarang disebarkan publik.

## A. Notebook 1: eksperimen
Buka notebook `Case B: Multilabel Hate Speech Indonesian Twitter` → **Edit** (atau *Copy & Edit* bila Anda bukan pemilik).
1. Panel kanan → **Session options**: *Accelerator* = **GPU T4**, *Internet* = **On**.
2. Pastikan **Input** berisi dataset `Case B: Multi-label Hate Speech Indonesian Twitter`.
3. Di langkah **1.1 Pengaturan mode** pilih mode:

| Pilihan | Nilai | Artinya |
|---|---|---|
| `JALANKAN_ULANG` | `False` (bawaan) | Memakai hasil run resmi yang tersimpan di dataset. Sekitar 10 menit. Angkanya sama persis dengan laporan. |
| | `True` | Menjalankan seluruh eksperimen dari nol (data, LoRA, B0–B6, ablation, repeatability, OOD, red-team). Sekitar 80 menit. |

4. Jalankan **Run All** atau **Save Version → Save & Run All**. Bagian terakhir (11.2) membuat `tbp_output.zip` di tab *Output*.

## B. Notebook 2: demo aplikasi
Buka notebook `Streamlit - Case B: Hate Speech Indonesian Twitter` → **Edit**.
1. *Accelerator* = **GPU T4**, *Internet* = **On**.
2. **Input** berisi dua hal: dataset `Case B: Multi-label …` dan notebook `Case B: Multilabel …` (Add Input → tab
   *Notebooks*). Notebook 2 selalu memakai output versi terakhir notebook 1.
3. Langkah **1.1** berisi `DEMO_MENIT` (bawaan `60`): lama link demo tetap hidup bila dijalankan lewat *Save Version*.
4. **Run All** (interaktif): link muncul di baris `BUKA DEMO DI: https://xxxx.trycloudflare.com` dan hidup sampai **Stop**
   ditekan. **Save Version** (Batch): B0–B6 diuji otomatis, lalu link hidup selama `DEMO_MENIT` menit.

Link demo bisa dibuka dari HP atau laptop mana pun. Isinya 5 tab: **Klasifikasi** (B0–B6 berdampingan, lengkap dengan
metrik per versi dan jejak R, A, G: tweet contoh dan pedoman yang ditemukan beserta skor cosine, BM25, RRF, reranker,
konteks yang dikirim ke model, output mentah, verifier, serta waktu setiap tahap), **Hasil Eksperimen B0–B6** (semua
metrik kualitas dan biaya, latensi per query), **Analisis Lain**, **Laporan** (sub-tab Laporan dan Notebook), dan **Presentasi**
(18 slide dengan catatan pembicara). Matikan sesi setelah demo agar kuota
GPU tidak terbuang.

## C. Presentasi
- Buka versi notebook terakhir yang sudah *Complete*, lalu gulir dari atas ke bawah. Urutannya mengikuti proses kerja:
  pengaturan dan import library (1), data input (2), preprocessing (3), indexing dan retrieval (4), pemodelan (5),
  evaluasi utama (6), ablation (7), uji kestabilan/generalisasi/keamanan (8), analisis kesalahan (9), kesimpulan (10),
  dan output (11). Demo aplikasi dibuka dari notebook 2.
- Setiap langkah punya pola yang sama: penjelasan singkat, sel kode yang diawali komentar `# Tujuan:`, lalu
  **Interpretasi hasil**.
- Pertanyaan P1–P15 dijawab di langkahnya masing-masing (daftarnya ada di bagian atas notebook) dan dikumpulkan dalam
  satu tabel di **bagian 10**. Semua angka dihitung dari file hasil, tidak diketik manual.
- Kode asli setiap modul ada di sel `%%writefile` yang tersembunyi. Klik **Show code** untuk menunjukkannya. Baris pertama sel itu harus `%%writefile`, jadi komentar **Tujuan** ada tepat di bawahnya.

## Kuota dan waktu
- GPU gratis sekitar 30 jam per minggu per akun; satu sesi maksimal 12 jam.
- Notebook 1: mode hasil resmi sekitar 10 menit, mode jalankan ulang sekitar 80 menit.
- Notebook 2: sekitar 5 menit persiapan ditambah lama demo.

## Menjalankan di laptop (opsional)
- Dengan GPU NVIDIA: lihat `README.md` (`bash run_all.sh`, lalu `start_demo.bat`).
- **Tanpa GPU** pun aplikasi tetap jalan (lebih lambat, sekitar 30 detik per versi). Hasil eksperimen dan laporan tidak butuh GPU.

> Catatan: dataset bernama `Case B: Multi-label …` (menu **Datasets**), notebook bernama `Case B: Multilabel …` (menu **Code**).
> Kaggle tidak mengizinkan notebook dan dataset memakai alamat yang persis sama.
