"""Generator notebook 2 (demo aplikasi Streamlit di Kaggle).

Notebook ini tidak melatih atau mengevaluasi ulang. Inputnya dua:
  1. Dataset proyek: kode (tbp/, app_streamlit.py) dan laporan.
  2. Output notebook 1 (eksperimen): tbp_output.zip berisi results/, adapters/, data/processed/, dan logs/.
Urutan: pengaturan dan library, data input, ringkasan hasil yang dimuat, menjalankan aplikasi (API, Streamlit, link publik).
Setiap sel kode diawali komentar "# Tujuan:". Notebook ditulis tanpa emoji.
"""
from story_notebook import DEMO_JAGA, DEMO_LINK, DEMO_NYALAKAN, langkah, md

NOTEBOOK_EKSPERIMEN = "case-b-multilabel-hate-speech-indonesian-twitter"
URL_EKSPERIMEN = f"https://www.kaggle.com/code/rizqimakarim/{NOTEBOOK_EKSPERIMEN}"

PENGATURAN = r'''# Tujuan: menentukan lama demo. Hanya sel ini yang perlu diubah.
#
# DEMO_MENIT
#   Lama link demo tetap hidup bila notebook dijalankan lewat Save Version (mode Batch).
#   Isi 0 bila hanya ingin uji otomatis tanpa demo. Pada mode interaktif (Run All di editor),
#   demo hidup terus sampai tombol Stop ditekan.
DEMO_MENIT = 60

print("DEMO_MENIT =", DEMO_MENIT)
'''

PASANG_LIBRARY = r'''# Tujuan: memasang library model, pencarian, dan aplikasi web dengan versi yang dikunci (output disembunyikan).
!pip install -q transformers==5.23.0 peft==0.22.0 accelerate==1.16.0 sentence-transformers==6.3.0 rank-bm25==0.2.2 streamlit==1.67.0 altair==6.3.0 fastapi uvicorn
'''

IMPORT_LIBRARY = r'''# Tujuan: memuat library yang dipakai notebook, lalu mengecek GPU yang aktif.
import glob          # mencari file berdasarkan pola nama
import json          # membaca file JSON
import os            # mengelola folder dan path
import shutil        # menyalin folder
import subprocess    # menjalankan API dan Streamlit di latar belakang
import sys
import time
import zipfile       # membuka output notebook eksperimen

import pandas as pd
import torch
from IPython.display import display

print("Python :", sys.version.split()[0])
print("PyTorch:", torch.__version__)
print("GPU    :", torch.cuda.get_device_name(0) if torch.cuda.is_available()
      else "tidak terdeteksi (aktifkan Accelerator = GPU T4 di panel kanan)")
'''

PATH_INPUT = r'''# Tujuan: menemukan dua input di /kaggle/input: kode proyek (dataset) dan output notebook eksperimen.
NAMA_DATASET = "case-b-multi-label-hate-speech-indonesian-twitter"
NAMA_NOTEBOOK_EKSPERIMEN = "case-b-multilabel-hate-speech-indonesian-twitter"


def cari_kode_proyek():
    """Folder kode proyek di dataset (berisi tbp/ dan app_streamlit.py)."""
    hasil = [h for h in glob.glob("/kaggle/input/**/tbp/config.py", recursive=True) if NAMA_NOTEBOOK_EKSPERIMEN not in h]
    hasil.sort(key=lambda h: (NAMA_DATASET not in h, len(h)))
    if hasil:
        return os.path.dirname(os.path.dirname(hasil[0]))
    zips = glob.glob("/kaggle/input/**/tbp_project.zip", recursive=True)
    if zips:
        zipfile.ZipFile(zips[0]).extractall("/kaggle/tmp_extract")
        return "/kaggle/tmp_extract/tbp_project"
    raise FileNotFoundError("Kode proyek tidak ditemukan. Tambahkan dataset "
                            "'Case B: Multi-label Hate Speech Indonesian Twitter' lewat Add Input.")


def cari_output_eksperimen():
    """Output notebook eksperimen: file tbp_output.zip, atau foldernya bila Kaggle sudah mengekstraknya."""
    zips = [z for z in glob.glob("/kaggle/input/**/tbp_output.zip", recursive=True)]
    zips.sort(key=lambda h: (NAMA_NOTEBOOK_EKSPERIMEN not in h, len(h)))
    if zips:
        return "zip", zips[0]
    folder = [h for h in glob.glob("/kaggle/input/**/results/results.json", recursive=True) if NAMA_NOTEBOOK_EKSPERIMEN in h]
    folder.sort(key=len)
    if folder:
        return "folder", os.path.dirname(os.path.dirname(folder[0]))
    raise FileNotFoundError("Output notebook eksperimen tidak ditemukan. Tambahkan notebook "
                            "'Case B: Multilabel Hate Speech Indonesian Twitter' lewat Add Input > Notebooks.")


KODE = cari_kode_proyek()
JENIS_OUTPUT, OUTPUT = cari_output_eksperimen()
display(pd.DataFrame([
    {"Input": "Kode proyek dan laporan (dataset)", "Path": KODE},
    {"Input": "Output notebook eksperimen", "Path": OUTPUT + (" (zip)" if JENIS_OUTPUT == "zip" else " (folder)")},
]).set_index("Input"))
'''

SIAPKAN_KERJA = r'''# Tujuan: menyiapkan folder kerja: kode dari dataset, lalu hasil eksperimen (results, adapter LoRA, data olahan, log)
#         dari output notebook eksperimen. Hasil lama yang ikut di dataset diganti seluruhnya.
FOLDER_KERJA = "/kaggle/working/tbp_app"
FOLDER_HASIL = ["results", "adapters", "data/processed", "logs"]

shutil.rmtree(FOLDER_KERJA, ignore_errors=True)
shutil.copytree(KODE, FOLDER_KERJA)
os.chdir(FOLDER_KERJA)
sys.path.insert(0, FOLDER_KERJA)
for folder in FOLDER_HASIL:
    shutil.rmtree(folder, ignore_errors=True)
if JENIS_OUTPUT == "zip":
    zipfile.ZipFile(OUTPUT).extractall(FOLDER_KERJA)
else:
    for folder in FOLDER_HASIL:
        if os.path.exists(os.path.join(OUTPUT, folder)):
            shutil.copytree(os.path.join(OUTPUT, folder), folder)
os.makedirs("logs", exist_ok=True)

# File input dataset (nama asli) ditempatkan di folder yang dibaca kode. Kamus alay dipakai saat pencarian.
LOKASI_INPUT = {"re_dataset.csv": "data/raw", "new_kamusalay.csv": "data/raw", "abusive.csv": "data/raw",
                "label_policy_v1.0.md": "data/guidelines"}
for nama, tujuan in LOKASI_INPUT.items():
    if os.path.exists(os.path.join(tujuan, nama)):
        continue
    calon = sorted(glob.glob(f"/kaggle/input/**/{nama}", recursive=True), key=lambda h: (NAMA_DATASET not in h, len(h)))
    if calon:
        os.makedirs(tujuan, exist_ok=True)
        shutil.copy(calon[0], os.path.join(tujuan, nama))

wajib = ["results/results.json", "adapters/lora_b5/adapter_config.json", "data/processed/corpus_examples.jsonl",
         "data/processed/lexicon.json", "data/raw/new_kamusalay.csv", "data/raw/abusive.csv",
         "data/guidelines/label_policy_v1.0.md", "app_streamlit.py", "tbp/serve.py"]
display(pd.DataFrame([{"File": f, "Tersedia": "Ya" if os.path.exists(f) else "TIDAK"} for f in wajib]).set_index("File"))
if not all(os.path.exists(f) for f in wajib):
    raise FileNotFoundError("Ada file wajib yang tidak tersedia. Jalankan ulang notebook eksperimen, lalu perbarui input.")
print("Folder kerja:", os.getcwd())
'''

RINGKASAN = r'''# Tujuan: memastikan hasil yang dimuat benar, lalu menampilkan ringkasan B0 sampai B6 yang akan tampil di aplikasi.
hasil = json.load(open("results/results.json", encoding="utf-8"))
utama = hasil["main_test"]
manifest = json.load(open("results/runs/test_B5.manifest.json", encoding="utf-8"))
lingkungan = json.load(open("results/environment_kaggle.json", encoding="utf-8")) if os.path.exists(
    "results/environment_kaggle.json") else {}
print("Waktu run eksperimen:", manifest["time"], "(UTC)")
print("GPU run eksperimen  :", lingkungan.get("gpu", "-"))
print("Dasar B6 (dipilih di data dev):", hasil["dev_selection"]["B6_parent"])
tabel = pd.DataFrame([{"Versi": c, "Macro-F1": m["macro_f1"], "Exact match": m["exact_match"],
                       "Evidence support": m["evidence_support"], "Abstain luar cakupan": m["oos_abstain_recall"],
                       "Latensi rata-rata (ms)": round(m["cost"]["latency_mean_ms"]), "Latensi p95 (ms)": round(m["cost"]["latency_p95_ms"]),
                       "Panggilan LLM": m["cost"]["mean_llm_calls"]} for c, m in utama.items()]).set_index("Versi")
display(tabel.round(3))
print("Versi terbaik (macro-F1 test):", tabel["Macro-F1"].idxmax())
'''

JUDUL = f"""# Demo Aplikasi: Deteksi Multi-label Ujaran Kebencian dan Bahasa Kasar

**Kelompok Rizqi**

## Ringkasan

Notebook ini menjalankan aplikasi web sistem deteksi ujaran kebencian dan bahasa kasar pada tweet berbahasa Indonesia.
Aplikasi terdiri atas **API FastAPI** (model dan pencarian) dan **tampilan Streamlit**. Notebook ini tidak melatih atau
mengevaluasi ulang: semua hasil, adapter LoRA, dan data olahan diambil dari output
[notebook eksperimen]({URL_EKSPERIMEN}).

## Data input

| Input | Isi |
|---|---|
| Dataset *Case B: Multi-label Hate Speech Indonesian Twitter* | Kode proyek (`tbp/`, `app_streamlit.py`) dan laporan |
| Notebook *Case B: Multilabel Hate Speech Indonesian Twitter* | `tbp_output.zip`: hasil B0 sampai B6, adapter LoRA, data olahan, dan log |

## Isi aplikasi

| Tab | Isi |
|---|---|
| Klasifikasi | Satu tweet dinilai B0 sampai B6 sekaligus. Untuk setiap versi ditampilkan label, bukti, waktu setiap tahap, token, dan jejak R, A, G: tweet contoh dan potongan pedoman yang ditemukan beserta skor cosine, BM25, RRF, dan reranker; konteks yang dikirim ke model; output mentah; serta pemeriksaan verifier |
| Hasil Eksperimen B0-B6 | Semua metrik kualitas dan biaya per versi, latensi per query (tercepat dan terlambat), dan penjelasan setiap versi |
| Analisis Lain | F1 per label, signifikansi, ablation A1 sampai A7, uji ulang, data sumber lain, kesalahan, dan uji serangan |
| Laporan | Dua sub-tab: Laporan (sumber data dan laporan lengkap) dan Notebook (penjelasan kedua notebook per bagian, lama setiap tahap, dan isi notebook) |
| Presentasi | 18 slide untuk presentasi: latar belakang, tujuan, dataset, persiapan data, cara kerja dari awal sampai akhir, tujuh versi, evaluasi, hasil, ablasi, uji tambahan, kesalahan, demo, dan kesimpulan, lengkap dengan catatan pembicara |

## Alur notebook

| Bagian | Isi |
|---|---|
| 1. Pengaturan dan import library | Lama demo, instalasi, dan import |
| 2. Data input | Path kedua input dan folder kerja |
| 3. Hasil yang dimuat | Ringkasan hasil B0 sampai B6 dari notebook eksperimen |
| 4. Menjalankan aplikasi | API, Streamlit, link publik, dan uji otomatis |

## Cara menjalankan
1. Panel kanan: **Accelerator = GPU T4** dan **Internet = On**.
2. **Input**: dataset dan notebook eksperimen yang tercantum pada tabel Data input (Add Input, tab Datasets dan Notebooks).
3. Jalankan **Run All** (demo aktif sampai Stop ditekan) atau **Save Version** (demo aktif selama `DEMO_MENIT` menit).
   Link demo muncul di baris **BUKA DEMO DI** pada langkah 4.2.
"""


def build():
    c = [md(JUDUL)]
    c.append(md("## 1. Pengaturan dan Import Library\n\nBagian ini menentukan lama demo, memasang library, dan memuat library."))
    c += langkah("1.1 Pengaturan",
                 "`DEMO_MENIT` menentukan berapa lama link demo tetap hidup saat notebook dijalankan lewat *Save Version*.",
                 PENGATURAN, "Nilai yang aktif ditampilkan dalam satu baris.")
    c += langkah("1.2 Instalasi library",
                 "Library model (`transformers`, `peft`), pencarian (`sentence-transformers`, `rank-bm25`), dan aplikasi web "
                 "(`streamlit`, `altair`, `fastapi`, `uvicorn`) dipasang dengan versi yang sama seperti notebook eksperimen.",
                 PASANG_LIBRARY, hide_output=True)
    c += langkah("1.3 Import library",
                 "Memuat library standar Python, `pandas`, dan `torch`, lalu memeriksa GPU.",
                 IMPORT_LIBRARY,
                 "GPU yang diharapkan adalah **Tesla T4**. Tanpa GPU aplikasi tetap berjalan, tetapi setiap klasifikasi jauh "
                 "lebih lambat.")

    c.append(md("## 2. Data Input\n\nNotebook membaca dua input: kode proyek dari dataset dan hasil eksperimen dari output "
                "notebook eksperimen. Keduanya disatukan di folder kerja."))
    c += langkah("2.1 Path input",
                 "Sistem mencari kedua input di `/kaggle/input`. Bila salah satu tidak ada, notebook berhenti dengan pesan yang "
                 "menyebut input yang perlu ditambahkan.",
                 PATH_INPUT,
                 "Tabel menunjukkan lokasi kedua input. Output notebook eksperimen dapat berupa file zip atau folder yang sudah "
                 "diekstrak Kaggle; keduanya didukung.")
    c += langkah("2.2 Folder kerja",
                 "Kode disalin ke `/kaggle/working/tbp_app`, lalu folder hasil diganti dengan output notebook eksperimen "
                 "sehingga aplikasi selalu memakai hasil run terbaru.",
                 SIAPKAN_KERJA,
                 "Semua file wajib harus bernilai *Ya*: hasil eksperimen, adapter LoRA untuk B5 dan B6, corpus pencarian, "
                 "daftar kata penanda, serta kode aplikasi.")

    c.append(md("## 3. Hasil yang Dimuat\n\nSebelum aplikasi dinyalakan, hasil yang dimuat diperiksa terlebih dahulu."))
    c += langkah("3.1 Ringkasan hasil B0 sampai B6",
                 "Menampilkan waktu dan GPU run eksperimen, dasar B6, serta metrik utama setiap versi di data test.",
                 RINGKASAN,
                 "Angka pada tabel ini sama dengan angka di tab *Hasil Eksperimen* aplikasi. Label TERBAIK di aplikasi "
                 "mengikuti macro-F1 tertinggi pada tabel ini.")

    c.append(md("## 4. Menjalankan Aplikasi\n\nAPI dan Streamlit dijalankan di latar belakang, lalu dibuat link publik "
                "sementara agar aplikasi dapat dibuka dari perangkat lain."))
    c += langkah("4.1 Menyalakan API dan aplikasi",
                 "Menjalankan API (port 8000) dan Streamlit (port 8501). Klasifikasi pertama membutuhkan waktu tambahan "
                 "untuk memuat model; waktu ini dicatat terpisah sebagai *muat model* di tab Klasifikasi.",
                 DEMO_NYALAKAN,
                 "`API siap: True` dan `Streamlit siap: True` menandakan keduanya aktif. Bila bernilai False, periksa "
                 "`logs/serve_demo.log` atau `logs/streamlit.log`.")
    c += langkah("4.2 Link publik demo",
                 "Membuat tunnel sementara Cloudflare (tanpa akun) agar aplikasi dapat dibuka dari perangkat lain.",
                 DEMO_LINK,
                 "Baris **BUKA DEMO DI** berisi link aplikasi. Link berubah di setiap sesi dan mati ketika sesi berhenti.")
    c += langkah("4.3 Menjaga demo tetap aktif",
                 "Pada mode interaktif, sel berjalan sampai tombol Stop ditekan. Pada mode Batch, B0 sampai B6 diuji otomatis "
                 "dengan satu tweet, lalu demo tetap aktif selama `DEMO_MENIT` menit.",
                 DEMO_JAGA,
                 "`UJI OTOMATIS: OK` berarti API, aplikasi, dan link publik bekerja. Setiap baris uji menampilkan label, bukti, "
                 "dan waktu proses satu versi. Status dicetak setiap menit.")
    return c


if __name__ == "__main__":
    print(len(build()), "sel")
