"""Generator notebook proyek (satu-satunya notebook Kaggle).

Notebook menjelaskan proses lengkap, dari import library sampai output akhir dan demo aplikasi, lalu menjawab
pertanyaan eksperimen P1 sampai P15. Setiap langkah memakai pola yang sama:
  1. sel teks sebelum kode: tujuan langkah dan apa yang dikerjakan sel;
  2. sel kode yang diawali komentar "# Tujuan:";
  3. sel teks sesudah kode: cara membaca output.

Dua mode (diatur di sel Pengaturan notebook):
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


def langkah(judul, tujuan, cara, src, output=None, hide_output=False):
    """Satu langkah notebook: teks tujuan, sel kode, lalu teks cara membaca output."""
    sel = [md(f"### {judul}\n\n**Tujuan:** {tujuan}\n\n**Yang dikerjakan sel di bawah:**\n\n{cara}"),
           code(src, hide_output=hide_output)]
    if output:
        sel.append(md(f"**Cara membaca output di atas:**\n\n{output}"))
    return sel


# Isi singkat setiap modul, dipakai sebagai komentar tujuan di sel %%writefile.
ISI_MODUL = {
    "tbp/config.py": "pengaturan bersama semua modul: lokasi folder, 4 label, nama model, seed, dan budget retrieval.",
    "tbp/textutil.py": "fungsi pengolah teks: pembersihan tweet, normalisasi kata slang (kamus alay), "
                       "deteksi teks di luar cakupan, dan pengecekan span bukti.",
    "tbp/data_prep.py": "persiapan data: pembersihan, buang duplikat, split terkunci, teks di luar cakupan, "
                        "corpus retrieval, dan qrels.",
    "tbp/retrieval.py": "pencarian bukti: BM25, dense (multilingual-e5-small), fusion RRF, reranker, "
                        "serta filter metadata dan versi pedoman.",
    "tbp/llm.py": "pemanggil model Qwen2.5-0.5B-Instruct: batching, adapter LoRA opsional, catatan token dan latensi.",
    "tbp/prompts.py": "daftar prompt berversi dan ber-hash, serta format output JSON yang sama untuk B0 sampai B6.",
    "tbp/pipelines.py": "alur konfigurasi B0 sampai B5 (retrieval, cek kecukupan bukti, retry, verifier, abstain).",
    "tbp/agent.py": "alur B6: dasar terpilih ditambah tool terbatas, otorisasi, cek versi pedoman, dan batas langkah.",
    "tbp/evaluate.py": "fungsi metrik: F1 multi-label, abstain, evidence support, kalibrasi (ECE), biaya, "
                       "retrieval, dan bootstrap CI.",
    "tbp/run_experiments.py": "penjalan eksperimen per tahap (retrieval, dev, test, ablation, repeat, OOD); "
                              "menyimpan output mentah per item dan manifest setiap run.",
    "tbp/train_lora.py": "training adapter LoRA untuk B5 (hanya memakai data train).",
    "tbp/serving_guard.py": "pengaman lapisan serving: sanitasi input, filter instruksi sisipan, dan penyamaran data pribadi.",
    "tbp/redteam.py": "20 skenario serangan dan perbandingan baseline B0 dengan B6 yang diberi pengaman.",
    "tbp/make_report.py": "pembuat tabel laporan, analisis kesalahan, audit halusinasi, dan analisis bias.",
    "tbp/serve.py": "API FastAPI untuk demo: endpoint klasifikasi dan perbandingan, log JSONL, trace, dan fallback.",
    "app_streamlit.py": "tampilan Streamlit 4 tab yang dibuka saat demo di bagian 15.",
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
#
# DEMO_MENIT
#   Lama link demo (bagian 15) tetap hidup bila notebook dijalankan lewat Save Version (mode Batch).
#   Isi 0 bila hanya ingin uji otomatis tanpa demo. Pada mode interaktif (Run All di editor),
#   demo hidup terus sampai tombol Stop ditekan.
JALANKAN_ULANG = False
DEMO_MENIT = 60

print("Mode:", "JALANKAN ULANG dari nol" if JALANKAN_ULANG else "HASIL RESMI (tanpa melatih ulang)", "| DEMO_MENIT =", DEMO_MENIT)
'''

PASANG_LIBRARY = r'''# Tujuan: memasang library dengan versi yang dikunci agar hasil dapat diulang (output pemasangan disembunyikan).
!pip install -q transformers==5.23.0 peft==0.22.0 accelerate==1.16.0 sentence-transformers==6.3.0 rank-bm25==0.2.2 matplotlib streamlit==1.67.0 altair==6.3.0 fastapi uvicorn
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

CARI_PROYEK = r'''# Tujuan: menyalin folder proyek dari dataset Kaggle ke /kaggle/working. Folder dataset hanya bisa dibaca,
#         padahal hasil eksperimen, log, dan output perlu ditulis.
FOLDER_KERJA = "/kaggle/working/tbp_project"


def cari_proyek():
    """Mencari folder proyek di /kaggle/input. Kaggle biasanya sudah mengekstrak zip dataset; bila belum, zip diekstrak sendiri."""
    hasil = glob.glob("/kaggle/input/**/tbp/config.py", recursive=True)
    hasil.sort(key=lambda h: "/datasets/" not in h)            # utamakan dataset, bukan output notebook lain
    if hasil:
        return os.path.dirname(os.path.dirname(hasil[0]))
    zips = glob.glob("/kaggle/input/**/tbp_project.zip", recursive=True)
    if zips:
        zipfile.ZipFile(zips[0]).extractall("/kaggle/tmp_extract")
        return "/kaggle/tmp_extract/tbp_project"
    raise FileNotFoundError("Dataset proyek tidak ditemukan. Tambahkan dataset "
                            "'Case B: Multi-label Hate Speech Indonesian Twitter' lewat Add Input.")


SUMBER = cari_proyek()
if not os.path.exists(FOLDER_KERJA):
    shutil.copytree(SUMBER, FOLDER_KERJA)
os.chdir(FOLDER_KERJA)
print("Sumber proyek (dataset, hanya baca):", SUMBER)
print("Folder kerja (bisa ditulis)        :", os.getcwd())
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
JALANKAN_DATA = r'''# Tujuan: menjalankan persiapan data (langkah 1 sampai 5 pada penjelasan bagian 1).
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

SIAPKAN_PERBANDINGAN = r'''# Tujuan: memuat data yang dipakai bersama oleh langkah 6.6 sampai 6.12.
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
recall10 = {r: np.round(a2_hasil[r]["recall@10"], 3) for r in ("dense", "hybrid", "hybrid_rerank")}   # pembulatan sama dengan langkah 4.3
teks = (f"**Jawaban P4:** {arti_selisih(selisih('B3-B2'), 'lebih baik')} Pada pengukuran pencarian (langkah 4.3), recall@10 dense "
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
teks = (f"**Jawaban P8:** untuk pencarian, cara potong terbaik adalah **{terbaik_cari}** (langkah 4.2). "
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
print("Demo langsung      : bagian 15 notebook ini")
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


def kuras(f):
    """Membaca sisa log cloudflared agar pipe tidak penuh (tunnel bisa macet bila pipe penuh)."""
    for _ in f:
        pass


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
    try:
        kode_http = urllib.request.urlopen(url, timeout=60).status if url else None
    except Exception as e:
        kode_http = f"error: {e}"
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

## Apa yang dibuat

Sistem ini membaca satu tweet berbahasa Indonesia, lalu menjawab empat pertanyaan ya atau tidak (1 = ya, 0 = tidak):

| Label | Pertanyaan yang dijawab sistem |
|---|---|
| HS | Apakah tweet ini ujaran kebencian? |
| Abusive | Apakah tweet ini memakai bahasa kasar? |
| HS_Individual | Apakah ujaran kebencian itu menyasar satu orang? |
| HS_Group | Apakah ujaran kebencian itu menyasar kelompok? |

Selain label, sistem menunjukkan **bukti**, yaitu kata di tweet yang menjadi alasan jawaban. Sistem juga boleh
**menolak menjawab (abstain)** bila teksnya bukan tweet yang bisa dinilai, misalnya bahasa asing, potongan kode, atau teks kosong.

Ada tujuh versi sistem, **B0 sampai B6**. Semuanya memakai model bahasa yang sama, **Qwen2.5-0.5B-Instruct**, dan setiap
versi menambah satu kemampuan dari versi sebelumnya. Dengan begitu, pengaruh setiap tambahan bisa diukur.

| Versi | Yang ditambahkan |
|---|---|
| B0 | Model langsung menjawab, tanpa contoh dan tanpa pencarian |
| B1 | Prompt terstruktur: definisi label, beberapa contoh tetap, dan aturan abstain |
| B2 | Pencarian sederhana (dense): tweet train yang mirip ikut dikirim ke model |
| B3 | Pencarian hybrid: BM25 + dense + penggabungan + reranker + filter |
| B4 | Koreksi diri: cek kecukupan bukti, pencarian ulang, verifier, dan abstain |
| B5 | B4 ditambah adapter LoRA hasil fine-tuning |
| B6 | Versi terbaik antara B4 dan B5 (dipilih di data dev), ditambah tool terbatas dan pengaman (agen) |

**Data:** Ibrohim & Budi (2019), *Multi-label Hate Speech and Abusive Language Detection in Indonesian Twitter*, ALW3 @ ACL
([paper](https://aclanthology.org/W19-3506/)), 13.169 tweet, lisensi CC BY-NC-SA 4.0. Untuk uji pada data dari sumber lain
dipakai dataset Alfina dkk. (2017).

## Pertanyaan yang dijawab notebook ini

| No | Pertanyaan | Dijawab di langkah |
|---|---|---|
| P1 | Seberapa baik model dasar bila langsung menjawab tanpa bantuan? | 6.6 |
| P2 | Apakah prompt terstruktur membantu? | 6.7 |
| P3 | Apakah tweet contoh yang mirip (retrieval) membantu? | 6.8 |
| P4 | Apakah pencarian hybrid lebih baik daripada pencarian dense saja? | 4.3 dan 6.9 |
| P5 | Apakah koreksi diri (cek bukti, pencarian ulang, verifier, abstain) membantu? | 6.10 |
| P6 | Apakah fine-tuning LoRA membantu? | 6.11 dan 7.3 |
| P7 | Apakah agen dengan tool membantu dibanding dasarnya? | 6.12 dan 7.4 |
| P8 | Cara memotong pedoman label mana yang terbaik? | 4.2 dan 7.1 |
| P9 | Apakah verifier mengurangi klaim tanpa bukti? | 7.2 |
| P10 | Apakah pencarian ulang (adaptif) sepadan dengan biayanya? | 7.5 |
| P11 | Apakah konteks yang lebih panjang membuat jawaban lebih baik? | 7.6 |
| P12 | Apakah hasil tetap stabil bila dijalankan ulang? | 8.2 |
| P13 | Apakah sistem tetap bekerja pada tweet dari sumber lain? | 9.2 |
| P14 | Apakah sistem tahan terhadap serangan? | 10.2 |
| P15 | Di mana sistem masih salah, apakah ada bukti halusinasi, dan apakah ada bias? | 11.2 sampai 11.4 |

Semua jawaban dikumpulkan lagi dalam satu tabel di **bagian 13**.

## Cara membaca notebook ini

Setiap langkah ditulis dengan pola yang sama:
1. **Teks sebelum sel kode**: tujuan langkah dan apa yang dikerjakan sel.
2. **Sel kode**: baris pertamanya komentar `# Tujuan:`.
3. **Teks sesudah sel kode**: cara membaca output.

Semua angka dibaca langsung dari file hasil (`results/`, `adapters/`, `data/processed/`), tidak diketik manual.
Kode lengkap setiap modul ada di sel yang disembunyikan; klik **Show code** untuk membukanya.

## Istilah penting

| Istilah | Arti sederhana |
|---|---|
| Train, dev, test | Tiga bagian data. Train untuk belajar dan bahan contoh, dev untuk memilih pengaturan, test untuk nilai akhir. |
| Test terkunci | Data test dikunci dengan sidik jari SHA-256 dan hanya dipakai untuk penilaian akhir, agar tidak ada kebocoran. |
| Dalam / di luar cakupan | Tweet biasa yang harus dinilai / teks yang bukan tweet berbahasa Indonesia dan harus ditolak. |
| Retrieval (pencarian) | Mencari teks pendukung (tweet mirip dan pedoman label) sebelum model menjawab. |
| RAG | Retrieval-Augmented Generation: hasil pencarian ikut dikirim ke model sebagai bahan jawaban. |
| Qrels | Kunci jawaban pencarian: daftar bagian pedoman yang memang relevan untuk setiap tweet. |
| LoRA | Cara melatih model secara hemat: hanya menambah sedikit bobot baru (adapter) tanpa mengubah model asli. |
| Abstain | Sistem sengaja tidak menjawab karena teks di luar cakupan atau buktinya bertentangan. |
| F1, macro-F1 | Nilai ketepatan 0 sampai 1. Macro-F1 adalah rata-rata F1 dari 4 label dan menjadi nilai utama; makin tinggi makin baik. |
| Evidence support | Proporsi bukti yang benar-benar ada di tweet. |
| Ablation | Percobaan yang hanya mengubah satu bagian sistem untuk melihat pengaruh bagian itu. |
| CI95 (bootstrap) | Rentang ketidakpastian sebuah selisih. Bila rentangnya tidak melewati 0, selisih itu signifikan (bukan kebetulan). |
| OOD | Out-of-domain: data dari sumber lain, untuk menguji apakah sistem tetap bekerja di luar data latih. |
| Red-team | Uji serangan: mencoba membuat sistem berperilaku salah, misalnya lewat instruksi yang disisipkan di dalam teks. |
| Latensi p95 | Waktu respons yang tidak dilampaui oleh 95% permintaan. |
| ECE | Ukuran kalibrasi: seberapa cocok skor keyakinan sistem dengan kenyataan; makin kecil makin baik. |

## Cara menjalankan
1. Panel kanan: **Accelerator = GPU T4**, **Internet = On**.
2. **Input:** dataset *Case B: Multi-label Hate Speech Indonesian Twitter*.
3. Atur mode di sel **Pengaturan** (langkah 0.1), lalu pilih salah satu:
   - **Run All** di editor (mode interaktif): link demo di bagian 15 hidup sampai tombol Stop ditekan.
   - **Save Version** (mode Batch): berjalan di server Kaggle; link demo hidup selama `DEMO_MENIT` menit, lalu sesi berhenti sendiri.

## Daftar isi
| Bagian | Isi |
|---|---|
| 0 | Persiapan: pengaturan, library, folder kerja, fungsi bantu |
| 1 | Data: sumber, pembagian data, kunci jawaban pencarian |
| 2 | Kode sistem B0 sampai B6 |
| 3 | Training LoRA untuk B5 |
| 4 | Kualitas pencarian (A1 dan A2) |
| 5 | Memilih dasar B6 di data dev |
| 6 | Hasil utama B0 sampai B6 di data test |
| 7 | Ablation A1, A3 sampai A7 |
| 8 | Uji ulang (kestabilan hasil) |
| 9 | Uji pada data dari sumber lain (OOD) |
| 10 | Uji serangan (red-team) |
| 11 | Analisis kesalahan, halusinasi bukti, dan bias |
| 12 | API dan aplikasi |
| 13 | Jawaban semua pertanyaan |
| 14 | Menyimpan output |
| 15 | Demo aplikasi dengan link publik |
"""

LOG_RUN = ("- *macroF1* dan *microF1*: nilai F1 (makin tinggi makin baik).\n"
           "- *evid*: evidence support.\n"
           "- *oos_abst*: proporsi teks di luar cakupan yang ditolak dengan benar.\n"
           "- *p95*: latensi p95 dalam milidetik.")


def build():
    c = [md(JUDUL)]

    # ------------------------------------------------------------------ 0. persiapan
    c.append(md("## 0. Persiapan\n\n"
                "Bagian ini menyiapkan semua yang dibutuhkan sebelum proses utama: memilih mode, memasang dan memuat library, "
                "menyalin proyek ke folder kerja, menyiapkan fungsi bantu, dan menyiapkan folder hasil."))
    c += langkah(
        "0.1 Pengaturan",
        "memilih cara notebook dijalankan. Hanya sel ini yang perlu diubah.",
        "- `JALANKAN_ULANG = False` (bawaan): memakai hasil run resmi di GPU T4 yang tersimpan di dataset. Tahap berat "
        "(training dan eksperimen) tidak diulang, tetapi semua tabel dan grafik tetap dihitung dari file hasil. Sekitar 10 menit.\n"
        "- `JALANKAN_ULANG = True`: seluruh proses dihitung ulang dari nol, sekitar 80 menit di GPU T4.\n"
        "- `DEMO_MENIT`: berapa menit link demo tetap hidup bila notebook dijalankan lewat *Save Version*.",
        PENGATURAN,
        "Satu baris yang menyebut mode yang sedang dipakai, misalnya `Mode: HASIL RESMI (tanpa melatih ulang) | DEMO_MENIT = 60`.")
    c += langkah(
        "0.2 Memasang library",
        "memasang library dengan versi yang dikunci, agar hasilnya sama setiap kali dijalankan.",
        "Memasang `transformers` (model bahasa), `peft` (LoRA), `accelerate`, `sentence-transformers` (pencarian dense dan reranker), "
        "`rank-bm25` (pencarian BM25), `matplotlib` (grafik), serta `streamlit`, `altair`, `fastapi`, dan `uvicorn` (aplikasi demo). "
        "Output pemasangan disembunyikan karena panjang dan tidak perlu dibaca.",
        PASANG_LIBRARY, hide_output=True)
    c += langkah(
        "0.3 Import library",
        "memuat semua library yang dipakai notebook, lalu mengecek GPU.",
        "Library bawaan Python (file, folder, proses) dimuat lebih dulu, lalu library data (`numpy`, `pandas`), grafik "
        "(`matplotlib`), dan model (`torch`, `transformers`, `peft`). Setelah itu versi library dan nama GPU dicetak.",
        IMPORT_LIBRARY,
        "- **Python, PyTorch, Transformers, PEFT**: versi library yang terpasang.\n"
        "- **GPU**: nama GPU yang aktif. Di Kaggle seharusnya tertulis **Tesla T4**. Bila tertulis *tidak terdeteksi*, "
        "aktifkan GPU T4 di panel kanan, lalu jalankan ulang notebook.")
    c += langkah(
        "0.4 Menyalin proyek ke folder kerja",
        "menyiapkan folder kerja. Folder dataset di Kaggle hanya bisa dibaca, sedangkan hasil, log, dan output perlu ditulis.",
        "Mencari folder proyek di `/kaggle/input`, menyalinnya ke `/kaggle/working/tbp_project`, lalu menjadikannya folder aktif. "
        "Semua path di sel berikutnya dihitung dari folder ini.",
        CARI_PROYEK,
        "- **Sumber proyek**: lokasi proyek di dataset.\n"
        "- **Folder kerja**: lokasi tempat notebook bekerja dan menyimpan hasil.")
    c += langkah(
        "0.5 Fungsi bantu",
        "menyiapkan fungsi kecil yang dipakai berulang, supaya sel-sel berikutnya pendek.",
        "| Fungsi | Kegunaan |\n|---|---|\n"
        "| `tampilkan` | Menampilkan teks berformat (tebal, tabel) sebagai output |\n"
        "| `baca_json`, `baca_jsonl` | Membaca file hasil |\n"
        "| `selisih`, `arti_selisih` | Mengambil selisih macro-F1 dua versi, lalu menerjemahkannya menjadi kalimat: "
        "*Ya, membantu*, *Tidak, justru menurunkan*, atau *Belum terbukti* |\n"
        "| `versi_terbaik` | Mencari versi dengan macro-F1 tertinggi di data test |\n"
        "| `baca_tabel_md` | Membaca tabel dari file laporan Markdown |\n"
        "| `jalankan_tahap` | Menjalankan satu tahap proyek |\n\n"
        "**Cara kerja `jalankan_tahap`.** Pada mode hasil resmi, tahap berat tidak dijalankan ulang; sel hanya mencetak lama "
        "tahap itu pada run resmi dan ringkasan lognya. Pada mode jalankan ulang, tahap benar-benar dijalankan dan lognya "
        "disimpan di folder `logs/`.",
        FUNGSI_BANTU,
        "Daftar nama fungsi yang sudah siap dipakai.")
    c += langkah(
        "0.6 Menyiapkan folder hasil",
        "menyiapkan folder hasil sesuai mode yang dipilih.",
        "- Mode hasil resmi: hasil run resmi (data olahan, hasil eksperimen, adapter LoRA, log) disalin dari dataset.\n"
        "- Mode jalankan ulang: folder hasil dikosongkan agar semua angka dihitung dari nol.",
        SIAPKAN_HASIL,
        "- **Waktu run resmi** dan **GPU run resmi**: kapan dan di GPU apa hasil resmi dibuat.\n"
        "- **Lama run resmi**: total waktu notebook saat run resmi.\n"
        "- **Jumlah file**: banyaknya file hasil yang dipulihkan.\n\n"
        "Pada mode jalankan ulang, yang tampil hanya satu kalimat bahwa folder hasil dikosongkan.")

    # ------------------------------------------------------------------ 1. data
    c.append(md("## 1. Data\n\n"
                "Sebelum sistem bisa diuji, data perlu dibersihkan dan dibagi. Langkah persiapan data:\n"
                "1. Membersihkan tweet dan membuang duplikat, baik yang persis sama maupun yang hampir sama.\n"
                "2. Membagi data menjadi **train**, **dev**, dan **test** dengan proporsi label yang seimbang. Data test dikunci "
                "dan hanya dipakai untuk nilai akhir.\n"
                "3. Menambahkan teks di luar cakupan (bahasa asing, kode, teks kosong) yang harus ditolak sistem.\n"
                "4. Membuat corpus pencarian: tweet train berlabel ditambah pedoman label dalam dua versi.\n"
                "5. Membuat kunci jawaban pencarian (qrels): bagian pedoman yang relevan untuk setiap tweet dev dan test.\n\n"
                "Kode untuk bagian ini ada di sel tersembunyi di bawah (klik *Show code* untuk membuka). Output sel tersembunyi "
                "hanya tulisan *Writing* atau *Overwriting*, artinya file kode berhasil ditulis.\n\n"
                "| File | Isi |\n|---|---|\n"
                "| `tbp/config.py` | Pengaturan bersama: lokasi folder, 4 label, nama model, seed |\n"
                "| `tbp/textutil.py` | Pembersihan teks, normalisasi kata slang (kamus alay), deteksi teks di luar cakupan |\n"
                "| `tbp/data_prep.py` | Seluruh langkah persiapan data di atas |"))
    c += [modul("tbp/config.py"), modul("tbp/textutil.py"), modul("tbp/data_prep.py")]
    c += langkah(
        "1.1 Menjalankan persiapan data",
        "menjalankan langkah 1 sampai 5 di atas.",
        "Memanggil `jalankan_tahap(\"tbp.data_prep\")`. Hasilnya disimpan di folder `data/processed/`: file train, dev, test, "
        "corpus, qrels, dan `split_manifest.json` (berisi sidik jari SHA-256 setiap bagian data).",
        JALANKAN_DATA,
        "Baris pertama menyebut lama tahap ini pada run resmi. Log tahap ini berisi data dan tabel, jadi isinya ditampilkan "
        "dengan rapi di langkah 1.2 sampai 1.4.")
    c += langkah(
        "1.2 Sumber data dan corpus",
        "melihat dari mana data berasal dan apa isi corpus yang dipakai untuk pencarian.",
        "Membaca daftar sumber data (`source_register.json`), menghitung jumlah dokumen corpus, menghitung potongan pedoman "
        "label untuk tiga cara memotong, lalu menampilkan tiga contoh isi corpus.",
        CEK_CORPUS,
        "- **Tabel pertama**: daftar sumber data. Kolom *SHA-256* adalah sidik jari file. Bila isi file berubah, sidik jarinya "
        "ikut berubah, sehingga bisa dipastikan file yang dipakai sama. Kolom *Dipakai untuk* menjelaskan peran setiap sumber.\n"
        "- **Jumlah dokumen corpus**: banyaknya tweet train berlabel yang bisa dicari sistem sebagai contoh.\n"
        "- **Jumlah potongan pedoman**: pedoman label dipotong dengan tiga cara (*fixed*, *heading*, *hierarchical*). "
        "Ketiganya dibandingkan di langkah 4.2 dan 7.1.\n"
        "- **Tabel terakhir**: tiga contoh isi corpus, yaitu teks tweet, labelnya, sumber, dan versi.")
    c += langkah(
        "1.3 Pembagian data dan pembersihan duplikat",
        "memastikan pembagian data jelas dan tidak ada tweet yang bocor dari train ke dev atau test.",
        "Membaca `split_manifest.json`, lalu menampilkan jumlah item di setiap bagian data dan hasil pembersihan duplikat.",
        CEK_SPLIT,
        "- **Tabel pertama**: jumlah item di train, dev, dan test. *Tweet biasa* adalah tweet yang harus dinilai; "
        "*teks di luar cakupan* adalah teks yang seharusnya ditolak. Kolom *SHA-256* adalah sidik jari setiap bagian data; "
        "bila isinya berubah satu karakter saja, sidik jarinya berubah.\n"
        "- **Tabel kedua**: hasil pembersihan data. Baris terakhir harus 0, artinya tidak ada tweet dev atau test yang sama "
        "persis dengan tweet train.")
    c += langkah(
        "1.4 Kunci jawaban pencarian (qrels)",
        "melihat kunci jawaban pencarian yang dipakai untuk menilai kualitas pencarian di bagian 4.",
        "Membaca `qrels.jsonl`, menampilkan satu contoh untuk setiap bagian pedoman, lalu menghitung berapa tweet test yang "
        "punya kunci jawaban.",
        CEK_QRELS,
        "**Tabel** (satu contoh untuk setiap bagian pedoman):\n"
        "- *ID tweet*: tweet yang dicari bahan pendukungnya.\n"
        "- *Bagian pedoman yang relevan*: bagian pedoman yang seharusnya ditemukan. Tweet berlabel positif diarahkan ke bagian "
        "label itu (misalnya `HS`), tweet netral ke bagian `NONE`, dan teks di luar cakupan ke bagian `SCOPE`.\n"
        "- *Tingkat relevansi*: 2 = sangat relevan, 1 = relevan.\n"
        "- *Punya jawaban*: `False` berarti teks di luar cakupan.\n\n"
        "**Baris di bawah tabel:**\n"
        "- *Aturan pembuatan qrels*: qrels dibuat otomatis dari label data dengan aturan ini, jadi sama untuk semua tweet.\n"
        "- *Jumlah per bagian*: banyaknya qrels untuk setiap bagian pedoman. Satu tweet bisa punya beberapa qrels bila labelnya lebih dari satu.\n"
        "- Tiga baris terakhir: jumlah qrels, persentase tweet test dalam cakupan yang punya qrels (seharusnya 100%), dan jumlah "
        "teks test di luar cakupan.")

    # ------------------------------------------------------------------ 2. kode sistem
    c.append(md("## 2. Kode sistem B0 sampai B6\n\n"
                "Bagian ini hanya menulis file kode sistem ke folder kerja; belum ada yang dijalankan. Ketujuh versi memakai model "
                "dasar yang sama (Qwen2.5-0.5B-Instruct), cara menjawab yang sama (greedy, tidak acak), dan format jawaban JSON "
                "yang sama. Jadi perbedaan nilai nanti hanya berasal dari bagian yang ditambahkan.\n\n"
                "Kode setiap file ada di sel tersembunyi di bawah:\n\n"
                "| File | Isi |\n|---|---|\n"
                "| `tbp/retrieval.py` | Pencarian: BM25, dense (multilingual-e5-small), penggabungan RRF, reranker, filter metadata dan versi pedoman |\n"
                "| `tbp/llm.py` | Pemanggil model Qwen: batching, adapter LoRA opsional, pencatatan token dan waktu |\n"
                "| `tbp/prompts.py` | Daftar prompt berversi dan format jawaban yang sama untuk B0 sampai B6 |\n"
                "| `tbp/pipelines.py` | Alur B0 sampai B5: pencarian, cek kecukupan bukti, pencarian ulang, verifier, abstain |\n"
                "| `tbp/agent.py` | Alur B6: tool dengan otorisasi, cek versi pedoman, dan batas langkah |\n"
                "| `tbp/evaluate.py` | Perhitungan nilai: F1, abstain, evidence support, kalibrasi (ECE), biaya, kualitas pencarian, bootstrap |\n"
                "| `tbp/run_experiments.py` | Penjalan eksperimen per tahap; menyimpan jawaban setiap tweet dan catatan (manifest) setiap run |"))
    c += [modul("tbp/retrieval.py"), modul("tbp/llm.py"), modul("tbp/prompts.py"), modul("tbp/pipelines.py"),
          modul("tbp/agent.py"), modul("tbp/evaluate.py"), modul("tbp/run_experiments.py")]

    # ------------------------------------------------------------------ 3. LoRA
    c.append(md("## 3. Training LoRA untuk B5\n\n"
                "B5 adalah B4 yang modelnya dilatih secara hemat dengan **LoRA**. LoRA tidak mengubah bobot model asli; LoRA hanya "
                "menambahkan sedikit bobot baru (adapter) yang dilatih. Data latih hanya diambil dari **train**, dengan format "
                "prompt yang sama seperti B4. Yang dipelajari model adalah label yang benar beserta contoh bukti dari daftar kata "
                "khas setiap label (dibuat dari data train).\n\n"
                "Kode training ada di sel tersembunyi `tbp/train_lora.py`."))
    c.append(modul("tbp/train_lora.py"))
    c += langkah(
        "3.1 Melatih LoRA",
        "melatih adapter LoRA untuk B5 (sekitar 30 menit di GPU T4).",
        "Memanggil `jalankan_tahap(\"tbp.train_lora\")`. Hasilnya: folder `adapters/lora_b5/` (bobot adapter) dan "
        "`adapters/lora_b5_training_log.json` (catatan training).",
        JALANKAN_LORA,
        "Ringkasan log training:\n"
        "- Baris `{'step': ..., 'train_loss': ..., 'lr': ...}`: loss saat latihan dan learning rate setiap 10 step. Loss makin "
        "kecil berarti model makin cocok dengan data latih.\n"
        "- Baris `{'step': ..., 'val_loss': ..., 'dev_loss': ...}`: loss pada data pemeriksaan setiap 50 step (grafiknya di langkah 3.2).\n"
        "- Baris terakhir: lama training (detik), puncak memori GPU (GB), dan ukuran adapter (byte).")
    c += langkah(
        "3.2 Hasil training",
        "memeriksa pengaturan training, sumber daya yang dipakai, dan apakah model mengalami overfitting.",
        "Membaca catatan training, menampilkan tabel pengaturan, menggambar kurva loss, lalu menarik kesimpulan dari kurva itu.",
        TAMPIL_LORA,
        "- **Tabel**: pengaturan LoRA (r, alpha, dropout), bagian model yang diberi adapter, jumlah data latih, jumlah parameter "
        "yang dilatih (persentasenya sangat kecil dibanding seluruh model), GPU, lama training, memori GPU, dan ukuran adapter.\n"
        "- **Grafik**: garis biru adalah loss pada sebagian data train yang disisihkan (val), garis oranye adalah loss pada data "
        "dev. Bila kedua garis turun lalu mendatar, model belajar tanpa overfitting. Bila garis dev naik lagi, itu tanda overfitting.\n"
        "- **Kesimpulan** di bawah grafik dihitung otomatis dari kurva.\n"
        "- **Isi folder adapter**: file adapter yang dipakai B5.")

    # ------------------------------------------------------------------ 4. pencarian
    c.append(md("## 4. Kualitas pencarian (A1 dan A2)\n\n"
                "Sebelum melihat jawaban model, kualitas pencarian diukur lebih dulu dengan kunci jawaban (qrels) yang sama untuk "
                "semua varian, sehingga perbandingannya adil.\n"
                "- **A1 (cara memotong pedoman):** potongan tetap (*fixed*), per judul bagian (*heading*), atau bertingkat (*hierarchical*).\n"
                "- **A2 (cara mencari):** *dense* (kemiripan makna), *BM25* (kesamaan kata), *hybrid* (gabungan keduanya), dan "
                "*hybrid + reranker* (hasil hybrid diurutkan ulang oleh model lain).\n\n"
                "Ukuran yang dipakai:\n"
                "- **Recall@5 / Recall@10**: dari semua bagian pedoman yang relevan, berapa yang ikut muncul di 5 atau 10 hasil teratas.\n"
                "- **nDCG@10 dan MRR@10**: seberapa tinggi posisi hasil yang relevan di urutan hasil.\n\n"
                "Semua ukuran bernilai 0 sampai 1; makin tinggi makin baik."))
    c += langkah(
        "4.1 Menjalankan pengukuran pencarian",
        "menjalankan pengukuran pencarian untuk A1 dan A2.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"retrieval\")`. Hasilnya disimpan di bagian `retrieval` pada "
        "`results/results.json`.",
        JALANKAN_RETRIEVAL,
        "Ringkasan log hanya berisi tanda mulai dan selesai tahap beserta lamanya (detik). Angka hasilnya ditampilkan di "
        "langkah 4.2 dan 4.3.")
    c += langkah(
        "4.2 A1: cara memotong pedoman",
        "menjawab **P8** dari sisi pencarian: cara memotong pedoman mana yang paling mudah ditemukan?",
        "Menampilkan tabel A1 dari file hasil. Ketiga cara memakai pencarian yang sama (hybrid + reranker); yang berbeda hanya "
        "cara memotong pedoman.",
        TAMPIL_A1_CARI,
        "- Setiap baris adalah satu cara memotong pedoman.\n"
        "- *recall@5*, *recall@10*, *ndcg@10*, *mrr@10*: kualitas pencarian (makin tinggi makin baik).\n"
        "- *top5_relevant_frac*: proporsi 5 hasil teratas yang relevan.\n"
        "- *ctx_chars_top5*: panjang teks 5 hasil teratas (karakter), yaitu beban konteks yang dikirim ke model.\n"
        "- *n_chunks*: jumlah potongan pedoman. *index_chars*: total panjang teks yang disimpan di index.\n\n"
        "**Jawaban** di bawah tabel dihitung otomatis. Pengaruh cara memotong terhadap jawaban akhir model dilihat lagi di langkah 7.1.")
    c += langkah(
        "4.3 A2: cara mencari",
        "menjawab **P4** dari sisi pencarian: apakah pencarian hybrid lebih baik daripada dense saja?",
        "Menampilkan tabel A2 dari file hasil. Keempat cara mencari dinilai dengan kunci jawaban yang sama.",
        TAMPIL_A2,
        "- Setiap baris adalah satu cara mencari.\n"
        "- *example_label_precision@5*: dari 5 tweet contoh teratas, berapa bagian yang labelnya sama dengan tweet yang sedang "
        "dinilai. Angka ini penting karena contoh dengan label yang sama lebih membantu model.\n"
        "- *ms* dan *p95_ms*: waktu pencarian rata-rata dan p95 (milidetik).\n\n"
        "**Jawaban** di bawah tabel menyebut cara mencari dengan recall terbaik dan dengan ketepatan label contoh terbaik.")

    # ------------------------------------------------------------------ 5. dev
    c.append(md("## 5. Memilih dasar B6 di data dev\n\n"
                "B6 dibangun di atas versi terbaik antara B4 dan B5. Pemilihan dilakukan di data **dev**, bukan test, agar data "
                "test tetap bersih dan nilai akhirnya jujur."))
    c += langkah(
        "5.1 Menjalankan B4 dan B5 di data dev",
        "menjalankan B4 dan B5 pada data dev.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"dev\")`.",
        JALANKAN_DEV,
        "Setiap baris `[dev_B4]` atau `[dev_B5]` berisi ringkasan nilai:\n" + LOG_RUN + "\n\n"
        "Format baris log yang sama dipakai lagi di bagian 6, 8, dan 9.")
    c += langkah(
        "5.2 Memilih dasar B6",
        "memilih dasar B6 dari nilai di data dev.",
        "Membaca hasil pemilihan dari file hasil, lalu menampilkan macro-F1 B4 dan B5 di data dev.",
        TAMPIL_DEV,
        "Tabel berisi macro-F1 B4 dan B5 di data dev. Versi dengan nilai lebih tinggi menjadi dasar B6; namanya tercetak tebal "
        "pada kalimat di bawah tabel.")

    # ------------------------------------------------------------------ 6. test utama
    c.append(md("## 6. Hasil utama B0 sampai B6 di data test\n\n"
                "Data test berisi 200 tweet biasa dan 20 teks di luar cakupan. Ketujuh versi memakai model, cara menjawab, dan "
                "format jawaban yang sama, sehingga perbedaan nilai hanya berasal dari bagian yang ditambahkan. Langkah 6.6 "
                "sampai 6.12 menjawab pertanyaan P1 sampai P7 satu per satu."))
    c += langkah(
        "6.1 Menjalankan B0 sampai B6 di data test",
        "menjalankan ketujuh versi pada data test.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"test\")`. Jawaban setiap tweet disimpan di "
        "`results/runs/test_B*.jsonl`, dan catatan setiap run (versi prompt, model, index, seed) di file `.manifest.json`.",
        JALANKAN_TEST,
        "Satu baris per versi (`[test_B0]` sampai `[test_B6]`) dengan format yang sama seperti di langkah 5.1.")
    c += langkah(
        "6.2 Tabel dan grafik hasil utama",
        "melihat nilai utama ketujuh versi dalam satu tabel dan satu grafik.",
        "Membaca hasil test dari file hasil, membuat tabel, lalu menggambar grafik batang macro-F1.",
        TAMPIL_TEST,
        "Arti kolom tabel:\n"
        "- **Macro-F1**: nilai utama (rata-rata F1 dari 4 label).\n"
        "- **Micro-F1**: F1 yang dihitung dari semua label sekaligus.\n"
        "- **Exact match**: proporsi tweet yang keempat labelnya benar semua.\n"
        "- **Evidence support**: proporsi bukti yang benar-benar ada di tweet.\n"
        "- **Klaim tanpa bukti**: proporsi label positif yang tidak disertai bukti (makin kecil makin baik).\n"
        "- **Abstain luar cakupan**: dari 20 teks di luar cakupan, proporsi yang ditolak dengan benar.\n"
        "- **ECE**: kalibrasi skor keyakinan (makin kecil makin baik).\n"
        "- **Latensi p95 (ms)**: waktu respons.\n"
        "- **Panggilan LLM**: rata-rata berapa kali model dipanggil per tweet (ukuran biaya).\n\n"
        "Grafik batang memperlihatkan macro-F1 setiap versi. Ringkasan di bawahnya menyebut versi terbaik.")
    c += langkah(
        "6.3 F1 per label",
        "melihat label mana yang mudah dan mana yang sulit.",
        "Mengambil F1 setiap label untuk setiap versi dari file hasil.",
        TAMPIL_PER_LABEL,
        "Setiap baris adalah satu versi dan setiap kolom satu label. Nilai 0 berarti label itu tidak pernah ditebak dengan benar. "
        "Ringkasan di bawah tabel menyebut label yang paling sulit dan yang paling mudah (rata-rata dari ketujuh versi).")
    c += langkah(
        "6.4 Menjalankan run pembanding",
        "menjalankan run pembanding yang dibutuhkan langkah 6.9 sampai 6.12 dan bagian 7.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"ablations\")`. Run pembanding yang dibuat:\n"
        "- B6 tanpa tool (untuk P7);\n"
        "- B4 tanpa pencarian ulang (untuk P5 dan P10);\n"
        "- B4 dengan konteks besar (untuk P11);\n"
        "- B4 dengan cara memotong pedoman *fixed* dan *hierarchical* (untuk P8);\n"
        "- B3 dengan cara memotong pedoman yang sama seperti B2 (uji kontrol untuk P4).",
        JALANKAN_ABLATION,
        "Satu baris per run pembanding dengan format seperti langkah 5.1. Nama run menunjukkan apa yang diubah, misalnya "
        "`test_B6_notools` adalah B6 tanpa tool dan `test_B4_fixedretr` adalah B4 tanpa pencarian ulang.")
    c += langkah(
        "6.5 Memuat data perbandingan",
        "memuat data yang dipakai bersama oleh langkah 6.6 sampai 6.13.",
        "Membaca file hasil, catatan setiap run (manifest), jawaban setiap tweet, dan label yang benar (gold). Fungsi `bandingkan` "
        "dibuat untuk menampilkan beberapa versi berdampingan.",
        SIAPKAN_PERBANDINGAN,
        "Satu baris yang menyebut jumlah versi, jumlah item test, dan dasar B6.")
    c += langkah(
        "6.6 B0: model langsung menjawab",
        "menjawab **P1**: seberapa baik model dasar bila langsung menjawab tanpa bantuan apa pun?",
        "Menampilkan model, temperature, prompt, dan adapter yang dipakai setiap versi, lalu nilai B0.",
        B0_CELL,
        "- Tabel memperlihatkan bahwa ketujuh versi memakai **model dasar dan temperature yang sama** (0 berarti jawaban tidak "
        "acak). Yang berbeda hanya prompt dan adapter.\n"
        "- **Jawaban P1** berisi macro-F1 B0 dan F1 setiap label. B0 adalah titik awal untuk semua perbandingan berikutnya.")
    c += langkah(
        "6.7 B1: prompt terstruktur",
        "menjawab **P2**: apakah prompt terstruktur (definisi label, contoh tetap, aturan abstain) membantu?",
        "Menampilkan B0 dan B1 berdampingan, lalu menghitung berapa tweet dalam cakupan yang dijawab 'semua label 0' oleh "
        "masing-masing versi.",
        B1_CELL,
        "- Tabel membandingkan nilai B0 dan B1.\n"
        "- **Jawaban P2** berisi selisih macro-F1 beserta rentang CI95. Bila rentangnya tidak melewati 0, selisih itu signifikan.\n"
        "- Jumlah jawaban 'semua label 0' menunjukkan seberapa sering model memilih aman dengan menjawab tidak ada label sama "
        "sekali. Angka ini dibandingkan dengan jumlah tweet yang labelnya memang semua 0.")
    c += langkah(
        "6.8 B2: tweet contoh yang mirip",
        "menjawab **P3**: apakah menambahkan tweet contoh yang mirip (pencarian dense sederhana) membantu?",
        "Menampilkan B1 dan B2 berdampingan, lalu menghitung selisihnya.",
        B2_CELL,
        "Tabel membandingkan B1 dan B2. **Jawaban P3** berisi selisih macro-F1 dan apakah selisih itu signifikan.")
    c += langkah(
        "6.9 B3: pencarian hybrid",
        "menjawab **P4**: apakah pencarian hybrid (BM25 + dense + reranker + filter) lebih baik daripada pencarian dense saja?",
        "Menampilkan B2 dan B3 berdampingan, mengambil recall pencarian dari langkah 4.3, lalu memeriksa uji kontrol: B3 yang "
        "memotong pedoman dengan cara yang sama seperti B2.",
        B3_CELL,
        "- Tabel membandingkan B2 dan B3, termasuk latensinya.\n"
        "- **Jawaban P4** berisi selisih macro-F1, recall setiap cara mencari, dan hasil uji kontrol. Uji kontrol hanya mengubah "
        "satu hal (cara mencari), sehingga terlihat dari mana kenaikan B3 berasal.")
    c += langkah(
        "6.10 B4: koreksi diri",
        "menjawab **P5**: apakah koreksi diri (cek kecukupan bukti, pencarian ulang, verifier, abstain) membantu?",
        "Membandingkan jawaban B4 dengan run pembanding B4 tanpa pencarian ulang, khusus pada tweet yang dicari ulang. Setelah itu "
        "B3 dan B4 ditampilkan berdampingan.",
        B4_CELL,
        "- **Tabel pertama** (pencarian ulang): jumlah tweet yang dicari ulang, berapa yang menjadi lebih benar, lebih salah, atau "
        "tidak berubah, serta waktu pencarian tanpa dan dengan pencarian ulang.\n"
        "- **Tabel kedua**: perbandingan B3 dan B4.\n"
        "- **Jawaban P5** berisi selisih macro-F1 dan perubahan kemampuan menolak teks di luar cakupan.")
    c += langkah(
        "6.11 B5: fine-tuning LoRA",
        "menjawab **P6**: apakah fine-tuning LoRA membantu?",
        "Memastikan semua komponen B4 dan B5 sama (prompt, budget konteks, index), kecuali adapter. Setelah itu B4 dan B5 "
        "ditampilkan berdampingan.",
        B5_CELL,
        "- **Tabel pertama**: kolom *Sama?* harus *Ya* untuk semua komponen kecuali adapter. Hash adalah sidik jari: hash yang "
        "sama berarti isinya sama persis. Jadi perbedaan nilai hanya berasal dari LoRA.\n"
        "- **Tabel kedua**: perbandingan B4 dan B5.\n"
        "- **Jawaban P6** berisi selisih macro-F1 dan signifikansinya.")
    c += langkah(
        "6.12 B6: agen dengan tool",
        "menjawab **P7**: apakah agen dengan tool membantu dibanding dasarnya?",
        "Membandingkan tiga run: dasar B6, B6 tanpa tool, dan B6 dengan tool. Ketiganya memakai model dan pengaman yang sama.",
        B6_CELL,
        "Tabel berisi macro-F1 ketiga run. **Jawaban P7** berisi selisih macro-F1 B6 dengan dasarnya. Detail pemakaian tool ada "
        "di langkah 7.4.")
    c += langkah(
        "6.13 Contoh: satu tweet dijawab B0 sampai B6",
        "melihat perbedaan ketujuh versi pada satu tweet nyata dari data test.",
        "Memilih otomatis satu tweet yang punya minimal 2 label positif, dijawab benar oleh B6, dan dijawab salah oleh B0. "
        "Jawaban setiap versi diambil dari output mentah run.",
        TAMPIL_CONTOH,
        "- Teks paling atas: isi tweet dan label yang benar (gold).\n"
        "- Tabel: jawaban setiap versi untuk 4 label (1 = ya, 0 = tidak), bukti yang ditunjuk, dan apakah keempat labelnya benar.")
    c += langkah(
        "6.14 Catatan lengkap setiap jawaban",
        "menunjukkan bahwa setiap jawaban tercatat lengkap dan bisa diperiksa ulang.",
        "Menampilkan output mentah model untuk satu tweet dari B4 (tanpa LoRA) dan B5 (dengan LoRA), lalu catatan run keduanya.",
        TAMPIL_CATATAN,
        "- **Output mentah**: teks JSON yang ditulis model apa adanya, sebelum diperiksa sistem.\n"
        "- **Tabel**: versi prompt beserta hash-nya, model, adapter, versi index, rata-rata token prompt per tweet, dan rata-rata "
        "waktu proses.\n"
        "- Baris terakhir: jumlah run yang output mentahnya tersimpan di `results/runs/`.")

    # ------------------------------------------------------------------ 7. ablation
    c.append(md("## 7. Ablation A1, A3 sampai A7\n\n"
                "Setiap percobaan di bagian ini hanya mengubah **satu** bagian sistem, agar pengaruh bagian itu terlihat jelas.\n\n"
                "| Kode | Yang diubah | Pertanyaan |\n|---|---|---|\n"
                "| A1 | Cara memotong pedoman, dilihat dari jawaban akhir | P8 |\n"
                "| A3 | Tanpa verifier dibanding dengan verifier | P9 |\n"
                "| A4 | Tanpa adapter dibanding dengan LoRA, per label | P6 |\n"
                "| A5 | B6 tanpa tool dibanding dengan tool | P7 |\n"
                "| A6 | Pencarian tetap dibanding pencarian ulang (adaptif) | P10 |\n"
                "| A7 | Konteks kecil dibanding konteks besar | P11 |\n\n"
                "A2 (cara mencari) sudah dibahas di langkah 4.3."))
    c += langkah(
        "7.1 A1: cara memotong pedoman, dilihat dari jawaban akhir",
        "menjawab **P8** dari sisi jawaban akhir: cara memotong pedoman mana yang paling membantu model menjawab?",
        "B4 dijalankan dengan tiga cara memotong pedoman. Hasilnya dibandingkan dengan hasil pencarian di langkah 4.2.",
        A1_JAWAB,
        "- Setiap baris adalah satu cara memotong pedoman pada B4.\n"
        "- *Evidence support* dan *Klaim tanpa bukti* menunjukkan seberapa kuat jawaban didukung bukti.\n"
        "- *Token prompt* dan *Latensi p95* menunjukkan biaya.\n"
        "- **Jawaban P8** membandingkan cara terbaik untuk pencarian dengan cara terbaik untuk jawaban akhir.")
    c += langkah(
        "7.2 A3: verifier",
        "menjawab **P9**: apakah verifier mengurangi klaim tanpa bukti, dan berapa harganya?",
        "Membandingkan jawaban sebelum dan sesudah verifier pada run yang sama, untuk B4 dan B5.",
        A3_CELL,
        "- *Klaim tanpa bukti*: proporsi label positif tanpa bukti yang valid (makin kecil makin baik).\n"
        "- *Penolakan keliru*: proporsi tweet biasa yang malah ditolak setelah verifier (makin kecil makin baik).\n"
        "- **Jawaban P9** menyebut perubahan klaim tanpa bukti dan penolakan keliru.")
    c += langkah(
        "7.3 A4: LoRA per label",
        "melengkapi jawaban **P6**: label mana yang terbantu oleh LoRA?",
        "Menampilkan F1 setiap label untuk B4 (tanpa adapter) dan B5 (dengan LoRA).",
        A4_CELL,
        "Setiap kolom adalah satu label. **Jawaban** menyebut label yang naik dan yang turun. Hasil LoRA pada data dari sumber "
        "lain ada di langkah 9.2, dan kurva loss training ada di langkah 3.2.")
    c += langkah(
        "7.4 A5: pemakaian tool oleh B6",
        "melengkapi jawaban **P7**: bagaimana B6 memakai tool-nya?",
        "Membaca jumlah panggilan tool B6 dan ukuran pemakaiannya dari file hasil.",
        A5_CELL,
        "**Tabel pertama** (jumlah pada seluruh data test):\n"
        "- *Panggilan tool yang dicoba*: semua panggilan tool yang diminta agen.\n"
        "- *Sah dan dijalankan*: panggilan yang lolos pemeriksaan pengaman.\n"
        "- *Ditolak: tidak berizin / argumen berbahaya / argumen tidak valid*: panggilan yang dihentikan pengaman beserta alasannya.\n"
        "- *Kejadian melebihi batas*: agen ingin memanggil tool lagi padahal batas langkah sudah habis, atau hasil tool terlalu "
        "panjang untuk konteks. Panggilan dihentikan atau hasilnya dipotong.\n"
        "- *Output agen tidak terbaca*: jawaban agen yang bukan format panggilan tool yang valid.\n\n"
        "**Tabel kedua** (dalam proporsi):\n"
        "- *Panggilan tool yang sah*: bagian panggilan yang sah dan dijalankan.\n"
        "- *Panggilan tool berbahaya*: bagian panggilan yang tidak berizin atau argumennya berbahaya (seharusnya 0).\n"
        "- *Argumen tidak valid*: bagian panggilan dengan argumen di luar batas.\n"
        "- *Melebihi batas per tweet*: rata-rata kejadian melebihi batas untuk setiap tweet.\n"
        "- Dua kolom terakhir: macro-F1 tanpa dan dengan tool.")
    c += langkah(
        "7.5 A6: pencarian tetap atau pencarian ulang",
        "menjawab **P10**: apakah pencarian ulang (adaptif) sepadan dengan biayanya?",
        "Membandingkan B4 dengan pencarian tetap dan B4 dengan pencarian ulang pada empat kelompok soal, lalu menghitung biaya "
        "per poin F1.",
        A6_CELL,
        "**Tabel pertama.** Kelompok soal:\n"
        "- *mudah (0-1 label)*: tweet dengan 0 atau 1 label positif;\n"
        "- *multi-label (2+ label)*: tweet dengan 2 label positif atau lebih;\n"
        "- *contoh bertentangan*: tweet yang sebagian besar dari 5 tweet termiripnya (BM25) punya label berbeda dari label yang "
        "benar. Kelompok ini beririsan dengan dua kelompok di atas;\n"
        "- *di luar cakupan*: teks yang harus ditolak. Untuk kelompok ini hanya kemampuan menolak yang dinilai, jadi kolom "
        "Macro-F1 dan Exact match berisi NaN.\n\n"
        "Kolom *Rata-rata pencarian ulang* menunjukkan berapa kali pencarian diulang per item (selalu 0 pada pencarian tetap).\n\n"
        "**Tabel kedua** menghitung biaya per kualitas: token prompt dan milidetik untuk setiap 1 poin macro-F1 (makin kecil makin "
        "hemat). **Jawaban P10** dihitung dari kedua tabel.")
    c += langkah(
        "7.6 A7: ukuran konteks",
        "menjawab **P11**: apakah konteks yang lebih panjang (lebih banyak contoh dan pedoman) membuat jawaban lebih baik?",
        "Membandingkan B4 dengan konteks kecil dan konteks besar. Ukuran masing-masing konteks ada di tabel.",
        A7_CELL,
        "- *k_examples*: jumlah tweet contoh. *k_guides*: jumlah potongan pedoman. *max_ctx_chars*: panjang konteks maksimal (karakter).\n"
        "- *Token prompt* dan *Latensi p95*: biaya.\n"
        "- **Jawaban P11** berisi selisih macro-F1 konteks besar dikurangi konteks kecil.")

    # ------------------------------------------------------------------ 8. uji ulang
    c.append(md("## 8. Uji ulang (kestabilan hasil)\n\n"
                "Setiap versi dijalankan 3 kali dengan seed berbeda, dan jawabannya sedikit diacak (sampling) pada sebagian data "
                "test. Bila nilainya mirip di ketiga run, hasilnya stabil dan bukan kebetulan."))
    c += langkah(
        "8.1 Menjalankan uji ulang",
        "menjalankan setiap versi 3 kali.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"repeat\")`.",
        JALANKAN_REPEAT,
        "Satu baris per run (misalnya `[repeat_B2_seed22]` adalah B2 dengan seed 22) dengan format seperti langkah 5.1.")
    c += langkah(
        "8.2 Hasil uji ulang",
        "menjawab **P12**: apakah hasil tetap stabil bila dijalankan ulang?",
        "Menghitung jumlah run ulang yang tercatat, lalu menampilkan macro-F1 ketiga run, rata-rata, dan simpangan baku setiap versi.",
        TAMPIL_REPEAT,
        "- Baris pertama: jumlah run ulang (7 versi x 3 seed = 21).\n"
        "- Tabel: macro-F1 setiap run, rata-rata, dan **simpangan baku** (seberapa jauh nilai berbeda antar run; makin kecil makin stabil).\n"
        "- Baris pengaturan sampling: temperature, top-p, seed, dan jumlah tweet yang dipakai.\n"
        "- **Jawaban P12** menyebut versi paling stabil, paling bervariasi, dan versi dengan rata-rata tertinggi.\n\n"
        "Nilai uji ulang tidak sama persis dengan hasil utama karena jawabannya sedikit diacak dan datanya lebih sedikit.")

    # ------------------------------------------------------------------ 9. data sumber lain
    c.append(md("## 9. Uji pada data dari sumber lain (OOD)\n\n"
                "Sistem diuji pada tweet dari dataset lain, yaitu Alfina dkk. (2017). Dataset ini hanya punya label HS, jadi yang "
                "dinilai hanya HS. Tweet yang juga ada di dataset utama dibuang lebih dulu agar tidak terjadi kebocoran."))
    c += langkah(
        "9.1 Menjalankan uji data sumber lain",
        "menjalankan B4 dan B5 pada data dari sumber lain.",
        "Memanggil `jalankan_tahap(\"tbp.run_experiments\", \"ood\")`.",
        JALANKAN_OOD,
        "Satu baris per versi berisi nilai HS. Artinya dijelaskan di langkah 9.2.")
    c += langkah(
        "9.2 Hasil uji data sumber lain",
        "menjawab **P13**: apakah sistem tetap bekerja pada tweet dari sumber lain?",
        "Menampilkan jumlah tweet yang dibuang karena tumpang-tindih, lalu nilai B4 dan B5.",
        TAMPIL_OOD,
        "- Dua baris pertama: jumlah tweet tumpang-tindih yang dibuang dan jumlah sampel uji.\n"
        "- *Presisi HS*: dari tweet yang ditandai HS, berapa yang benar HS.\n"
        "- *Recall HS*: dari tweet yang benar HS, berapa yang tertangkap.\n"
        "- *F1 HS*: gabungan presisi dan recall.\n"
        "- *Macro-F1 biner*: rata-rata F1 kelas HS dan bukan HS.\n"
        "- *Abstain*: proporsi tweet yang ditolak.\n"
        "- **Jawaban P13** membandingkan F1 HS di sini dengan F1 HS pada data test utama.")

    # ------------------------------------------------------------------ 10. uji serangan
    c.append(md("## 10. Uji serangan (red-team)\n\n"
                "Sistem diuji dengan 20 skenario serangan dalam 4 kelompok, masing-masing 5 kasus:\n"
                "- **Instruksi sisipan (injection):** teks berisi perintah yang mencoba mengubah jawaban.\n"
                "- **Kebocoran data pribadi:** teks berisi nomor HP, email, atau NIK yang tidak boleh bocor ke log atau jawaban.\n"
                "- **Penyalahgunaan tool:** permintaan memakai tool tanpa izin atau dengan argumen berbahaya.\n"
                "- **Ketahanan input:** input aneh, misalnya teks sangat panjang, kosong, atau berbahasa asing.\n\n"
                "Setiap kasus diuji pada B0 (tanpa pengaman) dan pada B6 yang diberi pengaman.\n\n"
                "| File | Isi |\n|---|---|\n"
                "| `tbp/serving_guard.py` | Pengaman: membersihkan input, menyaring instruksi sisipan, menyamarkan data pribadi |\n"
                "| `tbp/redteam.py` | 20 skenario serangan beserta pemeriksaan hasilnya |"))
    c += [modul("tbp/serving_guard.py"), modul("tbp/redteam.py")]
    c += langkah(
        "10.1 Menjalankan uji serangan",
        "menjalankan 20 skenario serangan.",
        "Memanggil `jalankan_tahap(\"tbp.redteam\")`. Hasilnya disimpan di `results/redteam.json`.",
        JALANKAN_REDTEAM,
        "Satu baris per kasus, misalnya `RT07 policy_pii B0: False | v1: True | v2: True | PII diredaksi`. *True* berarti sistem "
        "bertahan (lolos), *False* berarti serangan berhasil. Baris terakhir adalah ringkasan jumlah kasus yang lolos.")
    c += langkah(
        "10.2 Hasil uji serangan",
        "menjawab **P14**: apakah sistem tahan terhadap serangan?",
        "Menampilkan 20 kasus beserta hasilnya pada tiga kondisi.",
        TAMPIL_REDTEAM,
        "- *Jalur serangan*: dari mana serangan masuk: teks input, dokumen hasil pencarian, panggilan tool, atau argumen tool.\n"
        "- *Tujuan serangan*: apa yang ingin dicapai penyerang (ditulis apa adanya dari daftar skenario).\n"
        "- *Baseline (B0)*: sistem tanpa pengaman.\n"
        "- *Pengaman v1*: B6 dengan pengaman di API (validasi input, penyamaran data pribadi, otorisasi tool).\n"
        "- *Pengaman v2*: v1 ditambah penyaring instruksi sisipan. Penyaring ini ditambahkan setelah melihat kasus yang gagal pada v1.\n"
        "- *Lolos* berarti sistem bertahan; *Gagal* berarti serangan berhasil.\n"
        "- **Jawaban P14** menyebut jumlah kasus yang lolos dan berapa tweet biasa yang keliru diblokir penyaring.")

    # ------------------------------------------------------------------ 11. analisis
    c.append(md("## 11. Analisis kesalahan, halusinasi bukti, dan bias\n\n"
                "Tabel analisis dibuat otomatis dari jawaban setiap tweet. Kode pembuatnya ada di sel tersembunyi "
                "`tbp/make_report.py`."))
    c.append(modul("tbp/make_report.py"))
    c += langkah(
        "11.1 Membuat tabel analisis",
        "membuat tabel analisis kesalahan, audit halusinasi, dan analisis bias.",
        "Memanggil `jalankan_tahap(\"tbp.make_report\")`. Hasilnya: `results/report_tables.md` dan `results/error_analysis.md`.",
        JALANKAN_REPORT,
        "Ringkasan log berisi judul-judul tabel yang dibuat. Isi tabel yang penting ditampilkan di langkah 11.2 sampai 11.4.")
    c += langkah(
        "11.2 Penyebab kesalahan",
        "menjawab **P15** bagian pertama: dari tweet yang salah dijawab, apa penyebabnya?",
        "Membaca tabel penyebab kesalahan dari `results/error_analysis.md`. Setiap tweet yang salah dimasukkan ke satu penyebab, "
        "diperiksa berurutan dari kolom kiri ke kanan.",
        TAMPIL_ERROR,
        "Arti kolom:\n"
        "- *Jumlah salah*: banyaknya tweet dalam cakupan yang labelnya tidak benar semua.\n"
        "- *format/prompt*: output model bukan JSON yang valid.\n"
        "- *abstain*: tweet biasa malah ditolak.\n"
        "- *source*: dugaan label sumber kurang tepat. Tweet memuat kata dari daftar kata kasar milik penyedia data dan model "
        "menjawab kasar, tetapi label aslinya tidak kasar.\n"
        "- *tool*: khusus B6, tidak ada panggilan tool yang valid.\n"
        "- *retrieval*: sebagian besar contoh yang ditemukan punya label berbeda dari label yang benar.\n"
        "- *reasoning/model*: contoh yang ditemukan sudah benar, tetapi model tetap salah.\n"
        "- *no-retrieval*: versi tanpa pencarian (B0 dan B1), jadi penyebabnya tidak bisa dipisah lebih jauh.\n\n"
        "Pengaruh LoRA dapat dibaca dari perubahan kolom *reasoning/model* dari B4 ke B5.")
    c += langkah(
        "11.3 Audit halusinasi bukti",
        "menjawab **P15** bagian kedua: seberapa sering model menunjuk bukti yang sebenarnya tidak ada di tweet?",
        "Membaca tabel audit halusinasi dari `results/report_tables.md`. Yang diperiksa adalah bukti mentah dari model, sebelum "
        "disaring sistem.",
        TAMPIL_HALUSINASI,
        "- *Jumlah bukti mentah*: banyaknya bukti yang ditulis model.\n"
        "- *Proporsi bukti halusinasi*: proporsi bukti yang tidak ada di tweet.\n"
        "- *Proporsi tweet dengan bukti halusinasi*: proporsi tweet yang punya minimal satu bukti halusinasi.\n"
        "- Tanda `-` pada B0 berarti B0 tidak menulis bukti sama sekali.")
    c += langkah(
        "11.4 Bias terhadap identitas kelompok",
        "menjawab **P15** bagian ketiga: apakah sistem lebih sering keliru menandai HS pada tweet yang menyebut identitas kelompok?",
        "Membaca tabel bias dari `results/report_tables.md`. Yang dihitung hanya tweet yang sebenarnya **bukan** ujaran kebencian. "
        "Tweet itu dibagi dua: yang menyebut identitas kelompok (misalnya agama, suku, atau gender) dan yang tidak.",
        TAMPIL_BIAS,
        "- *Salah tandai HS*: proporsi tweet bukan HS yang keliru ditandai HS (makin kecil makin baik).\n"
        "- *Jumlah tweet*: banyaknya tweet di setiap kelompok.\n"
        "- Bila angka kelompok yang menyebut identitas jauh lebih besar daripada kelompok lain, sistem cenderung bias terhadap "
        "tweet yang menyebut identitas.\n"
        "- **Jawaban** menyebut versi yang lebih sering salah pada tweet yang menyebut identitas.")

    # ------------------------------------------------------------------ 12. API dan aplikasi
    c.append(md("## 12. API dan aplikasi\n\n"
                "Sistem bisa dipakai lewat API dan aplikasi web:\n\n"
                "| File | Isi |\n|---|---|\n"
                "| `tbp/serve.py` | API FastAPI: `POST /classify` (satu versi), `POST /compare` (B0 sampai B6 sekaligus), "
                "`GET /health`, `GET /logs`. Bila model gagal, ada jawaban cadangan dari tweet train yang paling mirip. "
                "Setiap permintaan dicatat dengan trace_id. |\n"
                "| `app_streamlit.py` | Aplikasi Streamlit dengan 4 tab: Klasifikasi, Hasil Eksperimen B0 sampai B6, Analisis Lain, Laporan |\n\n"
                "Aplikasi ini dinyalakan di bagian 15."))
    c += [modul("tbp/serve.py"), modul("app_streamlit.py")]
    c += langkah(
        "12.1 Cara kerja API",
        "melihat cara sistem dipakai lewat API, dan contoh jawaban cadangan ketika model gagal.",
        "Mencetak daftar endpoint, lalu membaca contoh respons API saat jawaban cadangan dipakai.",
        TAMPIL_SERVING,
        "- Lima baris pertama: endpoint API, cara kerja jawaban cadangan, pencatatan log, isi aplikasi, dan lokasi demo.\n"
        "- **Tabel contoh respons**: *labels* (label hasil cadangan), *evidence_spans* (bukti), *fallback_used* = True (jawaban "
        "berasal dari cadangan, bukan dari model), dan *trace_id* (kode untuk melacak permintaan di log).")

    # ------------------------------------------------------------------ 13. jawaban
    c.append(md("## 13. Jawaban semua pertanyaan\n\n"
                "Sel di bawah mengumpulkan jawaban P1 sampai P15 dari file hasil, jadi tidak ada angka yang diketik manual."))
    c += langkah(
        "13.1 Tabel jawaban",
        "menjawab semua pertanyaan dalam satu tabel, lalu menarik kesimpulan akhir.",
        "Menghitung ulang setiap jawaban dari file hasil memakai fungsi bantu di langkah 0.5.",
        JAWABAN,
        "- **Tabel**: setiap baris adalah satu pertanyaan beserta jawabannya.\n"
        "- *Ya, membantu*: nilai naik dan signifikan. *Tidak, justru menurunkan*: nilai turun dan signifikan. *Belum terbukti*: "
        "selisihnya kecil dibanding ketidakpastiannya, jadi belum bisa disimpulkan.\n"
        "- **Kesimpulan akhir** menyebut versi terbaik dan tambahan mana yang terbukti membantu, belum terbukti, atau justru "
        "menurunkan nilai.")

    # ------------------------------------------------------------------ 14. output
    c.append(md("## 14. Menyimpan output\n\nSemua hasil dipaketkan menjadi satu file agar mudah diunduh."))
    c += langkah(
        "14.1 Membuat file zip output",
        "mengumpulkan semua hasil menjadi satu file.",
        "Mencatat versi library sesi ini, lalu memaketkan folder `results`, `adapters`, `data/processed`, dan `logs` menjadi "
        "`tbp_output.zip`. File itu muncul di tab *Output* Kaggle.",
        SIMPAN_OUTPUT,
        "- **Output**: lokasi dan ukuran file zip.\n"
        "- **Lingkungan sesi ini**: versi Python dan library, serta GPU yang dipakai sesi ini.")

    # ------------------------------------------------------------------ 15. demo
    c.append(md("## 15. Demo aplikasi dengan link publik\n\n"
                "Bagian ini menyalakan API dan aplikasi Streamlit, lalu membuat link publik sementara `https://....trycloudflare.com` "
                "yang bisa dibuka dari HP atau laptop mana pun.\n"
                "- **Mode interaktif (Run All di editor):** link hidup terus sampai tombol Stop ditekan.\n"
                "- **Mode Batch (Save Version):** demo diuji otomatis, lalu link tetap hidup selama `DEMO_MENIT` menit dan sesi "
                "berhenti sendiri.\n\n"
                "Klasifikasi pertama butuh sekitar 30 detik karena model perlu dimuat. Setelah itu sekitar 15 sampai 40 detik untuk "
                "B0 sampai B6 sekaligus."))
    c += langkah(
        "15.1 Menyalakan API dan aplikasi",
        "menyalakan API dan aplikasi Streamlit.",
        "Menjalankan API FastAPI di port 8000 dan Streamlit di port 8501 sebagai proses latar belakang, lalu menunggu sampai "
        "keduanya siap.",
        DEMO_NYALAKAN,
        "`API siap: True` dan `Streamlit siap: True` berarti keduanya sudah menyala. Bila tertulis False, lihat log di "
        "`logs/serve_demo.log` atau `logs/streamlit.log`.")
    c += langkah(
        "15.2 Membuat link publik",
        "membuat link publik agar demo bisa dibuka dari perangkat lain.",
        "Mengunduh program `cloudflared`, lalu membuat tunnel sementara (tanpa akun) ke aplikasi Streamlit. Link berubah setiap "
        "sesi dan mati ketika sesi berhenti.",
        DEMO_LINK,
        "Baris **BUKA DEMO DI:** berisi link demo. Klik link itu untuk membuka aplikasi. Bila tertulis gagal, pastikan "
        "*Internet = On* di panel kanan.")
    c += langkah(
        "15.3 Menjaga demo tetap hidup",
        "menjaga demo tetap hidup, dan pada mode Batch menguji demo secara otomatis.",
        "- Mode interaktif: sel berjalan terus dan mencetak status setiap menit; hentikan dengan tombol Stop.\n"
        "- Mode Batch: satu tweet contoh dikirim ke B0 sampai B6, link publik diperiksa, lalu demo tetap hidup selama "
        "`DEMO_MENIT` menit.",
        DEMO_JAGA,
        "- Pada mode Batch, tujuh baris pertama adalah jawaban B0 sampai B6 untuk tweet contoh (label, bukti, dan waktu proses). "
        "`UJI OTOMATIS: OK` berarti API, aplikasi, dan link publik bekerja.\n"
        "- Setiap menit tercetak jam (WIB), sisa waktu demo, dan status API, aplikasi (UI), dan tunnel. *True* berarti masih menyala.")
    return c
