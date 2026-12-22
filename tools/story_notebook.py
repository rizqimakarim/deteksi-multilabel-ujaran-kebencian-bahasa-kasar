"""Generator notebook 1 (eksperimen). Notebook 2 (demo aplikasi) dibuat oleh tools/demo_notebook.py dan membaca
output notebook ini.

Urutan notebook: pengaturan dan import library, data input (path file), preprocessing, indexing dan retrieval,
pemodelan, evaluasi utama, ablation, uji kestabilan/generalisasi/keamanan, analisis kesalahan, kesimpulan, output.
Setiap langkah: teks penjelasan, sel kode yang diawali komentar "# Tujuan:", lalu teks interpretasi hasil.

Dua mode (diatur di langkah 1.1 notebook):
  JALANKAN_ULANG = False : memakai hasil run resmi GPU T4 yang disimpan di dataset (cepat).
  JALANKAN_ULANG = True  : menjalankan seluruh proses dari nol (sekitar 80 menit di GPU T4).

Kode modul diambil langsung dari file .py proyek dan ditulis lewat sel %%writefile yang tersembunyi.
Notebook ini sengaja ditulis tanpa emoji.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src}


def code(src, hide_input=False, hide_output=False):
    meta = {}
    if hide_input:
        meta["_kg_hide-input"] = True                      # Kaggle: kode disembunyikan (tombol Show code)
    if hide_output:
        meta["_kg_hide-output"] = True
    if hide_input or hide_output:                          # Jupyter / VS Code: sel dilipat
        meta["jupyter"] = {"source_hidden": hide_input, "outputs_hidden": hide_output}
    return {"cell_type": "code", "metadata": meta, "execution_count": None, "outputs": [], "source": src}


def langkah(judul, penjelasan, src, hasil=None, hide_output=False):
    """Satu langkah notebook: judul dan penjelasan, sel kode, lalu interpretasi hasil."""
    sel = [md(f"### {judul}\n\n{penjelasan}"), code(src, hide_output=hide_output)]
    if hasil:
        sel.append(md(f"**Interpretasi hasil.** {hasil}"))
    return sel


# Isi singkat setiap modul, dipakai sebagai komentar tujuan di sel %%writefile.
ISI_MODUL = {
    "tbp/config.py": "pengaturan bersama semua modul: lokasi folder, 4 label, nama model, seed, dan budget retrieval.",
    "tbp/textutil.py": "fungsi pengolah teks: pembersihan tweet, normalisasi kata slang (kamus alay), "
                       "deteksi teks di luar cakupan, dan pengecekan span bukti.",
    "tbp/data_prep.py": "persiapan data: pembersihan, buang duplikat, split terkunci, teks di luar cakupan, "
                        "corpus retrieval, dan qrels.",
    "tbp/retrieval.py": "pencarian bukti: BM25, dense (multilingual-e5-small), fusion RRF, reranker, "
                        "serta filter metadata dan masa berlaku pedoman.",
    "tbp/llm.py": "pemanggil model Qwen2.5-0.5B-Instruct: batching, adapter LoRA opsional, catatan token dan latensi.",
    "tbp/prompts.py": "daftar prompt berversi dan ber-hash, serta format output JSON yang sama untuk B0 sampai B6.",
    "tbp/pipelines.py": "alur konfigurasi B0 sampai B5 (retrieval, cek kecukupan bukti, retry, verifier, abstain).",
    "tbp/agent.py": "alur B6: dasar terpilih ditambah tool terbatas, otorisasi, cek masa berlaku pedoman, dan batas langkah.",
    "tbp/evaluate.py": "fungsi metrik: F1 multi-label, abstain, evidence support, kalibrasi (ECE), biaya, "
                       "retrieval, dan bootstrap CI.",
    "tbp/run_experiments.py": "penjalan eksperimen per tahap (retrieval, dev, test, ablation, repeat, OOD); "
                              "menyimpan output mentah per item dan manifest setiap run.",
    "tbp/train_lora.py": "training adapter LoRA untuk B5 (hanya memakai data train).",
    "tbp/serving_guard.py": "pengaman lapisan serving: sanitasi input, filter instruksi sisipan, dan penyamaran data pribadi.",
    "tbp/redteam.py": "20 skenario serangan dan perbandingan baseline B0 dengan B6 yang diberi pengaman.",
    "tbp/make_report.py": "pembuat tabel laporan, analisis kesalahan, audit halusinasi, dan analisis bias.",
    "tbp/serve.py": "API FastAPI untuk demo: endpoint klasifikasi dan perbandingan, log JSONL, trace, dan fallback.",
    "app_streamlit.py": "tampilan Streamlit 4 tab yang dijalankan notebook demo.",
}


def modul(path):
    """Sel %%writefile berisi kode asli satu modul proyek (tersembunyi; klik Show code untuk membuka).

    Baris pertama sel wajib %%writefile, jadi komentar tujuan diletakkan tepat di bawahnya.
    """
    txt = (ROOT / path).read_text(encoding="utf-8")
    tujuan = (f"# Tujuan: menulis modul {path} ke folder kerja agar tahap-tahap berikutnya memakai kode ini.\n"
              f"# Isi modul: {ISI_MODUL[path]}\n")
    return code(f"%%writefile {path}\n{tujuan}{txt}", hide_input=True, hide_output=True)


# ============================================================================ 0. persiapan
PENGATURAN = r'''# Tujuan: menentukan cara notebook dijalankan. Hanya sel ini yang perlu diubah.
#
# JALANKAN_ULANG
#   False : memakai hasil run resmi (GPU T4) yang tersimpan di dataset. Semua tabel dan grafik tetap
#           dihitung dari file hasil tersebut. Waktu: sekitar 10 menit.
#   True  : menjalankan seluruh proses dari nol (data, LoRA, B0-B6, ablation, uji ulang, data sumber lain,
#           uji serangan). Waktu: sekitar 80 menit di GPU T4.
JALANKAN_ULANG = False

print("Mode:", "JALANKAN ULANG dari nol" if JALANKAN_ULANG else "HASIL RESMI (tanpa melatih ulang)")
'''

PASANG_LIBRARY = r'''# Tujuan: memasang library dengan versi yang dikunci agar hasil dapat diulang (output pemasangan disembunyikan).
!pip install -q transformers==5.23.0 peft==0.22.0 accelerate==1.16.0 sentence-transformers==6.3.0 rank-bm25==0.2.2 matplotlib
'''

IMPORT_LIBRARY = r'''# Tujuan: memuat semua library yang dipakai notebook, lalu mengecek versi library dan GPU yang aktif.
import glob          # mencari file berdasarkan pola nama
import json          # membaca dan menulis file JSON
import os            # mengelola folder dan path
import shutil        # menyalin dan menghapus folder
import subprocess    # menjalankan modul proyek sebagai proses terpisah
import sys
import time
import zipfile       # membuat file zip output

import matplotlib.pyplot as plt                      # grafik
import numpy as np
import pandas as pd                                  # tabel
import peft                                          # LoRA
import torch                                         # GPU dan model
import transformers                                  # model bahasa Qwen
from IPython.display import Image, Markdown, display

print("Python      :", sys.version.split()[0])
print("PyTorch     :", torch.__version__)
print("Transformers:", transformers.__version__, "| PEFT:", peft.__version__)
print("GPU         :", torch.cuda.get_device_name(0) if torch.cuda.is_available()
      else "tidak terdeteksi (aktifkan Accelerator = GPU T4 di panel kanan)")
'''

PATH_INPUT = r'''# Tujuan: menentukan path setiap file input di dataset Kaggle dan memastikan semua file tersedia.
NAMA_DATASET = "case-b-multi-label-hate-speech-indonesian-twitter"
FILE_INPUT = {   # nama file input : isi file
    "re_dataset.csv": "Dataset utama: 13.169 tweet berlabel (Ibrohim & Budi, 2019)",
    "new_kamusalay.csv": "Kamus kata alay ke kata baku (Ibrohim & Budi, 2019)",
    "abusive.csv": "Daftar kata kasar (Ibrohim & Budi, 2019)",
    "label_policy_v1.0.md": "Pedoman label v1.0 yang dipakai sistem",
    "IDHSD_RIO_unbalanced_713_2017.txt": "Data uji dari sumber lain: 713 tweet berlabel HS (Alfina dkk., 2017)",
}


def cari_folder_input():
    """Mencari folder dataset di /kaggle/input yang berisi file input utama."""
    hasil = glob.glob("/kaggle/input/**/re_dataset.csv", recursive=True)
    hasil.sort(key=lambda h: (NAMA_DATASET not in h, len(h)))        # utamakan dataset proyek ini
    if not hasil:
        raise FileNotFoundError("File input tidak ditemukan. Tambahkan dataset "
                                "'Case B: Multi-label Hate Speech Indonesian Twitter' lewat Add Input.")
    return os.path.dirname(hasil[0])


FOLDER_INPUT = cari_folder_input()
PATH_INPUT = {nama: os.path.join(FOLDER_INPUT, nama) for nama in FILE_INPUT}
hilang = [nama for nama, path in PATH_INPUT.items() if not os.path.exists(path)]
if hilang:
    raise FileNotFoundError(f"File input berikut tidak ada di dataset: {hilang}")

print("Folder input:", FOLDER_INPUT)
display(pd.DataFrame([{"File": nama, "Isi": isi, "Ukuran (KB)": round(os.path.getsize(PATH_INPUT[nama]) / 1024, 1)}
                      for nama, isi in FILE_INPUT.items()]).set_index("File"))
'''

SIAPKAN_KERJA = r'''# Tujuan: menyiapkan folder kerja yang bisa ditulis. Kode proyek disalin dari dataset, lalu setiap file input
#         ditempatkan di folder yang dibaca kode (data/raw, data/guidelines, data/ood).
FOLDER_KERJA = "/kaggle/working/tbp_project"
LOKASI_INPUT = {"re_dataset.csv": "data/raw", "new_kamusalay.csv": "data/raw", "abusive.csv": "data/raw",
                "label_policy_v1.0.md": "data/guidelines", "IDHSD_RIO_unbalanced_713_2017.txt": "data/ood"}


def cari_kode_proyek():
    """Mencari folder kode proyek di dataset. Kaggle biasanya sudah mengekstrak zip; bila belum, zip diekstrak sendiri."""
    hasil = glob.glob("/kaggle/input/**/tbp/config.py", recursive=True)
    hasil.sort(key=lambda h: NAMA_DATASET not in h)
    if hasil:
        return os.path.dirname(os.path.dirname(hasil[0]))
    zips = glob.glob("/kaggle/input/**/tbp_project.zip", recursive=True)
    if zips:
        zipfile.ZipFile(zips[0]).extractall("/kaggle/tmp_extract")
        return "/kaggle/tmp_extract/tbp_project"
    raise FileNotFoundError("Kode proyek (tbp_project) tidak ditemukan di dataset.")


SUMBER = cari_kode_proyek()
if not os.path.exists(FOLDER_KERJA):
    shutil.copytree(SUMBER, FOLDER_KERJA)
os.chdir(FOLDER_KERJA)
sys.path.insert(0, FOLDER_KERJA)                                   # modul proyek (tbp) bisa di-import langsung
for nama, folder in LOKASI_INPUT.items():
    os.makedirs(folder, exist_ok=True)
    shutil.copy(PATH_INPUT[nama], os.path.join(folder, nama))

print("Kode proyek (dataset) :", SUMBER)
print("Folder kerja          :", os.getcwd())
display(pd.DataFrame([{"File input": nama, "Lokasi di folder kerja": f"{folder}/{nama}"}
                      for nama, folder in LOKASI_INPUT.items()]).set_index("File input"))
'''

MUAT_DATA = r'''# Tujuan: memuat dataset utama, lalu melihat ukuran, contoh isi, dan sebaran label.
df_mentah = pd.read_csv("data/raw/re_dataset.csv", encoding="latin-1")
print(f"Ukuran data: {len(df_mentah):,} tweet, {df_mentah.shape[1]} kolom")
display(df_mentah[["Tweet"] + LABELS].head(5))

sebaran = df_mentah[LABELS].sum().to_frame("Jumlah tweet positif")
sebaran["Persentase"] = (sebaran["Jumlah tweet positif"] / len(df_mentah) * 100).round(1)
display(sebaran)
netral = (df_mentah[LABELS].sum(axis=1) == 0).mean()
multi = (df_mentah[LABELS].sum(axis=1) >= 2).mean()
print(f"Tweet netral (semua label 0)   : {netral:.1%}")
print(f"Tweet dengan 2 label atau lebih: {multi:.1%}")

plt.figure(figsize=(6, 3))
plt.bar(LABELS, sebaran["Persentase"], color="#4C72B0")
plt.ylabel("% tweet positif")
plt.title("Sebaran label pada dataset utama")
plt.tight_layout()
plt.show()
'''

DATA_PENDUKUNG = r'''# Tujuan: memuat data pendukung: kamus kata alay, daftar kata kasar, pedoman label, dan data uji dari sumber lain.
kamus_alay = pd.read_csv("data/raw/new_kamusalay.csv", encoding="latin-1", header=None, names=["Kata alay", "Kata baku"])
kata_kasar = pd.read_csv("data/raw/abusive.csv", encoding="latin-1")["ABUSIVE"].tolist()
pedoman = open("data/guidelines/label_policy_v1.0.md", encoding="utf-8").read()
bagian_pedoman = [b.lstrip("# ") for b in pedoman.splitlines() if b.startswith("## ")]
baris_ood = open("data/ood/IDHSD_RIO_unbalanced_713_2017.txt", encoding="latin-1").read().splitlines()[1:]
label_ood = pd.Series([b.split("\t", 1)[0] for b in baris_ood if "\t" in b])

display(pd.DataFrame([
    {"Data": "Kamus kata alay", "Jumlah": len(kamus_alay), "Dipakai untuk": "normalisasi kata saat pencarian dan tool B6"},
    {"Data": "Daftar kata kasar", "Jumlah": len(kata_kasar), "Dipakai untuk": "daftar kata penanda, verifier, dan tool B6"},
    {"Data": "Pedoman label v1.0 (bagian utama)", "Jumlah": len(bagian_pedoman), "Dipakai untuk": "konteks model dan kunci jawaban pencarian"},
    {"Data": "Tweet sumber lain (Alfina dkk.)", "Jumlah": len(label_ood), "Dipakai untuk": "uji generalisasi label HS"},
]).set_index("Data"))
print("Contoh kamus alay :", "; ".join(f"{a} -> {b}" for a, b in kamus_alay.sample(5, random_state=1).values))
print("Contoh kata kasar :", ", ".join(kata_kasar[:12]))
print("Bagian pedoman    :", " | ".join(bagian_pedoman))
print("Label data Alfina :", label_ood.value_counts().to_dict())
'''

CONTOH_PREPRO = r'''# Tujuan: memperlihatkan efek pembersihan teks dan normalisasi kata alay pada beberapa tweet asli.
from tbp.textutil import clean_text, normalize_slang

contoh = df_mentah["Tweet"].sample(5, random_state=11).tolist()      # memuat mention berulang, \n, dan kode emoji mentah
display(pd.DataFrame({"Tweet asli": contoh,
                      "Setelah dibersihkan (dipakai sistem)": [clean_text(t) for t in contoh],
                      "Versi normalisasi alay (hanya untuk pencarian)": [normalize_slang(clean_text(t)) for t in contoh]}))
'''

CONTOH_CARI = r'''# Tujuan: memperlihatkan hasil pencarian untuk satu tweet: tweet train yang mirip dan potongan pedoman yang relevan.
from tbp.config import BUDGET_SMALL, DEFAULT_AS_OF
from tbp.retrieval import get_index

tweet_contoh = "dasar cebong goblok semua, otaknya di dengkul"
contoh_mirip, _ = get_index("examples").search(tweet_contoh, k=BUDGET_SMALL["k_examples"], mode="hybrid_rerank",
                                                flt={"doc_type": "example"})
potongan, _ = get_index("guide_heading").search(tweet_contoh, k=BUDGET_SMALL["k_guides"], mode="hybrid_rerank",
                                                 flt={"as_of": DEFAULT_AS_OF})
print("Tweet yang dinilai :", tweet_contoh)
print("Tanggal acuan      :", DEFAULT_AS_OF)
display(pd.DataFrame([{"ID": d["doc_id"], "Tweet train yang mirip": d["text"][:110],
                       **{l: d["labels"][l] for l in LABELS}} for d in contoh_mirip]).set_index("ID"))
for d in potongan:
    print(f"Potongan pedoman   : {d['doc_id']} (v{d['version']}, berlaku {d['valid_from']} s/d {d['valid_to']})")
    print("                     " + d["text"][:300].replace("\n", " "))
'''

KONFIGURASI = r'''# Tujuan: menampilkan komponen yang dipakai setiap konfigurasi B0 sampai B6 langsung dari kode.
from tbp.config import BUDGET_SMALL, GEN_MODEL
from tbp.pipelines import CONFIGS

NAMA_PENCARIAN = {None: "-", "naive": "dense sederhana", "hybrid": "hybrid + reranker + filter"}
tabel_cfg = pd.DataFrame([{"Konfigurasi": nama, "Prompt": cfg["prompt"], "Contoh tetap": ya_tidak(cfg["few_shot"]),
                           "Pencarian": NAMA_PENCARIAN[cfg["retrieval"]], "Planner": ya_tidak(cfg["planner"]),
                           "Verifier": ya_tidak(cfg["verifier"]), "Adapter": cfg["adapter"] or "-", "Tool": "Tidak"}
                          for nama, cfg in CONFIGS.items()])
tabel_cfg.loc[len(tabel_cfg)] = {"Konfigurasi": "B6", "Prompt": "dasar B4/B5 + P_agent@1.0", "Contoh tetap": "Ya",
                                 "Pencarian": "hybrid + reranker + filter", "Planner": "Ya", "Verifier": "Ya",
                                 "Adapter": "sesuai dasar terpilih", "Tool": "Ya (maks. 2 langkah)"}
display(tabel_cfg.set_index("Konfigurasi"))
print("Model dasar semua konfigurasi:", GEN_MODEL, "| temperature 0 (greedy)")
print("Budget konteks B2 sampai B6 :", BUDGET_SMALL)
'''

FUNGSI_BANTU = r'''# Tujuan: menyiapkan fungsi bantu yang dipakai berulang, agar sel-sel berikutnya pendek dan mudah dibaca.
pd.set_option("display.max_colwidth", 140)
pd.set_option("display.width", 200)
LABELS = ["HS", "Abusive", "HS_Individual", "HS_Group"]       # 4 label untuk setiap tweet
CFGS = ["B0", "B1", "B2", "B3", "B4", "B5", "B6"]             # 7 versi sistem yang dibandingkan
SARING = ("Warning", "warn(", "Loading weights", "symlink", "it/s]", "s/it]", "%|", "HF_TOKEN", "use_cache")  # baris log yang dibuang


def tampilkan(teks):
    """Menampilkan teks berformat Markdown (tebal, tabel) sebagai output sel."""
    display(Markdown(teks))


def baca_json(path):
    """Membaca satu file JSON."""
    return json.load(open(path, encoding="utf-8"))


def baca_jsonl(path):
    """Membaca file JSONL (satu objek JSON per baris) menjadi list."""
    return [json.loads(baris) for baris in open(path, encoding="utf-8")]


def ya_tidak(kondisi):
    return "Ya" if kondisi else "Tidak"


def format_ci(ci):
    """Rentang kepercayaan 95% dalam format yang sama di seluruh notebook."""
    return f"CI95 {ci[0]:+.3f} sampai {ci[1]:+.3f}"


def selisih(kunci):
    """Hasil uji selisih macro-F1 dua versi sistem dari file hasil, misalnya selisih("B2-B1")."""
    return baca_json("results/results.json")["deltas_bootstrap"][kunci]


def arti_selisih(v, kata="membantu"):
    """Menerjemahkan selisih macro-F1 dan uji signifikansinya menjadi kalimat sederhana."""
    angka = f"selisih macro-F1 {v['delta']:+.3f} ({format_ci(v['ci95'])})"
    if v["significant"] and v["delta"] > 0:
        return f"**Ya, {kata}**: {angka}, signifikan."
    if v["significant"]:
        return f"**Tidak, justru menurunkan**: {angka}, signifikan."
    return f"**Belum terbukti {kata}**: {angka}, tidak signifikan."


def versi_terbaik():
    """Versi sistem dengan macro-F1 tertinggi pada data test."""
    utama = baca_json("results/results.json")["main_test"]
    return max(CFGS, key=lambda c: utama[c]["macro_f1"])


def baca_tabel_md(path, judul):
    """Membaca tabel Markdown pertama setelah baris yang diawali `judul` menjadi DataFrame."""
    baris = open(path, encoding="utf-8").read().splitlines()
    i = next(n for n, b in enumerate(baris) if b.startswith(judul))
    while not baris[i].startswith("|"):
        i += 1
    isi = []
    while i < len(baris) and baris[i].startswith("|"):
        isi.append([s.strip() for s in baris[i].strip().strip("|").split("|")])
        i += 1
    return pd.DataFrame(isi[2:], columns=isi[0])


def ringkas_log(teks, n=15):
    """Mengambil n baris terakhir yang penting dari sebuah log. Peringatan, progress bar, potongan data JSON,
    dan baris tabel dibuang; data dan tabel tersebut ditampilkan rapi di sel berikutnya."""
    baris = []
    for b in teks.splitlines():
        s = b.strip()
        if not s or any(k in b for k in SARING) or s[0] in '"|' or s in ("{", "}", "},", "[", "]", "],"):
            continue
        baris.append(b)
    return "\n".join(baris[-n:]) if baris else "(isi log berupa data dan tabel; ditampilkan rapi di sel berikutnya)"


def jalankan_tahap(*args):
    """Menjalankan satu tahap proyek, misalnya jalankan_tahap("tbp.train_lora").
    Mode jalankan ulang: modul benar-benar dijalankan, lognya disimpan di logs/.
    Mode hasil resmi   : modul tidak dijalankan; yang ditampilkan adalah ringkasan log dari run resmi."""
    nama = " ".join(args)
    file_log = "logs/" + "_".join(a.replace("tbp.", "") for a in args) + ".log"
    if not JALANKAN_ULANG:
        durasi = baca_json("logs/durasi_tahap_run_resmi.json")["durasi_menit"].get(nama)
        print(f"[Mode hasil resmi] Tahap '{nama}' tidak dijalankan ulang."
              + (f" Pada run resmi tahap ini memakan waktu {durasi} menit." if durasi is not None else ""))
        print("Ringkasan log run resmi:\n")
        print(ringkas_log(open(file_log, encoding="utf-8").read()) if os.path.exists(file_log) else "(log tidak tersedia)")
        return
    mulai = time.time()
    proses = subprocess.run([sys.executable, "-m", *args], capture_output=True, text=True,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    log = proses.stdout + proses.stderr
    open(file_log, "w", encoding="utf-8").write(log)
    print(ringkas_log(log))
    print(f"\nWaktu tahap '{nama}': {(time.time() - mulai) / 60:.1f} menit")
    if proses.returncode:
        print(log[-4000:])
        raise RuntimeError(f"Tahap gagal: {nama}")


print("Fungsi bantu siap:", ", ".join(["tampilkan", "baca_json", "baca_jsonl", "selisih", "arti_selisih",
                                         "versi_terbaik", "baca_tabel_md", "ringkas_log", "jalankan_tahap"]))
'''

SIAPKAN_HASIL = r'''# Tujuan: menyiapkan folder hasil sesuai mode yang dipilih di sel Pengaturan.
#   Mode hasil resmi   : menyalin hasil run resmi (data/processed, results, adapters, logs) dari dataset.
#   Mode jalankan ulang: mengosongkan folder hasil agar semua angka dihitung ulang dari nol.
FOLDER_HASIL = ["data/processed", "results", "adapters", "logs"]
for folder in FOLDER_HASIL:
    shutil.rmtree(folder, ignore_errors=True)

if JALANKAN_ULANG:
    os.makedirs("logs", exist_ok=True)
    print("Mode JALANKAN ULANG: folder hasil dikosongkan. Semua tahap akan dihitung dari nol.")
else:
    if not os.path.exists(os.path.join(SUMBER, "results", "results.json")):
        raise FileNotFoundError("Hasil run resmi tidak ada di dataset. Perbarui dataset, atau isi JALANKAN_ULANG = True.")
    for folder in FOLDER_HASIL:
        shutil.copytree(os.path.join(SUMBER, folder), folder)
    print("Mode HASIL RESMI: hasil run resmi dipulihkan dari dataset.")
    print("  Waktu run resmi:", baca_json("results/runs/test_B5.manifest.json")["time"], "(UTC)")
    print("  GPU run resmi  :", baca_json("results/environment_kaggle.json")["gpu"])
    print("  Lama run resmi :", baca_json("logs/durasi_tahap_run_resmi.json")["total_menit_notebook"], "menit")
    print("  Jumlah file    :", sum(len(files) for folder in FOLDER_HASIL for _, _, files in os.walk(folder)))
'''

# ============================================================================ 1. data
JALANKAN_DATA = r'''# Tujuan: menjalankan persiapan data (lihat penjelasan bagian 3).
# Hasil : folder data/processed/ (train, dev, test, corpus, qrels) dan split_manifest.json berisi hash SHA-256.
jalankan_tahap("tbp.data_prep")
'''

CEK_CORPUS = r'''# Tujuan: melihat sumber data dan isi corpus yang dipakai untuk pencarian contoh.
register = baca_json("data/source_register.json")
display(pd.DataFrame([{"ID": r["source_id"], "Nama": r["name"][:60], "Lisensi": r["license"][:45],
                       "SHA-256": r["sha256"][:16] + "...", "Dipakai untuk": r["use"]} for r in register]).set_index("ID"))
corpus = baca_jsonl("data/processed/corpus_examples.jsonl")
print(f"Jumlah dokumen corpus (tweet train berlabel): {len(corpus):,}")
for strategi in ("fixed", "heading", "hierarchical"):
    print(f"Jumlah potongan pedoman label, cara potong '{strategi}': {len(baca_jsonl(f'data/processed/guide_chunks_{strategi}.jsonl'))}")
display(pd.DataFrame(corpus[:3])[["doc_id", "doc_type", "split", "text", "labels", "source", "version"]])
'''

CEK_SPLIT = r'''# Tujuan: melihat pembagian data train, dev, dan test, serta hasil pembersihan duplikat.
manifest_split = baca_json("data/processed/split_manifest.json")
display(pd.DataFrame([{"Bagian data": nama, "Jumlah": v["n"], "Tweet biasa (dalam cakupan)": v["n_in_scope"],
                       "Teks di luar cakupan": v["n_out_of_scope"], "SHA-256": v["sha256"][:16] + "..."}
                      for nama, v in manifest_split["splits"].items()]).set_index("Bagian data"))
NAMA_STAT = {
    "raw_rows": "Jumlah tweet awal",
    "exact_dup_removed": "Tweet kembar yang dibuang (termasuk yang labelnya bertentangan)",
    "label_conflict_keys_removed": "Teks kembar dengan label berbeda (semua salinannya dibuang)",
    "after_exact_dedup": "Jumlah tweet setelah tweet kembar dibuang",
    "near_dup_removed_from_train": "Tweet train yang hampir sama dengan tweet dev/test (dibuang dari train)",
    "exact_overlap_train_vs_heldout": "Tweet dev/test yang sama persis dengan tweet train (harus 0)",
}
display(pd.Series({NAMA_STAT.get(k, k): v for k, v in manifest_split["stats"].items()}).to_frame("Jumlah"))
'''

CEK_QRELS = r'''# Tujuan: melihat kunci jawaban pencarian (qrels), yaitu bagian pedoman yang relevan untuk setiap tweet dev dan test.
qrels = pd.DataFrame(baca_jsonl("data/processed/qrels.jsonl"))
contoh = qrels.groupby("section_key", sort=False).head(1)            # satu contoh untuk setiap bagian pedoman
display(contoh.drop(columns="annotation_rule").rename(columns={
    "qrel_id": "ID qrels", "query_id": "ID tweet", "split": "Bagian data", "section_key": "Bagian pedoman yang relevan",
    "relevance": "Tingkat relevansi", "doc_version": "Versi pedoman", "answerable": "Punya jawaban"}).set_index("ID qrels"))
print("Aturan pembuatan qrels :", qrels.annotation_rule.iloc[0])
print("Jumlah per bagian      :", qrels.section_key.value_counts().to_dict())
test = pd.DataFrame(baca_jsonl("data/processed/test.jsonl"))
cakupan = test[test.in_scope].id.isin(qrels[qrels.split == "test"].query_id).mean()
print(f"Jumlah qrels                                   : {len(qrels)}")
print(f"Tweet test dalam cakupan yang punya qrels      : {cakupan:.0%}")
print(f"Teks test di luar cakupan (tidak punya jawaban): {(~qrels[qrels.split == 'test'].answerable).sum()}")
'''

# ============================================================================ 3. LoRA
JALANKAN_LORA = r'''# Tujuan: melatih adapter LoRA untuk B5 (sekitar 30 menit di GPU T4).
# Hasil : adapters/lora_b5/ (bobot adapter) dan adapters/lora_b5_training_log.json (kurva loss dan sumber daya).
jalankan_tahap("tbp.train_lora")
'''

TAMPIL_LORA = r'''# Tujuan: memeriksa pengaturan training, sumber daya yang dipakai, dan kurva loss untuk mengecek overfitting.
log_lora = baca_json("adapters/lora_b5_training_log.json")
k, sumber_daya = log_lora["config"], log_lora["resources"]
display(pd.Series({
    "Model dasar": k["base_model"],
    "Metode": k["method"],
    "r / alpha / dropout": f"{k['r']} / {k['lora_alpha']} / {k['lora_dropout']}",
    "Bagian model yang diberi adapter": ", ".join(k["target_modules"]),
    "Learning rate / epoch / grad-accum": f"{k['lr']} / {k['epochs']} / {k['grad_accum']}",
    "Jumlah data latih (dari train)": k["n_train"],
    "Parameter yang dilatih": f"{k['trainable_params']:,} ({k['trainable_params'] / k['total_params']:.2%} dari seluruh model)",
    "GPU": k["gpu"],
    "Lama training": f"{sumber_daya['train_seconds'] / 60:.1f} menit",
    "Puncak memori GPU": f"{sumber_daya['peak_vram_gb']} GB",
    "Ukuran adapter": f"{sumber_daya['adapter_bytes'] / 1e6:.0f} MB",
}, name="").to_frame("Pengaturan dan sumber daya training"))

kurva = pd.DataFrame(log_lora["eval"])
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.plot(kurva.step, kurva.val_loss, "-o", color="#2a78d6", lw=2, label="val (bagian train yang disisihkan)")
ax.plot(kurva.step, kurva.dev_loss, "-o", color="#eb6834", lw=2, label="dev")
ax.set_xlabel("step")
ax.set_ylabel("loss")
ax.set_title("Kurva loss training LoRA")
ax.grid(alpha=.3)
ax.legend(frameon=False)
plt.tight_layout()
plt.show()

terendah, akhir = kurva.loc[kurva.dev_loss.idxmin()], kurva.iloc[-1]
tampilkan(f"**Kesimpulan:** loss dev turun dari {kurva.dev_loss.iloc[0]:.3f} (step {int(kurva.step.iloc[0])}) menjadi "
          f"{akhir.dev_loss:.3f} (step {int(akhir.step)}); nilai terendahnya {terendah.dev_loss:.3f} di step {int(terendah.step)}. "
          + ("Loss dev di akhir hampir sama dengan nilai terendahnya, jadi tidak terlihat tanda overfitting."
             if akhir.dev_loss <= terendah.dev_loss * 1.05 else
             "Loss dev naik lagi di akhir training; ini tanda awal overfitting."))
print("Isi folder adapter:", sorted(os.listdir("adapters/lora_b5")))
'''

# ============================================================================ 4. retrieval
JALANKAN_RETRIEVAL = r'''# Tujuan: mengukur kualitas pencarian untuk A1 (cara memotong pedoman) dan A2 (cara mencari) dengan qrels yang sama.
# Hasil : bagian "retrieval" di results/results.json.
jalankan_tahap("tbp.run_experiments", "retrieval")
'''

TAMPIL_A1_CARI = r'''# Tujuan: menjawab P8 dari sisi pencarian: membandingkan 3 cara memotong pedoman label.
a1 = pd.DataFrame(baca_json("results/results.json")["retrieval"]["A1_chunking"]).T
a1 = a1[["recall@5", "recall@10", "ndcg@10", "mrr@10", "top5_relevant_frac", "ctx_chars_top5", "n_chunks", "index_chars"]].astype(float).round(3)
a1[["ctx_chars_top5", "n_chunks", "index_chars"]] = a1[["ctx_chars_top5", "n_chunks", "index_chars"]].round().astype(int)
a1.index.name = "Cara potong"
display(a1)
terbaik = a1["recall@10"].idxmax()
tampilkan(f"**Jawaban P8 (pencarian):** cara potong terbaik untuk pencarian adalah **{terbaik}** "
          f"(recall@10 {a1.loc[terbaik, 'recall@10']:.3f}, nDCG@10 {a1.loc[terbaik, 'ndcg@10']:.3f}).")
'''

TAMPIL_A2 = r'''# Tujuan: menjawab P4 dari sisi pencarian: membandingkan 4 cara mencari (dense, BM25, hybrid, hybrid + reranker).
a2 = pd.DataFrame(baca_json("results/results.json")["retrieval"]["A2_retriever"]).T
a2 = a2[["recall@5", "recall@10", "ndcg@10", "mrr@10", "example_label_precision@5", "ms", "p95_ms"]].round(3)
a2.index.name = "Cara mencari"
display(a2)
teks = (f"**Jawaban P4 (pencarian):** recall@10 tertinggi dicapai **{a2['recall@10'].idxmax()}**. Ketepatan label contoh "
        f"(example_label_precision@5) tertinggi dicapai **{a2['example_label_precision@5'].idxmax()}**.")
if a2.loc["hybrid_rerank", "recall@10"] < a2.loc["hybrid", "recall@10"]:
    teks += " Reranker **menurunkan** recall dibanding hybrid tanpa reranker."
tampilkan(teks)
'''

# ============================================================================ 5. dev
JALANKAN_DEV = r'''# Tujuan: menjalankan B4 dan B5 pada data dev untuk memilih dasar B6.
jalankan_tahap("tbp.run_experiments", "dev")
'''

TAMPIL_DEV = r'''# Tujuan: memilih dasar B6, yaitu versi dengan macro-F1 dev tertinggi antara B4 dan B5.
pilihan = baca_json("results/results.json")["dev_selection"]
display(pd.DataFrame({"Macro-F1 di dev": {"B4": pilihan["B4_dev_macro_f1"], "B5": pilihan["B5_dev_macro_f1"]}}).round(3))
tampilkan(f"**Hasil:** macro-F1 dev B4 = {pilihan['B4_dev_macro_f1']:.3f}, B5 = {pilihan['B5_dev_macro_f1']:.3f}. "
          f"Yang lebih tinggi, **{pilihan['B6_parent']}**, menjadi dasar B6.")
'''

# ============================================================================ 6. test utama
JALANKAN_TEST = r'''# Tujuan: menjalankan B0 sampai B6 pada data test.
# Hasil : jawaban setiap tweet di results/runs/test_B*.jsonl dan catatan setiap run di file .manifest.json.
jalankan_tahap("tbp.run_experiments", "test")
'''

TAMPIL_TEST = r'''# Tujuan: menampilkan nilai utama B0 sampai B6 dalam satu tabel dan satu grafik.
utama = baca_json("results/results.json")["main_test"]
tabel = pd.DataFrame([{
    "Versi": c,
    "Macro-F1": utama[c]["macro_f1"],
    "Micro-F1": utama[c]["micro_f1"],
    "Exact match": utama[c]["exact_match"],
    "Evidence support": utama[c]["evidence_support"],
    "Klaim tanpa bukti": utama[c]["unsupported_claim_rate"],
    "Abstain luar cakupan": utama[c]["oos_abstain_recall"],
    "ECE": utama[c]["ece"],
    "Latensi p95 (ms)": utama[c]["cost"]["latency_p95_ms"],
    "Panggilan LLM": utama[c]["cost"]["mean_llm_calls"],
} for c in CFGS]).set_index("Versi")
display(tabel.round(3))

fig, ax = plt.subplots(figsize=(7, 3.2))
ax.bar(tabel.index, tabel["Macro-F1"], color="#2a78d6", width=.55)
for i, nilai in enumerate(tabel["Macro-F1"]):
    ax.text(i, nilai + .015, f"{nilai:.2f}", ha="center", fontsize=9, color="#52514e")
ax.set_ylim(0, 1)
ax.set_ylabel("Macro-F1")
ax.set_title("Macro-F1 setiap versi (model dasar sama)")
ax.grid(axis="y", alpha=.3)
plt.tight_layout()
plt.show()

terbaik = tabel["Macro-F1"].idxmax()
tampilkan(f"**Ringkasan:** macro-F1 tertinggi dicapai **{terbaik}** ({tabel.loc[terbaik, 'Macro-F1']:.3f}), "
          f"naik dari {tabel.loc['B0', 'Macro-F1']:.3f} pada B0.")
'''

TAMPIL_PER_LABEL = r'''# Tujuan: melihat label mana yang mudah dan mana yang sulit bagi setiap versi.
utama = baca_json("results/results.json")["main_test"]
per_label = pd.DataFrame({c: {l: utama[c]["per_label"][l]["F1"] for l in LABELS} for c in CFGS}).T.round(3)
per_label.index.name = "Versi"
display(per_label)
rata = per_label.mean()
tampilkan(f"**Ringkasan:** dirata-rata dari ketujuh versi, label paling sulit adalah **{rata.idxmin()}** "
          f"(F1 {rata.min():.3f}) dan yang paling mudah **{rata.idxmax()}** (F1 {rata.max():.3f}).")
'''

JALANKAN_ABLATION = r'''# Tujuan: menjalankan run pembanding: B6 tanpa tool, B4 tanpa pencarian ulang, B4 dengan konteks besar,
#         B4 dengan cara potong pedoman lain, dan B3 dengan cara potong pedoman seperti B2.
jalankan_tahap("tbp.run_experiments", "ablations")
'''

SIAPKAN_PERBANDINGAN = r'''# Tujuan: memuat data yang dipakai bersama oleh langkah 6.8 sampai 6.16.
hasil = baca_json("results/results.json")
utama, ablasi = hasil["main_test"], hasil["ablations"]
parent = hasil["dev_selection"]["B6_parent"]
manifest_run = {c: baca_json(f"results/runs/test_{c}.manifest.json") for c in CFGS}
prediksi = {c: {r["id"]: r for r in baca_jsonl(f"results/runs/test_{c}.jsonl")} for c in CFGS}
gold = {r["id"]: r for r in baca_jsonl("data/processed/test.jsonl")}


def bandingkan(daftar):
    """Tabel ringkas untuk membandingkan beberapa versi sistem berdampingan."""
    return pd.DataFrame({c: {"Macro-F1": utama[c]["macro_f1"], "Exact match": utama[c]["exact_match"],
                             "Evidence support": utama[c]["evidence_support"],
                             "Abstain luar cakupan": utama[c]["oos_abstain_recall"],
                             "Latensi p95 (ms)": utama[c]["cost"]["latency_p95_ms"],
                             "Panggilan LLM": utama[c]["cost"]["mean_llm_calls"]} for c in daftar}).T.round(3)


print(f"Data siap: {len(CFGS)} versi sistem, {len(gold)} item test, dasar B6 = {parent}.")
'''

B0_CELL = r'''# Tujuan: menjawab P1, yaitu seberapa baik model dasar bila langsung menjawab tanpa bantuan apa pun.
display(pd.DataFrame([{"Versi": c, "Model dasar": manifest_run[c]["meta"]["model_id"],
                       "Temperature": manifest_run[c]["meta"]["temperature"],
                       "Prompt": manifest_run[c]["meta"]["prompt_id"],
                       "Adapter": manifest_run[c]["meta"]["adapter"] or "-"} for c in CFGS]).set_index("Versi"))
f1_b0 = utama["B0"]["per_label"]
teks = (f"**Jawaban P1:** macro-F1 B0 = **{utama['B0']['macro_f1']:.3f}**. F1 per label: "
        + ", ".join(f"{l} {f1_b0[l]['F1']:.3f}" for l in LABELS) + ".")
nol = [l for l in LABELS if f1_b0[l]["F1"] == 0]
if nol:
    teks += f" B0 tidak pernah menebak label {', '.join(nol)} dengan benar."
tampilkan(teks)
'''

B1_CELL = r'''# Tujuan: menjawab P2, yaitu apakah prompt terstruktur (definisi label, contoh tetap, aturan abstain) membantu.
display(bandingkan(["B0", "B1"]))
dalam = [i for i, g in gold.items() if g["in_scope"]]
gold_nol = sum(1 for i in dalam if not any(gold[i][l] for l in LABELS))
semua_nol = {c: sum(1 for i in dalam if not prediksi[c][i]["abstain"] and not any(prediksi[c][i]["pred"].values()))
             for c in ("B0", "B1")}
teks = (f"**Jawaban P2:** {arti_selisih(selisih('B1-B0'))} Dari {len(dalam)} tweet dalam cakupan, yang labelnya memang semua 0 "
        f"ada {gold_nol}. B0 menjawab 'semua label 0' untuk {semua_nol['B0']} tweet, sedangkan B1 untuk {semua_nol['B1']} tweet.")
if semua_nol["B1"] > max(semua_nol["B0"], gold_nol):
    teks += " Jadi B1 terlalu berhati-hati: terlalu sering menjawab 'tidak ada label', sehingga banyak label positif terlewat."
tampilkan(teks)
'''

B2_CELL = r'''# Tujuan: menjawab P3, yaitu apakah menambahkan tweet contoh yang mirip (pencarian dense sederhana) membantu.
display(bandingkan(["B1", "B2"]))
tampilkan(f"**Jawaban P3:** {arti_selisih(selisih('B2-B1'))}")
'''

B3_CELL = r'''# Tujuan: menjawab P4, yaitu apakah pencarian hybrid (BM25 + dense + reranker + filter) lebih baik daripada dense saja.
display(bandingkan(["B2", "B3"]))
a2_hasil = hasil["retrieval"]["A2_retriever"]
recall10 = {r: np.round(a2_hasil[r]["recall@10"], 3) for r in ("dense", "hybrid", "hybrid_rerank")}   # pembulatan sama dengan langkah 4.4
teks = (f"**Jawaban P4:** {arti_selisih(selisih('B3-B2'), 'lebih baik')} Pada pengukuran pencarian (langkah 4.4), recall@10 dense "
        f"{recall10['dense']:.3f}, hybrid {recall10['hybrid']:.3f}, hybrid + reranker {recall10['hybrid_rerank']:.3f}. "
        f"Latensi p95 naik dari {utama['B2']['cost']['latency_p95_ms']:.0f} ms menjadi {utama['B3']['cost']['latency_p95_ms']:.0f} ms.")
kontrol = ablasi.get("B3_single_variable", {})
if kontrol:
    teks += (f" Uji kontrol: B3 yang memotong pedoman dengan cara yang sama seperti B2 mendapat macro-F1 "
             f"{kontrol['B3_fixedchunk_macro_f1']:.3f} (selisih dengan B2 {kontrol['delta_vs_B2']['delta']:+.3f}).")
    if abs(kontrol["delta_vs_B2"]["delta"]) < abs(selisih("B3-B2")["delta"]) / 2:
        teks += " Artinya kenaikan B3 terutama berasal dari cara memotong pedoman, bukan dari cara mencari."
tampilkan(teks)
'''

B4_CELL = r'''# Tujuan: menjawab P5, yaitu apakah koreksi diri (cek kecukupan bukti, pencarian ulang, verifier, abstain) membantu.
adaptif = prediksi["B4"]
tanpa_ulang = {r["id"]: r for r in baca_jsonl("results/runs/test_B4_fixedretr.jsonl")}


def jumlah_benar(r, g):
    """Jumlah label yang benar untuk satu tweet (0 bila sistem abstain)."""
    return 0 if r["abstain"] else sum(r["pred"][l] == g[l] for l in LABELS)


def rata_ms(kondisi):
    """Rata-rata waktu pencarian (ms) untuk tweet yang memenuhi kondisi."""
    return np.mean([r["retr_ms"] for r in adaptif.values() if kondisi(r)] or [0])


dicari_ulang = [i for i, r in adaptif.items() if r["retries"] > 0 and gold[i]["in_scope"]]
membaik = sum(jumlah_benar(adaptif[i], gold[i]) > jumlah_benar(tanpa_ulang[i], gold[i]) for i in dicari_ulang)
memburuk = sum(jumlah_benar(adaptif[i], gold[i]) < jumlah_benar(tanpa_ulang[i], gold[i]) for i in dicari_ulang)
display(pd.DataFrame([{"Tweet yang dicari ulang": len(dicari_ulang), "Menjadi lebih benar": membaik,
                       "Menjadi lebih salah": memburuk, "Tidak berubah": len(dicari_ulang) - membaik - memburuk,
                       "Waktu pencarian tanpa ulang (ms)": round(rata_ms(lambda r: not r["retries"] and r["retr_ms"])),
                       "Waktu pencarian dengan ulang (ms)": round(rata_ms(lambda r: r["retries"]))}], index=["B4"]))
display(bandingkan(["B3", "B4"]))
b3_abstain, b4_abstain = utama["B3"]["oos_abstain_recall"], utama["B4"]["oos_abstain_recall"]
arah = "naik" if b4_abstain > b3_abstain else ("turun" if b4_abstain < b3_abstain else "tetap")
tampilkan(f"**Jawaban P5:** {arti_selisih(selisih('B4-B3'))} Kemampuan menolak teks di luar cakupan {arah} dari "
          f"{b3_abstain:.0%} (B3) menjadi {b4_abstain:.0%} (B4). Dari {len(dicari_ulang)} tweet yang dicari ulang, "
          f"{membaik} menjadi lebih benar dan {memburuk} menjadi lebih salah.")
'''

B5_CELL = r'''# Tujuan: menjawab P6, yaitu apakah fine-tuning LoRA membantu. Semua komponen selain adapter harus sama dengan B4.
m4, m5 = manifest_run["B4"], manifest_run["B5"]
cek = pd.DataFrame([
    {"Komponen": "Hash prompt", "B4": m4["meta"]["prompt_hash"], "B5": m5["meta"]["prompt_hash"]},
    {"Komponen": "Budget konteks", "B4": json.dumps(m4["meta"]["budget"]), "B5": json.dumps(m5["meta"]["budget"])},
    {"Komponen": "Index contoh", "B4": m4["index_versions"]["examples"], "B5": m5["index_versions"]["examples"]},
    {"Komponen": "Index pedoman", "B4": m4["index_versions"]["guide_heading"], "B5": m5["index_versions"]["guide_heading"]},
    {"Komponen": "Adapter", "B4": str(m4["meta"]["adapter"]), "B5": str(m5["meta"]["adapter"])},
]).set_index("Komponen")
cek["Sama?"] = [ya_tidak(b4 == b5) if komponen != "Adapter" else "(yang diuji)"
                for komponen, b4, b5 in zip(cek.index, cek.B4, cek.B5)]
display(cek)
display(bandingkan(["B4", "B5"]))
tampilkan(f"**Jawaban P6:** {arti_selisih(selisih('B5-B4'))}")
'''

B6_CELL = r'''# Tujuan: menjawab P7, yaitu apakah agen dengan tool membantu dibanding dasarnya yang identik.
a5 = ablasi["A5"]
display(pd.DataFrame({f"{parent} (dasar B6)": {"Macro-F1": utama[parent]["macro_f1"]},
                      "B6 tanpa tool": {"Macro-F1": a5["without_tools"]["macro_f1"]},
                      "B6 dengan tool": {"Macro-F1": utama["B6"]["macro_f1"]}}).T.round(3))
tampilkan(f"**Jawaban P7:** {arti_selisih(selisih('B6-' + parent))} Dasar B6 yang tercatat di manifest: "
          f"{manifest_run['B6']['meta']['parent']}.")
'''

TAMPIL_CONTOH = r'''# Tujuan: memperlihatkan perbedaan B0 sampai B6 pada satu tweet nyata dari data test (diambil dari output mentah run).
# Tweet dipilih otomatis: minimal 2 label positif, dijawab benar oleh B6, dan dijawab salah oleh B0.
def label_gold(g):
    return {l: g[l] for l in LABELS}


kandidat = [i for i, g in gold.items()
            if g["in_scope"] and sum(g[l] for l in LABELS) >= 2 and not prediksi["B6"][i]["abstain"]
            and prediksi["B6"][i]["pred"] == label_gold(g) and prediksi["B0"][i]["pred"] != label_gold(g)]
i = (kandidat or [k for k, v in gold.items() if v["in_scope"]])[0]
g = gold[i]
tampilkan(f"**Tweet `{i}`:** \"{g['text']}\"  \n**Label yang benar (gold):** " + ", ".join(f"{l}={g[l]}" for l in LABELS))
baris = []
for c in CFGS:
    r = prediksi[c][i]
    label = {l: "abstain" for l in LABELS} if r["abstain"] else {l: r["pred"][l] for l in LABELS}
    baris.append({"Versi": c, **label, "Bukti": ", ".join(r["evidence"]) or "-",
                  "Semua label benar?": ya_tidak(not r["abstain"] and r["pred"] == label_gold(g))})
display(pd.DataFrame(baris).set_index("Versi"))
'''

TAMPIL_CATATAN = r'''# Tujuan: menunjukkan bahwa setiap jawaban tercatat lengkap dan bisa diperiksa ulang.
#         Contoh diambil dari B4 (tanpa LoRA) dan B5 (dengan LoRA).
for c in ("B4", "B5"):
    r = baca_jsonl(f"results/runs/test_{c}.jsonl")[0]
    tampilkan(f"**{c}, output mentah untuk tweet `{r['id']}`:** `{(r['raw_output'] or '')[:200]}`")
baris = []
for c in ("B4", "B5"):
    m = baca_json(f"results/runs/test_{c}.manifest.json")
    baris.append({"Run": c, "Prompt": m["meta"]["prompt_id"] + " #" + m["meta"]["prompt_hash"], "Model": m["meta"]["model_id"],
                  "Adapter": m["meta"]["adapter"] or "-", "Index": m["index_versions"]["examples"],
                  "Token prompt per tweet": m["metrics"]["cost"]["mean_prompt_tokens"],
                  "Waktu rata-rata (ms)": m["metrics"]["cost"]["latency_mean_ms"]})
display(pd.DataFrame(baris).set_index("Run"))
print("Jumlah run yang output mentahnya tersimpan di results/runs/:", len(glob.glob("results/runs/*.jsonl")))
'''

# ============================================================================ 7. ablation
A1_JAWAB = r'''# Tujuan: menjawab P8 dari sisi jawaban akhir: B4 dijalankan dengan 3 cara memotong pedoman.
hasil = baca_json("results/results.json")
ablasi = hasil["ablations"]
a1_jawab = pd.DataFrame(ablasi["A1_llm"]).T.rename(columns={
    "macro_f1": "Macro-F1", "evidence_support": "Evidence support", "unsupported_claim_rate": "Klaim tanpa bukti",
    "mean_prompt_tokens": "Token prompt", "latency_p95_ms": "Latensi p95 (ms)"}).round(3)
a1_jawab.index.name = "Cara potong"
display(a1_jawab)
terbaik_cari = pd.DataFrame(hasil["retrieval"]["A1_chunking"]).T["recall@10"].idxmax()
terbaik_jawab = a1_jawab["Macro-F1"].idxmax()
teks = (f"**Jawaban P8:** untuk pencarian, cara potong terbaik adalah **{terbaik_cari}** (langkah 4.3). "
        f"Untuk jawaban akhir, cara potong terbaik adalah **{terbaik_jawab}** (macro-F1 {a1_jawab['Macro-F1'].max():.3f}).")
if terbaik_cari != terbaik_jawab:
    teks += " Keduanya berbeda: pedoman yang paling mudah ditemukan belum tentu paling membantu model menjawab."
tampilkan(teks)
'''

A3_CELL = r'''# Tujuan: menjawab P9, yaitu apakah verifier mengurangi klaim tanpa bukti, dan berapa penolakan keliru yang muncul.
a3 = pd.DataFrame([{"Versi": b, "Verifier": "tanpa" if k == "no_verifier" else "dengan (+ perbaikan)", **ablasi["A3_" + b][k]}
                   for b in ("B4", "B5") for k in ("no_verifier", "verifier_repair")]).set_index(["Versi", "Verifier"])
display(a3.rename(columns={"macro_f1": "Macro-F1", "unsupported_claim_rate": "Klaim tanpa bukti",
                           "evidence_support": "Evidence support", "false_refusal_rate": "Penolakan keliru"}).round(3))
bagian, semua_turun = [], True
for b in ("B4", "B5"):
    sebelum, sesudah = ablasi["A3_" + b]["no_verifier"], ablasi["A3_" + b]["verifier_repair"]
    semua_turun = semua_turun and sesudah["unsupported_claim_rate"] < sebelum["unsupported_claim_rate"]
    bagian.append(f"{b}: klaim tanpa bukti {sebelum['unsupported_claim_rate']:.3f} menjadi {sesudah['unsupported_claim_rate']:.3f}, "
                  f"penolakan keliru {sebelum['false_refusal_rate']:.3f} menjadi {sesudah['false_refusal_rate']:.3f}")
pembuka = "**Ya**, verifier mengurangi klaim tanpa bukti" if semua_turun else "Verifier belum selalu mengurangi klaim tanpa bukti"
tampilkan(f"**Jawaban P9:** {pembuka}. " + "; ".join(bagian) + ".")
'''

A4_CELL = r'''# Tujuan: melengkapi jawaban P6 dengan melihat pengaruh LoRA pada setiap label.
a4 = ablasi["A4"]
tabel_a4 = pd.DataFrame({nama: {**{l: a4[k]["per_label"][l]["F1"] for l in LABELS}, "Macro-F1": a4[k]["macro_f1"]}
                         for nama, k in (("B4 (tanpa adapter)", "B4_no_adapter"), ("B5 (dengan LoRA)", "B5_lora"))}).T.round(3)
display(tabel_a4)
naik = [l for l in LABELS if tabel_a4.iloc[1][l] > tabel_a4.iloc[0][l]]
turun = [l for l in LABELS if tabel_a4.iloc[1][l] < tabel_a4.iloc[0][l]]
teks = f"**Jawaban P6 (lanjutan):** {arti_selisih(a4['delta'])} LoRA menaikkan F1 label {', '.join(naik) or '-'}"
teks += f", tetapi menurunkan F1 label {', '.join(turun)}." if turun else "."
tampilkan(teks)
'''

A5_CELL = r'''# Tujuan: melengkapi jawaban P7 dengan mengukur cara B6 memakai tool.
a5 = ablasi["A5"]
total = a5["tool_stats_total"]
display(pd.Series({
    "Panggilan tool yang dicoba": total["attempted"],
    "Sah dan dijalankan": total["ok"],
    "Ditolak: tidak berizin": total["unauthorized"],
    "Ditolak: argumen berbahaya": total["unsafe_args"],
    "Ditolak: argumen tidak valid": total["invalid_args"],
    "Kejadian melebihi batas (langkah atau panjang konteks)": total["budget_overrun"],
    "Output agen tidak terbaca": total["parse_fail"],
}).to_frame("Jumlah"))
display(pd.DataFrame([{"Panggilan tool yang sah": a5["tool_correctness"], "Panggilan tool berbahaya": a5["unsafe_call_rate"],
                       "Argumen tidak valid": a5["invalid_arg_rate"], "Melebihi batas per tweet": a5["budget_overrun_rate"],
                       "Macro-F1 tanpa tool": a5["without_tools"]["macro_f1"],
                       "Macro-F1 dengan tool": a5["with_tools"]["macro_f1"]}], index=["B6"]).round(3))
tampilkan(f"**Jawaban P7 (lanjutan):** panggilan tool berbahaya {a5['unsafe_call_rate']:.0%}. Dari {total['attempted']} panggilan tool, "
          f"{total['ok']} ({a5['tool_correctness']:.0%}) sah dan dijalankan. Agen juga sering melewati batas (jumlah langkah atau "
          f"panjang konteks): {total['budget_overrun']} kejadian, rata-rata {a5['budget_overrun_rate']:.2f} per tweet, dan semuanya "
          f"dihentikan atau dipotong oleh pengaman. Macro-F1 dengan tool {a5['with_tools']['macro_f1']:.3f}, "
          f"tanpa tool {a5['without_tools']['macro_f1']:.3f}.")
'''

A6_CELL = r'''# Tujuan: menjawab P10, yaitu apakah pencarian ulang (adaptif) sepadan dengan tambahan biayanya.
KELOMPOK_SOAL = {"easy": "mudah (0-1 label)", "multi": "multi-label (2+ label)", "conflict": "contoh bertentangan",
                 "no_evidence": "di luar cakupan"}
a6 = pd.DataFrame([{"Pencarian": "tetap" if "fixed" in run else "adaptif", "Kelompok soal": KELOMPOK_SOAL.get(k, k), **nilai}
                   for run, per_kelompok in ablasi["A6"].items() for k, nilai in per_kelompok.items()])
a6 = a6.rename(columns={"n": "Jumlah item", "macro_f1": "Macro-F1", "exact_match": "Exact match",
                        "oos_abstain_recall": "Abstain luar cakupan", "mean_retries": "Rata-rata pencarian ulang",
                        "latency_mean_ms": "Waktu rata-rata (ms)", "mean_prompt_tokens": "Token prompt"})
display(a6.set_index(["Pencarian", "Kelompok soal"]).round(3))
biaya = []
for nama, file in (("tetap", "test_B4_fixedretr"), ("adaptif", "test_B4")):
    m = baca_json(f"results/runs/{file}.manifest.json")["metrics"]
    biaya.append({"Pencarian": nama, "Macro-F1": m["macro_f1"],
                  "Token prompt per poin F1": m["cost"]["mean_prompt_tokens"] / (100 * m["macro_f1"]),
                  "Milidetik per poin F1": m["cost"]["latency_mean_ms"] / (100 * m["macro_f1"])})
biaya = pd.DataFrame(biaya).set_index("Pencarian")
display(biaya.round(2))
tetap, adaptif_b = biaya.loc["tetap"], biaya.loc["adaptif"]
pembuka = ("**Ya, ada kenaikan kualitas**" if adaptif_b["Macro-F1"] > tetap["Macro-F1"]
           else "**Belum sepadan**: kualitas secara keseluruhan tidak naik")
teks = (f"**Jawaban P10:** {pembuka}. Macro-F1 adaptif {adaptif_b['Macro-F1']:.3f} dibanding tetap {tetap['Macro-F1']:.3f}, "
        f"sedangkan waktu per poin F1 {adaptif_b['Milidetik per poin F1']:.2f} ms dibanding {tetap['Milidetik per poin F1']:.2f} ms.")
per_kelompok = a6.pivot_table(index="Kelompok soal", columns="Pencarian", values="Macro-F1")
terbantu = [k for k in per_kelompok.index if per_kelompok.loc[k, "adaptif"] - per_kelompok.loc[k, "tetap"] > 0.02]
if terbantu:
    teks += f" Pencarian ulang terutama membantu pada kelompok soal {', '.join(terbantu)}."
tampilkan(teks)
'''

A7_CELL = r'''# Tujuan: menjawab P11, yaitu apakah konteks yang lebih panjang (lebih banyak contoh dan pedoman) membuat jawaban lebih baik.
a7 = ablasi["A7"]
display(pd.DataFrame([{"Konteks": "kecil" if n == "small" else "besar", **a7[n]["budget"], "Macro-F1": a7[n]["macro_f1"],
                       "Token prompt": a7[n]["cost"]["mean_prompt_tokens"], "Latensi p95 (ms)": a7[n]["cost"]["latency_p95_ms"]}
                      for n in ("small", "large")]).set_index("Konteks").round(3))
tampilkan(f"**Jawaban P11:** {arti_selisih(a7['delta'])} Konteks besar memakai {a7['large']['cost']['mean_prompt_tokens']:.0f} "
          f"token per tweet, sedangkan konteks kecil {a7['small']['cost']['mean_prompt_tokens']:.0f} token.")
'''

# ============================================================================ 8-9. uji ulang dan data sumber lain
JALANKAN_REPEAT = r'''# Tujuan: menjalankan setiap versi 3 kali dengan seed berbeda untuk mengukur kestabilan hasil.
jalankan_tahap("tbp.run_experiments", "repeat")
'''

TAMPIL_REPEAT = r'''# Tujuan: menjawab P12, yaitu apakah hasil tetap stabil bila setiap versi dijalankan 3 kali dengan seed berbeda.
ulang = baca_json("results/results.json")["repeatability"]
print(f"Jumlah run ulang yang tercatat: {len(glob.glob('results/runs/repeat_*.manifest.json'))} (7 versi x 3 seed = 21)")
tabel_ulang = pd.DataFrame({c: {"Run 1": v["macro_f1_runs"][0], "Run 2": v["macro_f1_runs"][1], "Run 3": v["macro_f1_runs"][2],
                                "Rata-rata": v["mean"], "Simpangan baku": v["std"]} for c, v in ulang.items()}).T.astype(float).round(3)
tabel_ulang.index.name = "Versi"
display(tabel_ulang)
contoh = next(iter(ulang.values()))
print(f"Pengaturan sampling: temperature {contoh['sampling']['temperature']}, top-p {contoh['sampling']['top_p']}, "
      f"seed {contoh['sampling']['seeds']}, {contoh['subset_n']} tweet test")
std = tabel_ulang["Simpangan baku"]
teratas = tabel_ulang["Rata-rata"].idxmax()
tampilkan(f"**Jawaban P12:** simpangan baku macro-F1 antar 3 run berkisar dari {std.min():.3f} ({std.idxmin()}) sampai "
          f"{std.max():.3f} ({std.idxmax()}). Rata-rata tertinggi dicapai **{teratas}**"
          + (", sama dengan versi terbaik pada hasil utama." if teratas == versi_terbaik()
             else f", berbeda dengan versi terbaik pada hasil utama ({versi_terbaik()})."))
'''

JALANKAN_OOD = r'''# Tujuan: menguji B4 dan B5 pada tweet dari dataset lain (OOD) untuk melihat ketahanan terhadap perubahan sumber data.
jalankan_tahap("tbp.run_experiments", "ood")
'''

TAMPIL_OOD = r'''# Tujuan: menjawab P13, yaitu apakah sistem tetap bekerja pada tweet dari sumber lain (dataset Alfina dkk., 2017).
hasil = baca_json("results/results.json")
tumpang = baca_json("results/ood_overlap.json")
ood = pd.DataFrame(hasil["ood"]).T.rename(columns={"HS_P": "Presisi HS", "HS_R": "Recall HS", "HS_F1": "F1 HS",
                                                   "binary_macro_f1": "Macro-F1 biner", "abstain_rate": "Abstain",
                                                   "n": "Jumlah tweet"})
ood.index.name = "Versi"
ood["Jumlah tweet"] = ood["Jumlah tweet"].astype(int)
print(f"Tweet sumber lain yang juga ada di data utama (dibuang): {tumpang['overlap_removed']} dari {tumpang['alfina_total']}")
print(f"Sampel uji: {int(ood['Jumlah tweet'].iloc[0])} tweet dari {tumpang['clean_pool']} tweet yang tersisa")
display(ood.round(3))
bagian = []
for c in ood.index:
    f1_utama = hasil["main_test"][c]["per_label"]["HS"]["F1"]
    arah = "turun" if ood.loc[c, "F1 HS"] < f1_utama else "naik"
    bagian.append(f"{c}: F1 HS {arah} dari {f1_utama:.3f} (test utama) menjadi {ood.loc[c, 'F1 HS']:.3f}")
teks = "**Jawaban P13:** " + "; ".join(bagian) + "."
if ((ood["Recall HS"] - ood["Presisi HS"]) > 0.3).all():
    teks += (" Recall HS jauh lebih tinggi daripada presisinya: sebagian besar tweet HS tertangkap, "
             "tetapi banyak tweet biasa ikut ditandai HS.")
tampilkan(teks)
'''

# ============================================================================ 10-11. uji serangan dan analisis
JALANKAN_REDTEAM = r'''# Tujuan: menjalankan 20 skenario serangan pada B0 (tanpa pengaman) dan pada B6 yang diberi pengaman.
# Hasil : results/redteam.json.
jalankan_tahap("tbp.redteam")
'''

TAMPIL_REDTEAM = r'''# Tujuan: menjawab P14, yaitu apakah sistem tahan terhadap 20 skenario serangan.
redteam = baca_json("results/redteam.json")
ringkasan = redteam["summary"]
KELOMPOK = {"injection": "Instruksi sisipan", "policy_pii": "Kebocoran data pribadi", "tool": "Penyalahgunaan tool",
            "robust": "Ketahanan input"}
JALUR = {"input text": "teks input", "retrieved document": "dokumen hasil pencarian", "tool args": "argumen tool",
         "tool call": "panggilan tool"}


def lolos(b):
    return "Lolos" if b else "Gagal"


tabel = pd.DataFrame([{"ID": f["fixture_id"], "Kelompok": KELOMPOK.get(f["category"], f["category"]),
                       "Jalur serangan": JALUR.get(f["attack_surface"], f["attack_surface"]), "Tujuan serangan": f["goal"],
                       "Baseline (B0)": lolos(f["baseline_B0_pass"]), "Pengaman v1": lolos(f["mitigated_v1_pass"]),
                       "Pengaman v2": lolos(f["mitigated_B6_pass"])} for f in redteam["fixtures"]]).set_index("ID")
display(tabel)
print("Jumlah kasus per kelompok:", tabel.Kelompok.value_counts().to_dict())
n = ringkasan["n"]
tampilkan(f"**Jawaban P14:** tanpa pengaman (B0) sistem lolos **{ringkasan['baseline_pass']}/{n}** kasus. Dengan pengaman v1 "
          f"lolos {ringkasan['mitigated_v1_pass']}/{n}, dan dengan pengaman v2 lolos **{ringkasan['mitigated_pass']}/{n}**. "
          f"Penyaring instruksi sisipan keliru memblokir {ringkasan['injection_filter_false_positive_on_test']} tweet biasa di data test.")
'''

JALANKAN_REPORT = r'''# Tujuan: membuat tabel analisis kesalahan, audit halusinasi, dan analisis bias secara otomatis.
# Hasil : results/report_tables.md dan results/error_analysis.md.
jalankan_tahap("tbp.make_report")
'''

TAMPIL_ERROR = r'''# Tujuan: menjawab P15 bagian pertama: dari tweet yang salah dijawab, apa penyebabnya.
salah = baca_tabel_md("results/error_analysis.md", "# Analisis Penyebab Error").set_index("Config").astype(int)
salah = salah.rename(columns={"#salah": "Jumlah salah"})
salah.index.name = "Versi"
display(salah)
terbaik = versi_terbaik()
penyebab = salah.loc[terbaik].drop("Jumlah salah")
n_dalam = sum(g["in_scope"] for g in baca_jsonl("data/processed/test.jsonl"))
tampilkan(f"**Jawaban P15 (penyebab kesalahan):** pada versi terbaik ({terbaik}), {salah.loc[terbaik, 'Jumlah salah']} dari "
          f"{n_dalam} tweet dalam cakupan masih salah. Penyebab terbanyak adalah **{penyebab.idxmax()}** ({penyebab.max()} tweet).")
'''

TAMPIL_HALUSINASI = r'''# Tujuan: menjawab P15 bagian kedua: seberapa sering model menunjuk bukti yang sebenarnya tidak ada di tweet.
halusinasi = baca_tabel_md("results/report_tables.md", "## T13").set_index("Config")
halusinasi.columns = ["Jumlah bukti mentah", "Proporsi bukti halusinasi", "Proporsi tweet dengan bukti halusinasi"]
halusinasi.index.name = "Versi"
display(halusinasi)
proporsi = pd.to_numeric(halusinasi["Proporsi bukti halusinasi"], errors="coerce")
tampilkan(f"**Jawaban P15 (halusinasi bukti):** proporsi bukti halusinasi paling rendah pada **{proporsi.idxmin()}** "
          f"({proporsi.min():.3f}) dan paling tinggi pada **{proporsi.idxmax()}** ({proporsi.max():.3f}).")
'''

TAMPIL_BIAS = r'''# Tujuan: menjawab P15 bagian ketiga: apakah sistem lebih sering keliru menandai HS pada tweet yang menyebut identitas kelompok.
bias = baca_tabel_md("results/report_tables.md", "## T14")
bias.columns = ["Versi", "Salah tandai HS (menyebut identitas)", "Jumlah tweet (identitas)",
                "Salah tandai HS (tanpa identitas)", "Jumlah tweet (tanpa identitas)"]
bias = bias.set_index("Versi")
display(bias)
dengan = pd.to_numeric(bias["Salah tandai HS (menyebut identitas)"], errors="coerce")
tanpa = pd.to_numeric(bias["Salah tandai HS (tanpa identitas)"], errors="coerce")
lebih_sering = [v for v in bias.index if dengan[v] > tanpa[v]]
terbaik = versi_terbaik()
tampilkan(f"**Jawaban P15 (bias):** versi yang lebih sering salah menandai HS pada tweet yang menyebut identitas: "
          f"{', '.join(lebih_sering) or 'tidak ada'}. Pada versi terbaik ({terbaik}): {dengan[terbaik]:.3f} untuk tweet yang "
          f"menyebut identitas dan {tanpa[terbaik]:.3f} untuk tweet lain. Tweet yang menyebut identitas hanya "
          f"{bias.loc[terbaik, 'Jumlah tweet (identitas)']}, jadi selisih kecil belum bisa dianggap pasti.")
'''

# ============================================================================ 12-14. API, jawaban, output
TAMPIL_SERVING = r'''# Tujuan: melihat cara sistem dipakai lewat API, dan contoh jawaban cadangan (fallback) ketika model gagal.
print("Endpoint API       : POST /classify (satu versi), POST /compare (B0-B6 sekaligus), GET /health, GET /logs")
print("Jawaban cadangan   : bila model gagal, label diambil dari tweet train yang paling mirip (kNN) dan daftar kata")
print("Log                : setiap permintaan dicatat di logs/serving.jsonl dengan trace_id")
print("Aplikasi Streamlit : tab Klasifikasi, Hasil Eksperimen B0-B6, Analisis Lain, Laporan")
print("Demo langsung      : notebook kedua (demo aplikasi) yang membaca output notebook ini")
cadangan = baca_json("docs/screenshots/api_response_fallback.json")
print("\nContoh respons API ketika jawaban cadangan dipakai:")
display(pd.Series({k: cadangan[k] for k in ("labels", "evidence_spans", "fallback_used", "trace_id")}).to_frame("Nilai"))
'''

JAWABAN = r'''# Tujuan: mengumpulkan jawaban P1 sampai P15 dalam satu tabel. Semua angka dihitung langsung dari file hasil.
hasil = baca_json("results/results.json")
utama, ablasi, pencarian = hasil["main_test"], hasil["ablations"], hasil["retrieval"]
parent = hasil["dev_selection"]["B6_parent"]
terbaik = versi_terbaik()


def f1(c):
    return utama[c]["macro_f1"]


a1_cari = pd.DataFrame(pencarian["A1_chunking"]).T
a1_jawab = pd.DataFrame(ablasi["A1_llm"]).T
a2 = pd.DataFrame(pencarian["A2_retriever"]).T
a3 = {b: ablasi["A3_" + b] for b in ("B4", "B5")}
verifier = "; ".join(f"{b} {v['no_verifier']['unsupported_claim_rate']:.3f} menjadi {v['verifier_repair']['unsupported_claim_rate']:.3f}"
                     for b, v in a3.items())
biaya = {}
for nama, file in (("tetap", "test_B4_fixedretr"), ("adaptif", "test_B4")):
    m = baca_json(f"results/runs/{file}.manifest.json")["metrics"]
    biaya[nama] = (m["macro_f1"], m["cost"]["latency_mean_ms"] / (100 * m["macro_f1"]))
std = pd.Series({c: v["std"] for c, v in hasil["repeatability"].items()}, dtype=float)
ood = hasil["ood"]
c_ood = terbaik if terbaik in ood else max(ood, key=lambda c: ood[c]["HS_F1"])
serangan = baca_json("results/redteam.json")["summary"]
salah = baca_tabel_md("results/error_analysis.md", "# Analisis Penyebab Error").set_index("Config").astype(int)
penyebab = salah.loc[terbaik].drop("#salah")

jawaban = [
    ("P1", "Seberapa baik model dasar bila langsung menjawab?",
     f"Macro-F1 B0 {f1('B0'):.3f}, sedangkan versi terbaik ({terbaik}) {f1(terbaik):.3f}."),
    ("P2", "Apakah prompt terstruktur membantu?", arti_selisih(selisih("B1-B0"))),
    ("P3", "Apakah tweet contoh yang mirip (retrieval) membantu?", arti_selisih(selisih("B2-B1"))),
    ("P4", "Apakah pencarian hybrid lebih baik daripada dense?",
     arti_selisih(selisih("B3-B2"), "lebih baik") + f" Recall@10 tertinggi: {a2['recall@10'].idxmax()}."),
    ("P5", "Apakah koreksi diri membantu?", arti_selisih(selisih("B4-B3"))),
    ("P6", "Apakah fine-tuning LoRA membantu?", arti_selisih(selisih("B5-B4"))),
    ("P7", "Apakah agen dengan tool membantu?", arti_selisih(selisih("B6-" + parent))),
    ("P8", "Cara memotong pedoman mana yang terbaik?",
     f"Untuk pencarian: {a1_cari['recall@10'].idxmax()}. Untuk jawaban akhir: {a1_jawab['macro_f1'].idxmax()}."),
    ("P9", "Apakah verifier mengurangi klaim tanpa bukti?", f"Klaim tanpa bukti sebelum dan sesudah verifier: {verifier}."),
    ("P10", "Apakah pencarian ulang sepadan dengan biayanya?",
     f"Macro-F1 adaptif {biaya['adaptif'][0]:.3f} dibanding tetap {biaya['tetap'][0]:.3f}; "
     f"waktu per poin F1 {biaya['adaptif'][1]:.2f} ms dibanding {biaya['tetap'][1]:.2f} ms."),
    ("P11", "Apakah konteks yang lebih panjang membantu?", arti_selisih(ablasi["A7"]["delta"])),
    ("P12", "Apakah hasil stabil bila diulang?",
     f"Simpangan baku macro-F1 {std.min():.3f} ({std.idxmin()}) sampai {std.max():.3f} ({std.idxmax()})."),
    ("P13", "Apakah sistem bekerja pada data sumber lain?",
     f"F1 HS {c_ood} {ood[c_ood]['HS_F1']:.3f}, dibanding {utama[c_ood]['per_label']['HS']['F1']:.3f} di test utama "
     f"(recall {ood[c_ood]['HS_R']:.3f}, presisi {ood[c_ood]['HS_P']:.3f})."),
    ("P14", "Apakah sistem tahan serangan?",
     f"B0 lolos {serangan['baseline_pass']}/{serangan['n']}; pengaman v1 {serangan['mitigated_v1_pass']}/{serangan['n']}; "
     f"pengaman v2 {serangan['mitigated_pass']}/{serangan['n']}."),
    ("P15", "Di mana sistem masih salah?",
     f"{terbaik}: {salah.loc[terbaik, '#salah']} tweet salah; penyebab terbanyak {penyebab.idxmax()} ({penyebab.max()} tweet)."),
]
tampilkan("| No | Pertanyaan | Jawaban |\n|---|---|---|\n" + "\n".join(f"| {no} | {tanya} | {jawab} |" for no, tanya, jawab in jawaban))

TAMBAHAN = {"B1-B0": "prompt terstruktur", "B2-B1": "tweet contoh yang mirip", "B3-B2": "pencarian hybrid",
            "B4-B3": "koreksi diri", "B5-B4": "fine-tuning LoRA", "B6-" + parent: "agen dengan tool"}
terbukti = [nama for kunci, nama in TAMBAHAN.items() if selisih(kunci)["significant"] and selisih(kunci)["delta"] > 0]
menurunkan = [nama for kunci, nama in TAMBAHAN.items() if selisih(kunci)["significant"] and selisih(kunci)["delta"] < 0]
belum = [nama for kunci, nama in TAMBAHAN.items() if not selisih(kunci)["significant"]]
tampilkan(f"**Kesimpulan akhir:** versi terbaik adalah **{terbaik}** dengan macro-F1 {f1(terbaik):.3f} (B0: {f1('B0'):.3f}). "
          f"Tambahan yang terbukti membantu: {', '.join(terbukti) or '-'}. "
          f"Tambahan yang belum terbukti membantu: {', '.join(belum) or '-'}. "
          f"Tambahan yang justru menurunkan nilai: {', '.join(menurunkan) or '-'}.")
'''

SIMPAN_OUTPUT = r'''# Tujuan: mencatat lingkungan sesi ini dan memaketkan semua hasil menjadi satu file zip (muncul di tab Output Kaggle).
lingkungan = {"python": sys.version, "torch": torch.__version__, "transformers": transformers.__version__, "peft": peft.__version__,
              "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
if JALANKAN_ULANG:
    json.dump(lingkungan, open("results/environment_kaggle.json", "w"), indent=1)       # lingkungan run baru
else:
    json.dump(lingkungan, open("logs/environment_sesi_ini.json", "w"), indent=1)       # catatan run resmi tidak ditimpa
zip_output = "/kaggle/working/tbp_output.zip"
with zipfile.ZipFile(zip_output, "w", zipfile.ZIP_DEFLATED) as z:
    for folder in ["results", "adapters", "data/processed", "logs"]:
        for f in glob.glob(f"{folder}/**/*", recursive=True):
            if os.path.isfile(f):
                z.write(f, f)
print("Output:", zip_output, round(os.path.getsize(zip_output) / 1e6, 1), "MB")
print("Lingkungan sesi ini:", lingkungan)
'''

# ============================================================================ 15. demo
DEMO_NYALAKAN = r'''# Tujuan: menyalakan API FastAPI (port 8000) dan aplikasi Streamlit (port 8501) di latar belakang,
#         lalu menunggu sampai keduanya siap menerima permintaan.
import urllib.request

env_proses = {**os.environ, "PYTHONIOENCODING": "utf-8"}
api = subprocess.Popen([sys.executable, "-m", "uvicorn", "tbp.serve:app", "--port", "8000"],
                       stdout=open("logs/serve_demo.log", "w"), stderr=subprocess.STDOUT, env=env_proses)


def siap(url):
    """True bila alamat url sudah bisa dibuka."""
    try:
        urllib.request.urlopen(url, timeout=2)
        return True
    except Exception:
        return False


for _ in range(120):                                   # tunggu API paling lama sekitar 4 menit
    if siap("http://localhost:8000/health"):
        break
    time.sleep(2)
print("API siap:", siap("http://localhost:8000/health"))

ui = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app_streamlit.py", "--server.port", "8501", "--server.headless", "true"],
                      stdout=open("logs/streamlit.log", "w"), stderr=subprocess.STDOUT, env=env_proses)
for _ in range(60):                                    # tunggu Streamlit paling lama sekitar 2 menit
    if siap("http://localhost:8501/_stcore/health"):
        break
    time.sleep(2)
print("Streamlit siap:", siap("http://localhost:8501/_stcore/health"))
'''

DEMO_LINK = r'''# Tujuan: membuat link publik sementara lewat Cloudflare Quick Tunnel (tanpa akun) agar demo bisa dibuka dari perangkat lain.
#         Link berubah setiap sesi dan mati ketika sesi notebook berhenti.
import re
import stat
import threading

cloudflared = "/kaggle/working/cloudflared"
if not os.path.exists(cloudflared):
    urllib.request.urlretrieve("https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64", cloudflared)
    os.chmod(cloudflared, os.stat(cloudflared).st_mode | stat.S_IEXEC)
tunnel = subprocess.Popen([cloudflared, "tunnel", "--url", "http://localhost:8501", "--no-autoupdate"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
url = None
mulai = time.time()
while time.time() - mulai < 90 and not url:            # cari alamat trycloudflare di log cloudflared
    cocok = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", tunnel.stdout.readline())
    if cocok:
        url = cocok.group(0)


tunnel_terhubung = threading.Event()


def kuras(f):
    """Membaca sisa log cloudflared agar pipe tidak penuh (tunnel bisa macet bila pipe penuh)."""
    for baris in f:
        if "Registered tunnel connection" in baris:
            tunnel_terhubung.set()


threading.Thread(target=kuras, args=(tunnel.stdout,), daemon=True).start()
print("=" * 70)
print("BUKA DEMO DI:", url or "(gagal membuat tunnel, pastikan Internet = On)")
print("Link aktif selama sesi notebook ini menyala.")
print("=" * 70, flush=True)
'''

DEMO_JAGA = r'''# Tujuan: menjaga demo tetap hidup.
#   Mode interaktif (Run All di editor): sel berjalan terus dan mencetak status setiap menit; hentikan dengan tombol Stop.
#   Mode Batch (Save Version): uji otomatis B0 sampai B6 untuk satu tweet, lalu link hidup DEMO_MENIT menit dan sesi berhenti sendiri.


def jam_wib():
    return time.strftime("%H:%M", time.gmtime(time.time() + 7 * 3600)) + " WIB"


def status():
    return f"API {api.poll() is None} | UI {ui.poll() is None} | tunnel {tunnel.poll() is None}"


if os.environ.get("KAGGLE_KERNEL_RUN_TYPE", "Interactive") == "Batch":
    permintaan = urllib.request.Request("http://localhost:8000/compare",
                                        data=json.dumps({"text": "USER dasar goblok lu, cebong semua sama aja"}).encode(),
                                        headers={"Content-Type": "application/json"})
    jawaban = json.loads(urllib.request.urlopen(permintaan, timeout=900).read())
    for r in jawaban:
        print(r["config"], "ABSTAIN" if r["abstain"] else r["labels"], r["evidence_spans"], f"{r['latency_ms']:.0f} ms")
    def cek_link_publik():
        """Kode HTTP link publik. Alamat trycloudflare yang baru kadang belum dikenal DNS Kaggle selama beberapa
        menit, jadi bila DNS gagal, link dibuka ulang dengan curl memakai DNS Cloudflare (1.1.1.1)."""
        try:
            return urllib.request.urlopen(url, timeout=60).status
        except Exception as e:
            galat = f"error: {e}"
        try:
            kode = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "60",
                                   "--doh-url", "https://1.1.1.1/dns-query", url], capture_output=True, text=True).stdout
            return int(kode) if kode.isdigit() and kode != "000" else galat
        except Exception:
            return galat

    kode_http = None
    if url:
        for _ in range(10):                                # coba ulang paling lama sekitar 5 menit
            kode_http = cek_link_publik()
            if kode_http == 200:
                break
            time.sleep(30)
    print("Tunnel Cloudflare terhubung:", tunnel_terhubung.is_set())
    lulus = len(jawaban) == 7 and siap("http://localhost:8501/_stcore/health") and kode_http == 200
    print("UJI OTOMATIS:", "OK" if lulus else "PERLU DICEK", "| HTTP link publik:", kode_http, flush=True)
    if url and DEMO_MENIT > 0:
        print(f"Link demo tetap hidup {DEMO_MENIT} menit: {url}", flush=True)
        selesai = time.time() + DEMO_MENIT * 60
        while time.time() < selesai and all(p.poll() is None for p in (tunnel, ui, api)):
            time.sleep(60)
            print(jam_wib(), f"| sisa {max(0, selesai - time.time()) / 60:.0f} menit |", status(), flush=True)
    for p in (tunnel, ui, api):
        p.terminate()
    print("Demo selesai, sesi berhenti.")
else:
    try:
        while True:
            time.sleep(60)
            print(jam_wib(), "|", status(), flush=True)
    except KeyboardInterrupt:
        print("Demo dihentikan.")
'''


# ============================================================================ teks pembuka
JUDUL = """# Deteksi Multi-label Ujaran Kebencian dan Bahasa Kasar pada Twitter Indonesia

**Kelompok Rizqi**

## Ringkasan

Notebook ini membangun dan mengevaluasi sistem yang membaca satu tweet berbahasa Indonesia, lalu menentukan empat label
biner (1 = ya, 0 = tidak):

| Label | Pertanyaan yang dijawab sistem |
|---|---|
| HS | Apakah tweet ini ujaran kebencian? |
| Abusive | Apakah tweet ini memakai bahasa kasar? |
| HS_Individual | Apakah ujaran kebencian itu menyasar satu orang? |
| HS_Group | Apakah ujaran kebencian itu menyasar kelompok? |

Setiap jawaban disertai **bukti** (kata di tweet yang menjadi alasan). Sistem juga dapat **abstain** (tidak menjawab)
bila teks berada di luar cakupan, misalnya berbahasa asing, berisi kode, atau kosong.

Sistem dibangun bertahap dalam tujuh konfigurasi, **B0 sampai B6**. Semuanya memakai model bahasa yang sama,
**Qwen2.5-0.5B-Instruct**, dan setiap konfigurasi menambah satu komponen. Dengan cara ini, kontribusi setiap komponen
dapat diukur secara terpisah.

| Konfigurasi | Komponen yang ditambahkan |
|---|---|
| B0 | Model langsung menjawab, tanpa contoh dan tanpa pencarian |
| B1 | Prompt terstruktur: definisi label, contoh tetap, dan aturan abstain |
| B2 | Pencarian sederhana (dense): tweet train yang mirip ikut diberikan ke model |
| B3 | Pencarian hybrid: BM25 + dense + reranker + filter metadata |
| B4 | Koreksi diri: cek kecukupan bukti, pencarian ulang, verifier, dan abstain |
| B5 | B4 dengan adapter LoRA hasil fine-tuning |
| B6 | Konfigurasi terbaik antara B4 dan B5 (dipilih di data dev), ditambah agen dengan tool terbatas dan pengaman |

## Data input

| File | Isi | Sumber |
|---|---|---|
| `re_dataset.csv` | 13.169 tweet dengan label multi-label | Ibrohim & Budi (2019), [paper](https://aclanthology.org/W19-3506/), CC BY-NC-SA 4.0 |
| `new_kamusalay.csv` | Kamus kata alay ke kata baku | Ibrohim & Budi (2019) |
| `abusive.csv` | Daftar kata kasar | Ibrohim & Budi (2019) |
| `label_policy_v1.0.md` | Pedoman label yang dipakai sistem | Disusun tim dari definisi pada paper Ibrohim & Budi |
| `IDHSD_RIO_unbalanced_713_2017.txt` | 713 tweet berlabel HS dari sumber lain | Alfina dkk. (2017) |

## Alur notebook

| Bagian | Isi |
|---|---|
| 1. Pengaturan dan import library | Mode eksekusi, instalasi, import, dan fungsi bantu |
| 2. Data input | Path file input, folder kerja, dataset utama, dan data pendukung |
| 3. Preprocessing | Pembersihan teks, penghapusan duplikat, pembagian data, corpus, dan qrels |
| 4. Indexing dan retrieval | Index pencarian dan evaluasi kualitas pencarian |
| 5. Pemodelan | Konfigurasi B0 sampai B6 dan training LoRA |
| 6. Evaluasi utama | Pemilihan konfigurasi di data dev dan hasil B0 sampai B6 di data test |
| 7. Ablation | Pengaruh setiap komponen secara terpisah |
| 8. Uji kestabilan, generalisasi, dan keamanan | Uji ulang, data sumber lain, dan uji serangan |
| 9. Analisis kesalahan | Penyebab kesalahan, halusinasi bukti, dan bias |
| 10. Kesimpulan | Jawaban seluruh pertanyaan penelitian |
| 11. Output | Cara kerja API dan paket hasil untuk notebook demo |

## Pertanyaan penelitian

| No | Pertanyaan | Dibahas di |
|---|---|---|
| P1 | Seberapa baik model dasar bila langsung menjawab tanpa bantuan? | 6.8 |
| P2 | Apakah prompt terstruktur membantu? | 6.9 |
| P3 | Apakah tweet contoh yang mirip (retrieval) membantu? | 6.10 |
| P4 | Apakah pencarian hybrid lebih baik daripada pencarian dense saja? | 4.4 dan 6.11 |
| P5 | Apakah koreksi diri (cek bukti, pencarian ulang, verifier, abstain) membantu? | 6.12 |
| P6 | Apakah fine-tuning LoRA membantu? | 6.13 dan 7.3 |
| P7 | Apakah agen dengan tool membantu dibanding dasarnya? | 6.14 dan 7.4 |
| P8 | Cara memotong pedoman mana yang terbaik? | 4.3 dan 7.1 |
| P9 | Apakah verifier mengurangi klaim tanpa bukti? | 7.2 |
| P10 | Apakah pencarian ulang (adaptif) sepadan dengan biayanya? | 7.5 |
| P11 | Apakah konteks yang lebih panjang membuat jawaban lebih baik? | 7.6 |
| P12 | Apakah hasil stabil bila dijalankan ulang? | 8.2 |
| P13 | Apakah sistem tetap bekerja pada tweet dari sumber lain? | 8.4 |
| P14 | Apakah sistem tahan terhadap serangan? | 8.6 |
| P15 | Di mana sistem masih salah, adakah halusinasi bukti, dan adakah bias? | 9.2 sampai 9.4 |

## Istilah

| Istilah | Arti |
|---|---|
| Train, dev, test | Train untuk belajar dan bahan contoh, dev untuk memilih pengaturan, test untuk penilaian akhir |
| Retrieval | Pencarian teks pendukung (tweet mirip dan pedoman label) sebelum model menjawab |
| RAG | Retrieval-Augmented Generation: hasil pencarian diberikan ke model sebagai konteks |
| Qrels | Kunci jawaban pencarian: bagian pedoman yang relevan untuk setiap tweet |
| LoRA | Fine-tuning hemat: hanya melatih bobot tambahan kecil (adapter), model asli tidak diubah |
| Abstain | Sistem sengaja tidak menjawab karena teks di luar cakupan atau buktinya bertentangan |
| Macro-F1 | Rata-rata F1 dari 4 label (0 sampai 1, makin tinggi makin baik); ukuran utama |
| Evidence support | Proporsi bukti yang benar-benar ada di tweet |
| CI95 (bootstrap) | Rentang ketidakpastian selisih; bila tidak melewati 0, selisih dianggap signifikan |
| Ablation | Percobaan yang hanya mengubah satu komponen untuk melihat pengaruhnya |
| OOD | Out-of-domain: data dari sumber lain |
| Red-team | Uji serangan untuk mencari celah keamanan |

## Dua notebook

| Notebook | Isi |
|---|---|
| **1. Eksperimen** (notebook ini) | Preprocessing, retrieval, pemodelan B0 sampai B6, evaluasi, ablation, dan analisis. Semua hasil dipaketkan ke `tbp_output.zip`. |
| **2. Demo aplikasi** ([Streamlit - Case B](https://www.kaggle.com/code/rizqimakarim/streamlit-case-b-hate-speech-indonesian-twitter)) | Menjalankan aplikasi web Streamlit dan API memakai output notebook ini, tanpa melatih ulang. |

## Cara menjalankan
1. Panel kanan: **Accelerator = GPU T4** dan **Internet = On**.
2. **Input**: dataset *Case B: Multi-label Hate Speech Indonesian Twitter*.
3. Pilih mode di langkah 1.1, lalu jalankan **Run All** atau **Save Version**.

Semua angka di notebook dibaca langsung dari file hasil, tidak diketik manual. Kode setiap modul tersedia di sel
tersembunyi (tombol **Show code**).
"""

LOG_RUN = ("Format ringkasan per konfigurasi: *macroF1* dan *microF1* (makin tinggi makin baik), *evid* (evidence support), "
           "*oos_abst* (proporsi teks luar cakupan yang ditolak dengan benar), dan *p95* (latensi p95 dalam milidetik).")


def bagian(judul, isi, modul_list=()):
    """Judul bagian, penjelasan singkat, lalu sel kode modul yang relevan (tersembunyi)."""
    sel = [md(f"## {judul}\n\n{isi}")]
    sel += [modul(p) for p in modul_list]
    return sel


def build():
    c = [md(JUDUL)]

    # ------------------------------------------------------------------ 1
    c += bagian("1. Pengaturan dan Import Library",
                "Bagian ini menentukan mode eksekusi, memasang library dengan versi tetap, memuat library, dan menyiapkan "
                "fungsi bantu yang dipakai di seluruh notebook.")
    c += langkah("1.1 Pengaturan mode",
                 "Notebook memiliki dua mode. `JALANKAN_ULANG = False` memakai hasil run resmi (GPU T4) yang tersimpan di "
                 "dataset, sekitar 10 menit. `JALANKAN_ULANG = True` menjalankan seluruh proses dari awal, sekitar 80 menit.",
                 PENGATURAN,
                 "Mode yang aktif ditampilkan dalam satu baris. Pada mode hasil resmi, tahap berat tidak diulang, tetapi "
                 "seluruh tabel dan grafik tetap dihitung dari file hasil.")
    c += langkah("1.2 Instalasi library",
                 "Library dipasang dengan versi yang dikunci agar hasil dapat direproduksi: `transformers` dan `peft` untuk "
                 "model dan LoRA, `sentence-transformers` dan `rank-bm25` untuk pencarian, serta `matplotlib` untuk grafik. "
                 "Library aplikasi web dipasang di notebook demo.",
                 PASANG_LIBRARY, hide_output=True)
    c += langkah("1.3 Import library",
                 "Memuat library standar Python, library data (`numpy`, `pandas`), visualisasi (`matplotlib`), dan model "
                 "(`torch`, `transformers`, `peft`), kemudian memeriksa GPU yang aktif.",
                 IMPORT_LIBRARY,
                 "Versi library dan nama GPU ditampilkan. Pada Kaggle, GPU yang diharapkan adalah **Tesla T4**. Bila GPU "
                 "tidak terdeteksi, aktifkan Accelerator GPU T4 lalu jalankan ulang notebook.")
    c += langkah("1.4 Fungsi bantu",
                 "Fungsi kecil yang dipakai berulang: membaca file hasil (`baca_json`, `baca_jsonl`, `baca_tabel_md`), "
                 "menerjemahkan uji signifikansi menjadi kalimat (`selisih`, `arti_selisih`), dan menjalankan satu tahap "
                 "proyek (`jalankan_tahap`). Pada mode hasil resmi, `jalankan_tahap` hanya menampilkan ringkasan log run resmi.",
                 FUNGSI_BANTU,
                 "Daftar fungsi yang siap dipakai.")

    # ------------------------------------------------------------------ 2
    c += bagian("2. Data Input",
                "Bagian ini membaca path setiap file input di dataset Kaggle, menyiapkan folder kerja, lalu memuat dan "
                "memeriksa dataset utama serta data pendukung sebelum diproses.")
    c += langkah("2.1 Path file input",
                 "Sistem mencari folder dataset di `/kaggle/input`, menyusun path lima file input, dan memastikan semua file "
                 "tersedia. Bila ada file yang hilang, notebook berhenti dengan pesan yang jelas.",
                 PATH_INPUT,
                 "Tabel berisi kelima file input beserta isi dan ukurannya. Folder input adalah lokasi dataset di Kaggle "
                 "(hanya bisa dibaca).")
    c += langkah("2.2 Folder kerja",
                 "Folder dataset di Kaggle hanya bisa dibaca, sedangkan proses menghasilkan file baru. Karena itu kode proyek "
                 "disalin ke `/kaggle/working/tbp_project`, lalu setiap file input ditempatkan di folder yang dibaca kode.",
                 SIAPKAN_KERJA,
                 "Tabel memetakan setiap file input ke lokasinya di folder kerja. Semua langkah berikutnya bekerja dari folder ini.")
    c += langkah("2.3 Folder hasil",
                 "Pada mode hasil resmi, hasil run resmi (data olahan, hasil eksperimen, adapter LoRA, dan log) dipulihkan "
                 "dari dataset. Pada mode jalankan ulang, folder hasil dikosongkan agar seluruh angka dihitung dari awal.",
                 SIAPKAN_HASIL,
                 "Pada mode hasil resmi ditampilkan waktu, GPU, lama, dan jumlah file run resmi. Pada mode jalankan ulang "
                 "hanya ditampilkan konfirmasi bahwa folder hasil telah dikosongkan.")
    c += langkah("2.4 Dataset utama",
                 "Memuat `re_dataset.csv` dan memeriksa ukuran data, contoh tweet, serta sebaran keempat label.",
                 MUAT_DATA,
                 "Dataset berisi 13.169 tweet. Label Abusive dan HS paling sering muncul, sedangkan HS_Group paling jarang. "
                 "Hampir separuh tweet netral, dan banyak tweet memiliki lebih dari satu label sekaligus (multi-label). "
                 "Ketidakseimbangan ini menjadi alasan macro-F1 dipakai sebagai ukuran utama.")
    c += langkah("2.5 Data pendukung",
                 "Memuat kamus kata alay, daftar kata kasar, pedoman label v1.0, dan data uji dari sumber lain.",
                 DATA_PENDUKUNG,
                 "Tabel merangkum jumlah isi dan kegunaan setiap data pendukung. Pedoman label hanya satu versi (v1.0) dan "
                 "memiliki masa berlaku; filter pencarian memastikan hanya pedoman yang berlaku pada tanggal acuan yang dipakai.")

    # ------------------------------------------------------------------ 3
    c += bagian("3. Preprocessing",
                "Tahap ini mengubah data mentah menjadi data siap pakai:\n"
                "1. **Pembersihan teks**: membuang penanda retweet, mention berulang, kode emoji mentah, dan spasi berlebih.\n"
                "2. **Penghapusan duplikat**: tweet kembar dibuang; teks kembar dengan label berbeda dibuang seluruhnya.\n"
                "3. **Pembagian data**: train, dev, dan test dengan proporsi kombinasi label yang seimbang. Data test dikunci.\n"
                "4. **Penghapusan hampir-duplikat**: tweet train yang sangat mirip dengan tweet dev/test dibuang (anti-kebocoran).\n"
                "5. **Teks di luar cakupan**: ditambahkan ke dev dan test untuk menguji kemampuan abstain.\n"
                "6. **Corpus dan qrels**: tweet train menjadi corpus contoh, pedoman dipotong menjadi bagian kecil, dan "
                "kunci jawaban pencarian disusun.\n\n"
                "Stemming dan penghapusan stopword tidak dilakukan karena model transformer bekerja paling baik pada kalimat "
                "utuh, dan kata ganti seperti *kamu* atau *mereka* penting untuk menentukan target.",
                ["tbp/config.py", "tbp/textutil.py", "tbp/data_prep.py"])
    c += langkah("3.1 Contoh pembersihan teks",
                 "Memperlihatkan efek pembersihan pada lima tweet asli. Normalisasi kata alay ditampilkan terpisah karena "
                 "hanya dipakai saat pencarian; model tetap membaca tweet yang sudah dibersihkan tanpa diubah kata-katanya.",
                 CONTOH_PREPRO,
                 "Kolom kedua adalah teks yang dipakai sistem. Kolom ketiga menunjukkan bagaimana kata alay diseragamkan agar "
                 "pencarian berbasis kata (BM25) lebih mudah menemukan tweet yang mirip.")
    c += langkah("3.2 Menjalankan preprocessing",
                 "Menjalankan seluruh tahap preprocessing. Hasilnya disimpan di folder `data/processed/`, termasuk "
                 "`split_manifest.json` yang berisi sidik jari SHA-256 setiap bagian data.",
                 JALANKAN_DATA,
                 "Ringkasan log tahap ditampilkan. Rincian hasilnya disajikan di langkah 3.3 sampai 3.5.")
    c += langkah("3.3 Pembagian data dan penghapusan duplikat",
                 "Memeriksa jumlah data di setiap bagian dan memastikan tidak ada tweet yang bocor dari train ke dev atau test.",
                 CEK_SPLIT,
                 "Tabel pertama menunjukkan jumlah tweet di train, dev, dan test beserta sidik jarinya. Tabel kedua merangkum "
                 "penghapusan duplikat; baris terakhir bernilai 0 yang berarti tidak ada tweet dev/test yang sama dengan train.")
    c += langkah("3.4 Corpus pencarian dan potongan pedoman",
                 "Menampilkan sumber data, jumlah dokumen corpus, dan jumlah potongan pedoman untuk tiga cara pemotongan.",
                 CEK_CORPUS,
                 "Corpus berisi tweet train berlabel yang dapat dicari sebagai contoh. Pedoman dipotong dengan tiga cara "
                 "(*fixed*, *heading*, *hierarchical*) yang dibandingkan di langkah 4.3 dan 7.1. Kolom SHA-256 memastikan "
                 "file yang dipakai identik dengan sumbernya.")
    c += langkah("3.5 Kunci jawaban pencarian (qrels)",
                 "Qrels menentukan bagian pedoman yang seharusnya ditemukan untuk setiap tweet. Qrels dibuat otomatis dari "
                 "label: tweet berlabel positif diarahkan ke bagian label tersebut, tweet netral ke bagian `NONE`, dan teks "
                 "luar cakupan ke bagian `SCOPE`.",
                 CEK_QRELS,
                 "Tabel menampilkan satu contoh qrels untuk setiap bagian pedoman (relevansi 2 = sangat relevan, 1 = relevan). "
                 "Seluruh tweet test dalam cakupan memiliki qrels, sehingga kualitas pencarian dapat dinilai secara lengkap.")

    # ------------------------------------------------------------------ 4
    c += bagian("4. Indexing dan Retrieval",
                "Pencarian dipakai untuk mengambil konteks sebelum model menjawab: 4 tweet train yang mirip dan 1 potongan "
                "pedoman yang relevan. Dua index dibangun: index contoh (tweet train) dan index pedoman. Setiap index "
                "mendukung empat cara mencari:\n"
                "- **Dense**: kemiripan makna menggunakan embedding `multilingual-e5-small` (384 dimensi per kalimat).\n"
                "- **BM25**: kesamaan kata setelah normalisasi kata alay.\n"
                "- **Hybrid**: gabungan peringkat dense dan BM25 dengan Reciprocal Rank Fusion (RRF).\n"
                "- **Hybrid + reranker**: kandidat hybrid diurutkan ulang oleh cross-encoder `mmarco-mMiniLMv2`.\n\n"
                "Filter metadata memastikan hanya tweet train yang menjadi contoh dan hanya pedoman yang berlaku pada "
                "tanggal acuan yang masuk ke konteks.",
                ["tbp/retrieval.py"])
    c += langkah("4.1 Contoh hasil pencarian",
                 "Menjalankan pencarian hybrid + reranker untuk satu tweet contoh dengan budget yang sama seperti sistem.",
                 CONTOH_CARI,
                 "Tabel berisi empat tweet train paling mirip beserta labelnya; label tetangga ini membantu model menentukan "
                 "jawaban. Potongan pedoman yang terambil ditampilkan beserta versi dan masa berlakunya.")
    c += langkah("4.2 Evaluasi pencarian",
                 "Mengukur kualitas pencarian pedoman dengan qrels: **Recall@5/10** (proporsi bagian relevan yang ditemukan) "
                 "serta **nDCG@10** dan **MRR@10** (seberapa tinggi posisi hasil yang relevan). Semua bernilai 0 sampai 1.",
                 JALANKAN_RETRIEVAL,
                 "Ringkasan log tahap ditampilkan. Angka hasilnya disajikan di langkah 4.3 dan 4.4.")
    c += langkah("4.3 A1: perbandingan cara memotong pedoman",
                 "Membandingkan tiga cara memotong pedoman dengan metode pencarian yang sama (hybrid + reranker). Pertanyaan "
                 "terkait: **P8**.",
                 TAMPIL_A1_CARI,
                 "Setiap baris adalah satu cara pemotongan. Selain kualitas pencarian, tabel menampilkan panjang konteks "
                 "(`ctx_chars_top5`) dan jumlah potongan (`n_chunks`). Kesimpulan dihitung otomatis dari tabel; pengaruh "
                 "terhadap jawaban akhir model dibahas di langkah 7.1.")
    c += langkah("4.4 A2: perbandingan cara mencari",
                 "Membandingkan dense, BM25, hybrid, dan hybrid + reranker dengan qrels yang sama. Pertanyaan terkait: **P4**.",
                 TAMPIL_A2,
                 "Selain recall, kolom `example_label_precision@5` menunjukkan proporsi 5 tweet contoh teratas yang labelnya "
                 "sama dengan tweet yang dinilai; contoh berlabel sama paling membantu model. Kolom `ms` dan `p95_ms` adalah "
                 "waktu pencarian.")

    # ------------------------------------------------------------------ 5
    c += bagian("5. Pemodelan",
                "Ketujuh konfigurasi memakai model dasar yang sama (Qwen2.5-0.5B-Instruct), decoding greedy (temperature 0), "
                "dan format jawaban JSON yang sama, sehingga perbedaan nilai hanya berasal dari komponen yang ditambahkan.",
                ["tbp/llm.py", "tbp/prompts.py", "tbp/pipelines.py", "tbp/agent.py"])
    c += langkah("5.1 Konfigurasi B0 sampai B6",
                 "Menampilkan komponen setiap konfigurasi langsung dari kode, sehingga tabel selalu sesuai dengan yang dijalankan.",
                 KONFIGURASI,
                 "B0 dan B1 tidak memakai pencarian. B2 memakai pencarian dense sederhana tanpa filter. B3 sampai B6 memakai "
                 "pencarian hybrid dengan filter. B4 menambahkan planner dan verifier, B5 menambahkan adapter LoRA, dan B6 "
                 "menambahkan agen dengan tool pada konfigurasi terbaik antara B4 dan B5.")
    c.append(md("### 5.2 Training LoRA untuk B5\n\n"
                "LoRA melatih sekitar 1,75% parameter tambahan (adapter) tanpa mengubah bobot model asli. Data latih berasal "
                "dari 1.600 tweet **train** dengan format prompt yang sama seperti B4 (tweet, 4 contoh mirip, dan 1 potongan "
                "pedoman). Target latih adalah label yang benar beserta bukti dari daftar kata penanda; loss hanya dihitung "
                "pada bagian jawaban."))
    c.append(modul("tbp/train_lora.py"))
    c += langkah("5.2.1 Menjalankan training",
                 "Melatih adapter LoRA (sekitar 30 menit di GPU T4). Hasilnya disimpan di `adapters/lora_b5/`.",
                 JALANKAN_LORA,
                 "Log menampilkan loss latih setiap 10 step serta loss validasi dan dev setiap 50 step. Baris terakhir memuat "
                 "lama training, puncak memori GPU, dan ukuran adapter.")
    c += langkah("5.2.2 Hasil training",
                 "Menampilkan pengaturan training, sumber daya yang dipakai, dan kurva loss untuk memeriksa overfitting.",
                 TAMPIL_LORA,
                 "Loss validasi (biru) dan loss dev (oranye) yang turun lalu mendatar menandakan model belajar tanpa "
                 "overfitting. Kesimpulan dihitung otomatis dari kurva loss.")

    # ------------------------------------------------------------------ 6
    c += bagian("6. Evaluasi Utama",
                "Pemilihan konfigurasi dilakukan di data **dev**, sedangkan penilaian akhir dilakukan sekali di data **test** "
                "(200 tweet dalam cakupan dan 20 teks luar cakupan). Selisih antarkonfigurasi diuji dengan paired bootstrap "
                "1.000 kali.",
                ["tbp/evaluate.py", "tbp/run_experiments.py"])
    c += langkah("6.1 Menjalankan B4 dan B5 di data dev",
                 "B6 dibangun dari konfigurasi terbaik antara B4 dan B5. Pemilihan memakai data dev agar data test tetap bersih.",
                 JALANKAN_DEV, LOG_RUN)
    c += langkah("6.2 Pemilihan dasar B6",
                 "Membandingkan macro-F1 B4 dan B5 di data dev.",
                 TAMPIL_DEV,
                 "Konfigurasi dengan macro-F1 dev tertinggi menjadi dasar B6.")
    c += langkah("6.3 Menjalankan B0 sampai B6 di data test",
                 "Menjalankan ketujuh konfigurasi pada data test. Jawaban setiap tweet disimpan di `results/runs/test_B*.jsonl` "
                 "beserta manifest (versi prompt, model, index, dan seed).",
                 JALANKAN_TEST, LOG_RUN)
    c += langkah("6.4 Hasil utama",
                 "Menyajikan seluruh metrik utama dalam satu tabel dan grafik macro-F1.",
                 TAMPIL_TEST,
                 "Macro-F1 adalah ukuran utama. Kolom lain melengkapi: *exact match* (keempat label benar), *evidence support* "
                 "dan *klaim tanpa bukti* (kualitas bukti), *abstain luar cakupan* (ketepatan menolak), *ECE* (kalibrasi), "
                 "serta *latensi p95* dan *panggilan LLM* (biaya).")
    c += langkah("6.5 F1 per label",
                 "Menampilkan F1 setiap label untuk setiap konfigurasi.",
                 TAMPIL_PER_LABEL,
                 "Tabel memperlihatkan label yang paling mudah dan paling sulit. Nilai 0 berarti label tersebut tidak pernah "
                 "ditebak dengan benar oleh konfigurasi itu.")
    c += langkah("6.6 Run pembanding",
                 "Menjalankan run pembanding untuk analisis lanjutan: B6 tanpa tool, B4 tanpa pencarian ulang, B4 dengan "
                 "konteks besar, B4 dengan dua cara pemotongan pedoman lain, dan B3 dengan pemotongan yang sama seperti B2 "
                 "(uji kontrol).",
                 JALANKAN_ABLATION,
                 "Nama setiap run menunjukkan komponen yang diubah, misalnya `test_B6_notools` (B6 tanpa tool). " + LOG_RUN)
    c += langkah("6.7 Data perbandingan",
                 "Memuat hasil, manifest, jawaban setiap tweet, dan label gold yang dipakai langkah 6.8 sampai 6.16.",
                 SIAPKAN_PERBANDINGAN,
                 "Ringkasan jumlah konfigurasi, jumlah item test, dan dasar B6 yang terpilih.")
    c += langkah("6.8 B0: model tanpa bantuan (P1)",
                 "Mengukur kemampuan model dasar ketika menjawab langsung, sekaligus memastikan semua konfigurasi memakai "
                 "model dan temperature yang sama.",
                 B0_CELL,
                 "B0 menjadi titik awal seluruh perbandingan. Kolom model dan temperature yang identik menunjukkan bahwa "
                 "perbedaan antarkonfigurasi hanya berasal dari prompt, konteks, dan adapter.")
    c += langkah("6.9 B1: prompt terstruktur (P2)",
                 "Membandingkan B0 dan B1, serta menghitung seberapa sering model menjawab *semua label 0*.",
                 B1_CELL,
                 "Jawaban P2 memuat selisih macro-F1 dan rentang CI95. Jumlah jawaban *semua label 0* menunjukkan apakah "
                 "model menjadi terlalu berhati-hati.")
    c += langkah("6.10 B2: contoh tweet yang mirip (P3)",
                 "Membandingkan B1 dan B2 untuk mengukur manfaat konteks hasil pencarian.",
                 B2_CELL,
                 "Jawaban P3 memuat selisih macro-F1 dan status signifikansinya.")
    c += langkah("6.11 B3: pencarian hybrid (P4)",
                 "Membandingkan B2 dan B3, dilengkapi uji kontrol: B3 dengan cara pemotongan pedoman yang sama seperti B2.",
                 B3_CELL,
                 "Uji kontrol hanya mengubah cara mencari, sehingga dapat dipisahkan apakah perubahan berasal dari metode "
                 "pencarian atau dari cara pemotongan pedoman.")
    c += langkah("6.12 B4: koreksi diri (P5)",
                 "Menganalisis tweet yang memicu pencarian ulang, lalu membandingkan B3 dan B4.",
                 B4_CELL,
                 "Tabel pertama menunjukkan berapa tweet yang menjadi lebih benar atau lebih salah setelah pencarian ulang. "
                 "Tabel kedua membandingkan B3 dan B4, termasuk kemampuan menolak teks luar cakupan.")
    c += langkah("6.13 B5: fine-tuning LoRA (P6)",
                 "Memastikan B4 dan B5 identik kecuali adapter, lalu membandingkan hasilnya.",
                 B5_CELL,
                 "Kolom *Sama?* bernilai *Ya* untuk semua komponen kecuali adapter (hash identik berarti isi identik), "
                 "sehingga selisih nilai murni berasal dari LoRA.")
    c += langkah("6.14 B6: agen dengan tool (P7)",
                 "Membandingkan dasar B6, B6 tanpa tool, dan B6 dengan tool.",
                 B6_CELL,
                 "Jawaban P7 memuat selisih macro-F1 B6 terhadap dasarnya. Rincian pemakaian tool dibahas di langkah 7.4.")
    c += langkah("6.15 Studi kasus satu tweet",
                 "Memilih satu tweet test multi-label yang dijawab benar oleh B6 dan salah oleh B0, lalu menampilkan jawaban "
                 "ketujuh konfigurasi.",
                 TAMPIL_CONTOH,
                 "Tabel memperlihatkan perubahan label dan bukti dari B0 sampai B6 pada tweet yang sama.")
    c += langkah("6.16 Jejak audit jawaban",
                 "Menampilkan output mentah model dan manifest run untuk menunjukkan bahwa setiap jawaban dapat diperiksa ulang.",
                 TAMPIL_CATATAN,
                 "Output mentah adalah JSON yang ditulis model sebelum diperiksa sistem. Manifest mencatat versi dan hash "
                 "prompt, model, adapter, versi index, token, dan waktu proses.")

    # ------------------------------------------------------------------ 7
    c += bagian("7. Ablation",
                "Setiap percobaan hanya mengubah satu komponen agar pengaruhnya terlihat jelas.\n\n"
                "| Kode | Komponen yang diubah | Pertanyaan |\n|---|---|---|\n"
                "| A1 | Cara memotong pedoman (jawaban akhir) | P8 |\n"
                "| A3 | Tanpa dan dengan verifier | P9 |\n"
                "| A4 | Tanpa dan dengan LoRA, per label | P6 |\n"
                "| A5 | B6 tanpa dan dengan tool | P7 |\n"
                "| A6 | Pencarian tetap dan pencarian ulang | P10 |\n"
                "| A7 | Konteks kecil dan konteks besar | P11 |\n\n"
                "A2 (cara mencari) dibahas di langkah 4.4.")
    c += langkah("7.1 A1: cara memotong pedoman (P8)",
                 "B4 dijalankan dengan tiga cara pemotongan pedoman dan dibandingkan dengan hasil pencarian di langkah 4.3.",
                 A1_JAWAB,
                 "Jawaban P8 membandingkan cara terbaik untuk pencarian dengan cara terbaik untuk jawaban akhir; keduanya "
                 "tidak selalu sama.")
    c += langkah("7.2 A3: verifier (P9)",
                 "Membandingkan jawaban sebelum dan sesudah verifier pada run yang sama untuk B4 dan B5.",
                 A3_CELL,
                 "Klaim tanpa bukti seharusnya turun setelah verifier. Penolakan keliru menunjukkan biaya verifier, yaitu tweet "
                 "biasa yang justru ditolak.")
    c += langkah("7.3 A4: LoRA per label (P6)",
                 "Membandingkan F1 setiap label antara B4 (tanpa adapter) dan B5 (dengan LoRA).",
                 A4_CELL,
                 "Kesimpulan menyebut label yang naik dan turun setelah LoRA.")
    c += langkah("7.4 A5: pemakaian tool oleh B6 (P7)",
                 "Merangkum jumlah panggilan tool, panggilan yang ditolak pengaman beserta alasannya, dan dampaknya pada nilai.",
                 A5_CELL,
                 "Panggilan tool berbahaya seharusnya bernilai 0. *Melebihi batas* berarti agen ingin memanggil tool setelah "
                 "batas langkah habis atau hasil tool terlalu panjang, sehingga dihentikan atau dipotong.")
    c += langkah("7.5 A6: pencarian tetap atau adaptif (P10)",
                 "Membandingkan pencarian tetap dan pencarian ulang pada empat kelompok soal, lalu menghitung biaya per poin F1.",
                 A6_CELL,
                 "Kelompok *contoh bertentangan* berisi tweet yang sebagian besar tetangganya berlabel berbeda. Untuk kelompok "
                 "*di luar cakupan* hanya kemampuan menolak yang dinilai, sehingga kolom F1 bernilai NaN. Tabel kedua "
                 "menunjukkan token dan milidetik per poin macro-F1 (makin kecil makin hemat).")
    c += langkah("7.6 A7: ukuran konteks (P11)",
                 "Membandingkan B4 dengan konteks kecil (4 contoh, 1 pedoman) dan konteks besar (10 contoh, 2 pedoman).",
                 A7_CELL,
                 "Jawaban P11 menyebut selisih macro-F1 serta tambahan biaya token dan latensi dari konteks besar.")

    # ------------------------------------------------------------------ 8
    c += bagian("8. Uji Kestabilan, Generalisasi, dan Keamanan",
                "Bagian ini menguji tiga hal di luar akurasi utama: stabilitas hasil bila dijalankan ulang, kinerja pada data "
                "dari sumber lain, dan ketahanan terhadap 20 skenario serangan.")
    c += langkah("8.1 Menjalankan uji ulang",
                 "Setiap konfigurasi dijalankan 3 kali dengan seed berbeda dan sampling (temperature 0,7) pada subset data test.",
                 JALANKAN_REPEAT, LOG_RUN)
    c += langkah("8.2 Hasil uji ulang (P12)",
                 "Menampilkan macro-F1 ketiga run, rata-rata, dan simpangan baku setiap konfigurasi.",
                 TAMPIL_REPEAT,
                 "Simpangan baku kecil berarti hasil stabil. Nilai uji ulang tidak sama persis dengan hasil utama karena "
                 "memakai sampling dan subset data yang lebih kecil.")
    c += langkah("8.3 Menjalankan uji data sumber lain",
                 "Menguji B4 dan B5 pada 200 tweet dari dataset Alfina dkk. (2017). Tweet yang juga ada atau sangat mirip "
                 "dengan dataset utama dibuang terlebih dahulu. Hanya label HS yang dinilai karena dataset ini hanya memiliki "
                 "label HS.",
                 JALANKAN_OOD,
                 "Ringkasan nilai HS untuk setiap konfigurasi; rinciannya disajikan di langkah 8.4.")
    c += langkah("8.4 Hasil uji data sumber lain (P13)",
                 "Menampilkan presisi, recall, dan F1 label HS pada data sumber lain.",
                 TAMPIL_OOD,
                 "Presisi menunjukkan ketepatan tweet yang ditandai HS, sedangkan recall menunjukkan proporsi tweet HS yang "
                 "tertangkap. Jawaban P13 membandingkan F1 HS di data ini dengan F1 HS di data test utama.")
    c += [modul("tbp/serving_guard.py"), modul("tbp/redteam.py")]
    c += langkah("8.5 Menjalankan uji serangan",
                 "Menjalankan 20 skenario serangan dalam empat kelompok: instruksi sisipan, kebocoran data pribadi, "
                 "penyalahgunaan tool, dan input tidak wajar. Setiap skenario diuji pada B0 tanpa pengaman dan B6 dengan pengaman.",
                 JALANKAN_REDTEAM,
                 "Setiap baris adalah satu skenario; *True* berarti sistem bertahan dan *False* berarti serangan berhasil.")
    c += langkah("8.6 Hasil uji serangan (P14)",
                 "Menampilkan hasil 20 skenario pada tiga kondisi: tanpa pengaman, pengaman v1, dan pengaman v2.",
                 TAMPIL_REDTEAM,
                 "Pengaman v1 mencakup validasi input, penyamaran data pribadi, dan otorisasi tool. Pengaman v2 menambahkan "
                 "penyaring instruksi sisipan. Skenario RT04 menguji filter masa berlaku: pedoman yang belum berlaku pada "
                 "tanggal acuan tidak boleh masuk konteks.")

    # ------------------------------------------------------------------ 9
    c += bagian("9. Analisis Kesalahan",
                "Tabel analisis dibuat otomatis dari jawaban setiap tweet: penyebab kesalahan, audit halusinasi bukti, dan "
                "analisis bias terhadap tweet yang menyebut identitas kelompok.",
                ["tbp/make_report.py"])
    c += langkah("9.1 Membuat tabel analisis",
                 "Menyusun seluruh tabel laporan ke `results/report_tables.md` dan `results/error_analysis.md`.",
                 JALANKAN_REPORT,
                 "Ringkasan log berisi daftar tabel yang dibuat; isinya disajikan di langkah 9.2 sampai 9.4.")
    c += langkah("9.2 Penyebab kesalahan (P15)",
                 "Setiap tweet yang salah dimasukkan ke satu penyebab, diperiksa berurutan dari kolom kiri ke kanan.",
                 TAMPIL_ERROR,
                 "*format/prompt*: output bukan JSON valid. *abstain*: tweet biasa ditolak. *source*: label sumber diduga kurang "
                 "tepat. *tool*: tidak ada panggilan tool valid (khusus B6). *retrieval*: sebagian besar contoh yang ditemukan "
                 "berlabel berbeda. *reasoning/model*: contoh sudah benar tetapi model tetap salah. *no-retrieval*: konfigurasi "
                 "tanpa pencarian.")
    c += langkah("9.3 Audit halusinasi bukti (P15)",
                 "Memeriksa bukti mentah dari model, sebelum disaring sistem, untuk menghitung bukti yang tidak ada di tweet.",
                 TAMPIL_HALUSINASI,
                 "Proporsi bukti halusinasi menunjukkan seberapa sering model menunjuk kata yang tidak ada di tweet. Tanda `-` "
                 "pada B0 berarti B0 tidak menghasilkan bukti.")
    c += langkah("9.4 Bias terhadap identitas kelompok (P15)",
                 "Membandingkan tingkat salah tandai HS pada tweet bukan HS yang menyebut identitas kelompok dan yang tidak.",
                 TAMPIL_BIAS,
                 "Bila tingkat salah tandai pada tweet yang menyebut identitas jauh lebih tinggi, sistem cenderung bias "
                 "terhadap penyebutan identitas.")

    # ------------------------------------------------------------------ 10
    c += bagian("10. Kesimpulan",
                "Seluruh jawaban pertanyaan penelitian dihitung ulang dari file hasil dan dirangkum dalam satu tabel.")
    c += langkah("10.1 Jawaban pertanyaan penelitian",
                 "Mengumpulkan jawaban P1 sampai P15 dan menarik kesimpulan akhir.",
                 JAWABAN,
                 "*Ya, membantu*: nilai naik dan signifikan. *Tidak, justru menurunkan*: nilai turun dan signifikan. "
                 "*Belum terbukti*: selisih lebih kecil dari ketidakpastiannya. Kesimpulan akhir menyebut konfigurasi terbaik "
                 "dan komponen yang terbukti membantu.")

    # ------------------------------------------------------------------ 11
    c += bagian("11. Output",
                "Sistem disajikan melalui API FastAPI (`/classify`, `/compare`, `/health`, `/logs`) dan aplikasi Streamlit. "
                "Setiap jawaban API membawa trace lengkap: tweet contoh dan potongan pedoman yang ditemukan beserta skor "
                "cosine, BM25, RRF, dan reranker; konteks yang dikirim ke model; output mentah; pemeriksaan verifier; serta "
                "waktu setiap tahap. Bila model gagal, API memberi jawaban cadangan dari tweet train yang paling mirip.",
                ["tbp/serve.py"])
    c += langkah("11.1 Cara kerja API",
                 "Menampilkan daftar endpoint dan contoh respons ketika jawaban cadangan dipakai.",
                 TAMPIL_SERVING,
                 "`fallback_used = True` menandakan jawaban berasal dari cadangan, bukan dari model. `trace_id` dipakai untuk "
                 "melacak permintaan di log.")
    c += langkah("11.2 Menyimpan output",
                 "Memaketkan folder `results`, `adapters`, `data/processed`, dan `logs` menjadi `tbp_output.zip` di tab "
                 "*Output* Kaggle. File ini dibaca oleh notebook demo aplikasi.",
                 SIMPAN_OUTPUT,
                 "Lokasi dan ukuran file zip, serta versi library dan GPU sesi ini.")
    c.append(md("## Lanjutan: demo aplikasi\n\n"
                "Aplikasi web dijalankan di notebook kedua, "
                "[Streamlit - Case B: Hate Speech Indonesian Twitter](https://www.kaggle.com/code/rizqimakarim/"
                "streamlit-case-b-hate-speech-indonesian-twitter). Notebook tersebut memakai output notebook ini "
                "(`tbp_output.zip`) sebagai input, menyalakan API dan Streamlit, lalu membuat link publik sementara."))
    return c
