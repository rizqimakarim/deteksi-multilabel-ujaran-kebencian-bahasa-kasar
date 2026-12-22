# Panduan Menjalankan Proyek di Kaggle (GPU T4)

Untuk semua anggota Kelompok Rizqi. Tidak perlu laptop dengan GPU, cukup akun Kaggle.
Belum paham alur proyeknya? Baca dulu `ALUR_END_TO_END.md` (urutan kerja dari unduh dataset sampai dashboard).

## Isi di Kaggle (akun pemilik: `rizqimakarim`, semuanya **Private**)
| Nama | Jenis | Fungsi |
|---|---|---|
| `Case B: Multi-label Hate Speech Indonesian Twitter` | **Dataset** | Kode, data mentah, pedoman label, lembar human review, dan **hasil run resmi** GPU T4 |
| `Case B: Multilabel Hate Speech Indonesian Twitter` | **Notebook** (satu-satunya) | Proses lengkap dari import library sampai output akhir, jawaban pertanyaan P1–P15, dan **demo Streamlit** dengan link publik |

## Syarat akun
1. **Verifikasi nomor HP** (Kaggle → Settings → Phone verification). Tanpa ini GPU dan Internet tidak bisa dinyalakan.
2. Anggota tim lain: minta pemilik menambahkan Anda sebagai **collaborator** di dataset dan notebook (tombol *Share*).
   Dataset bersifat **private** karena data OOD (Alfina 2017) dilarang disebarkan publik.

## A. Pengaturan notebook
Buka notebook `Case B: Multilabel Hate Speech Indonesian Twitter` → **Edit** (atau *Copy & Edit* bila Anda bukan pemilik).
1. Panel kanan → **Session options**: *Accelerator* = **GPU T4**, *Internet* = **On**.
2. Pastikan **Input** berisi dataset `Case B: Multi-label Hate Speech Indonesian Twitter`.
3. Di sel **Pengaturan** (langkah 0.1) ada dua pilihan:

| Pilihan | Nilai | Artinya |
|---|---|---|
| `JALANKAN_ULANG` | `False` (bawaan) | Memakai hasil run resmi yang tersimpan di dataset. Sekitar 10 menit. Angkanya sama persis dengan laporan. |
| | `True` | Menjalankan seluruh eksperimen dari nol (data, LoRA, B0–B6, ablation, repeatability, OOD, red-team). Sekitar 80 menit. |
| `DEMO_MENIT` | `60` (bawaan) | Lama link demo tetap hidup bila notebook dijalankan lewat *Save Version*. Isi `0` bila tidak perlu demo. |

## B. Menjalankan
- **Run All** (mode interaktif, browser tetap dibuka): semua bagian berjalan berurutan. Di bagian 15 muncul
  `BUKA DEMO DI: https://xxxx.trycloudflare.com`. Link hidup sampai tombol **Stop** ditekan.
- **Save Version → Save & Run All** (mode Batch, browser boleh ditutup): notebook berjalan di server Kaggle, menguji demo
  secara otomatis, lalu link hidup selama `DEMO_MENIT` menit dan sesi berhenti sendiri. Link tertera di log sesi tersebut.

Link demo bisa dibuka dari HP atau laptop mana pun. Isinya 4 tab: **Klasifikasi** (B0–B6 berdampingan),
**Hasil Eksperimen B0–B6**, **Analisis Lain**, dan **Laporan**. Matikan sesi setelah demo agar kuota GPU tidak terbuang.

## C. Presentasi
- Buka versi notebook terakhir yang sudah *Complete*, lalu gulir dari atas ke bawah. Urutannya mengikuti proses kerja:
  persiapan dan import library (bagian 0), data (1), kode sistem (2), LoRA (3), pencarian (4), dev (5), hasil test B0–B6 (6),
  ablation (7), uji ulang (8), data sumber lain (9), uji serangan (10), analisis kesalahan (11), API (12),
  jawaban semua pertanyaan (13), output (14), dan demo (15).
- Setiap langkah punya pola yang sama: teks **Tujuan** dan **Yang dikerjakan sel di bawah**, lalu sel kode yang diawali
  komentar `# Tujuan:`, lalu teks **Cara membaca output di atas**.
- Pertanyaan P1–P15 dijawab di langkahnya masing-masing (daftarnya ada di bagian atas notebook) dan dikumpulkan dalam
  satu tabel di **bagian 13**. Semua angka dihitung dari file hasil, tidak diketik manual.
- Kode asli setiap modul ada di sel `%%writefile` yang tersembunyi. Klik **Show code** untuk menunjukkannya. Baris pertama sel itu harus `%%writefile`, jadi komentar **Tujuan** ada tepat di bawahnya.

## Kuota dan waktu
- GPU gratis sekitar 30 jam per minggu per akun; satu sesi maksimal 12 jam.
- Mode hasil resmi: sekitar 10 menit ditambah lama demo. Mode jalankan ulang: sekitar 80 menit ditambah lama demo.

## Menjalankan di laptop (opsional)
- Dengan GPU NVIDIA: lihat `README.md` (`bash run_all.sh`, lalu `start_demo.bat`).
- **Tanpa GPU** pun aplikasi tetap jalan (lebih lambat, sekitar 30 detik per versi). Hasil eksperimen dan laporan tidak butuh GPU.

> Catatan: dataset bernama `Case B: Multi-label …` (menu **Datasets**), notebook bernama `Case B: Multilabel …` (menu **Code**).
> Kaggle tidak mengizinkan notebook dan dataset memakai alamat yang persis sama.
