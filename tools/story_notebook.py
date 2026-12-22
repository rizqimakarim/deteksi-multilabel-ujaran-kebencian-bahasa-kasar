"""Generator notebook tunggal proyek Case B (satu-satunya notebook Kaggle).

Isi notebook, berurutan: pengaturan, data, kode sistem B0-B6, LoRA, retrieval, dev, locked test, ablation,
repeatability, OOD, red-team, analisis error, human review, serving, kepatuhan PDF, simpan output, dan demo
Streamlit dengan link publik.

Dua mode (diatur di sel Pengaturan notebook):
  JALANKAN_ULANG = False : memakai hasil run resmi GPU T4 yang disimpan di dataset (cepat; angka sama dengan laporan).
  JALANKAN_ULANG = True  : menjalankan seluruh eksperimen dari nol (sekitar 80 menit di GPU T4).

Kode modul diambil langsung dari file .py proyek (satu sumber kode) dan ditampilkan sebagai sel %%writefile
yang tersembunyi. Notebook ini sengaja ditulis tanpa emoji.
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
    "tbp/agent.py": "alur B6: parent terpilih ditambah tool terbatas, otorisasi, cek versi pedoman, dan batas langkah.",
    "tbp/evaluate.py": "fungsi metrik: F1 multi-label, abstain, evidence support, kalibrasi (ECE), biaya, "
                       "retrieval, dan bootstrap CI.",
    "tbp/run_experiments.py": "penjalan eksperimen per tahap (retrieval, dev, test, ablation, repeat, OOD); "
                              "menyimpan output mentah per item dan manifest setiap run.",
    "tbp/train_lora.py": "training adapter LoRA untuk B5 (hanya memakai data train).",
    "tbp/serving_guard.py": "guard lapisan serving: sanitasi input, filter prompt injection, dan redaksi PII.",
    "tbp/redteam.py": "suite red-team 20 kasus dan perbandingan baseline B0 dengan mitigasi B6.",
    "tbp/make_report.py": "pembuat tabel laporan, analisis error, audit halusinasi, dan analisis fairness.",
    "tbp/human_review.py": "perangkat human review: pembuat lembar anotasi blind dan penghitung kesepakatan annotator.",
    "tbp/serve.py": "API FastAPI untuk demo: endpoint klasifikasi dan perbandingan, log JSONL, trace, dan fallback.",
    "app_streamlit.py": "tampilan Streamlit 4 tab yang dibuka saat demo di bagian 16.",
}


def modul(path):
    """Sel %%writefile berisi kode asli satu modul proyek (tersembunyi; klik Show code untuk membuka).

    Baris pertama sel wajib %%writefile, jadi komentar tujuan diletakkan tepat di bawahnya.
    """
    txt = (ROOT / path).read_text(encoding="utf-8")
    tujuan = (f"# Tujuan: menulis modul {path} ke folder kerja agar tahap-tahap berikutnya memakai kode ini.\n"
              f"# Isi modul: {ISI_MODUL[path]}\n")
    return code(f"%%writefile {path}\n{tujuan}{txt}", hide_input=True, hide_output=True)


# ============================================================================ 0. pengaturan dan persiapan
PENGATURAN = r'''# Tujuan: menentukan cara notebook dijalankan. Hanya sel ini yang perlu diubah.
#
# JALANKAN_ULANG
#   False : memakai hasil run resmi (GPU T4) yang tersimpan di dataset. Semua tabel dan grafik tetap
#           dihitung dari file hasil tersebut, jadi angkanya sama persis dengan laporan. Waktu: sekitar 10 menit.
#   True  : menjalankan seluruh eksperimen dari nol (data, LoRA, B0-B6, ablation, repeatability, OOD,
#           red-team). Waktu: sekitar 80 menit di GPU T4.
#
# DEMO_MENIT
#   Lama link demo (bagian 16) tetap hidup bila notebook dijalankan lewat Save Version (mode Batch).
#   Isi 0 bila hanya ingin uji otomatis tanpa demo. Pada mode interaktif (Run All di editor),
#   demo hidup terus sampai tombol Stop ditekan.
JALANKAN_ULANG = False
DEMO_MENIT = 60

print("Mode:", "JALANKAN ULANG dari nol" if JALANKAN_ULANG else "HASIL RESMI (tanpa melatih ulang)", "| DEMO_MENIT =", DEMO_MENIT)
'''

CARI_PROYEK = r'''# Tujuan: menemukan folder proyek di dataset Kaggle, lalu menyalinnya ke /kaggle/working agar bisa ditulis
#         (hasil eksperimen, log, dan output notebook disimpan di folder kerja ini).
import glob, json, os, shutil, subprocess, sys, time, zipfile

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
print("Sumber proyek:", SUMBER)
print("Folder kerja :", os.getcwd())
try:
    print(subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"], capture_output=True, text=True).stdout)
except FileNotFoundError:
    print("GPU tidak terdeteksi. Aktifkan Accelerator = GPU T4 di panel kanan.")
'''

PASANG_LIBRARY = r'''# Tujuan: memasang library dengan versi yang dikunci agar hasil dapat diulang (output pemasangan disembunyikan).
!pip install -q transformers==5.23.0 peft==0.22.0 accelerate==1.16.0 sentence-transformers==6.3.0 rank-bm25==0.2.2 matplotlib streamlit==1.67.0 altair==6.3.0 fastapi uvicorn
'''

FUNGSI_BANTU = r'''# Tujuan: menyiapkan fungsi bantu yang dipakai di seluruh notebook, agar sel-sel berikutnya singkat dan mudah dibaca.
import numpy as np
import pandas as pd
import peft
import torch
import transformers
from IPython.display import Image, Markdown, display

pd.set_option("display.max_colwidth", 140)
pd.set_option("display.width", 200)
LABELS = ["HS", "Abusive", "HS_Individual", "HS_Group"]       # 4 label biner untuk setiap tweet
CFGS = ["B0", "B1", "B2", "B3", "B4", "B5", "B6"]             # 7 konfigurasi sistem yang dibandingkan
SARING = ("Warning", "warn(", "Loading weights", "symlink", "it/s]", "s/it]", "%|", "HF_TOKEN")   # baris log yang dibuang


def tampilkan(teks):
    """Menampilkan teks berformat Markdown di bawah sel."""
    display(Markdown(teks))


def baca_json(path):
    return json.load(open(path, encoding="utf-8"))


def baca_jsonl(path):
    return [json.loads(baris) for baris in open(path, encoding="utf-8")]


def ya_tidak(kondisi):
    return "Ya" if kondisi else "Tidak"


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


def format_ci(ci):
    """Interval kepercayaan 95% dalam format yang sama di seluruh notebook."""
    return f"CI95 {ci[0]:+.3f} sampai {ci[1]:+.3f}"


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


def kotak_standar(elemen, standar, cara):
    """Kotak standar minimum PDF §3: apa yang diwajibkan dan bagaimana cara memverifikasinya."""
    tampilkan(f"#### Standar minimum PDF §3: {elemen}\n> **Standar wajib:** {standar}  \n> **Cara verifikasi:** {cara}")


def kotak_eksperimen(kode, judul, isi, eksperimen):
    """Kotak eksperimen sesuai tabel PDF §4 (B0-B6) atau §4.1 (ablation A1-A7)."""
    jenis, bagian = ("Fitur pembeda", "§4") if kode.startswith("B") else ("Yang diukur", "§4.1")
    tampilkan(f"#### Eksperimen PDF {bagian}: {kode}, {judul}\n> **{jenis}:** {isi}  \n> **Eksperimen:** {eksperimen}")


def selisih_f1(kunci):
    """Selisih macro-F1 antara dua konfigurasi beserta interval kepercayaan bootstrap 95%."""
    v = baca_json("results/results.json")["deltas_bootstrap"][kunci]
    status = "signifikan" if v["significant"] else "tidak signifikan"
    return f"selisih macro-F1 **{v['delta']:+.3f}** ({format_ci(v['ci95'])}), **{status}**"


print("torch", torch.__version__, "| CUDA", torch.cuda.is_available(), "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "-")
print("transformers", transformers.__version__, "| peft", peft.__version__)
print("Fungsi bantu siap.")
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
JALANKAN_DATA = r'''# Tujuan: menjalankan persiapan data (langkah 1 sampai 5 di atas).
# Hasil : folder data/processed/ (train, dev, test, corpus, qrels) dan split_manifest.json berisi hash SHA-256.
jalankan_tahap("tbp.data_prep")
'''

CEK_DATA = r'''# Tujuan: membuktikan tiga standar minimum PDF §3 untuk data, yaitu corpus, benchmark, dan qrels.

# (a) Corpus utama: sumber nyata berizin, minimal 300 dokumen.
kotak_standar("Corpus utama", "Sumber nyata public atau private dengan izin, minimal 300 dokumen.",
              "Source register, hash, index documents.")
register = baca_json("data/source_register.json")
display(pd.DataFrame([{"ID": r["source_id"], "Nama": r["name"][:60], "Lisensi": r["license"][:45],
                       "SHA-256": r["sha256"][:16] + "...", "Dipakai untuk": r["use"]} for r in register]))
corpus = baca_jsonl("data/processed/corpus_examples.jsonl")
print(f"Dokumen corpus (tweet train berlabel): {len(corpus):,} | minimal 300 terpenuhi: {ya_tidak(len(corpus) >= 300)}")
for strategi in ("fixed", "heading", "hierarchical"):
    print(f"Potongan pedoman label, strategi {strategi}: {len(baca_jsonl(f'data/processed/guide_chunks_{strategi}.jsonl'))}")
display(pd.DataFrame(corpus[:3])[["doc_id", "doc_type", "split", "text", "labels", "source", "version"]])

# (b) Benchmark utama: minimal 100 query, split terkunci dengan hash SHA-256, dan pengecekan duplikat.
kotak_standar("Benchmark utama", "Minimal 100 instance query.", "Manifest split dan SHA-256; dedup/near-dup checks.")
manifest = baca_json("data/processed/split_manifest.json")
display(pd.DataFrame([{"Split": nama, "Jumlah": v["n"], "Dalam cakupan": v["n_in_scope"],
                       "Di luar cakupan (unanswerable)": v["n_out_of_scope"], "SHA-256": v["sha256"]}
                      for nama, v in manifest["splits"].items()]))
display(pd.Series(manifest["stats"], name="nilai").to_frame("Pengecekan duplikat"))
n_test, tumpang = manifest["splits"]["test"]["n"], manifest["stats"]["exact_overlap_train_vs_heldout"]
print(f"Query test: {n_test} | minimal 100 terpenuhi: {ya_tidak(n_test >= 100)} | "
      f"tweet train yang juga ada di dev/test: {tumpang} (harus 0: {ya_tidak(tumpang == 0)})")

# (c) Qrels: bukti relevan untuk setiap query test yang bisa dijawab, dan label unanswerable untuk yang tidak bisa.
kotak_standar("Evidence/qrels", "Qrels untuk seluruh query answerable yang bergantung pada retrieval di test, "
              "dan label unanswerable untuk query tanpa evidence.",
              "Qrels id, relevance level, document/passage version, annotation rule.")
qrels = pd.DataFrame(baca_jsonl("data/processed/qrels.jsonl"))
display(qrels.head(6))
test = pd.DataFrame(baca_jsonl("data/processed/test.jsonl"))
cakupan = test[test.in_scope].id.isin(qrels[qrels.split == "test"].query_id).mean()
print(f"Total qrels: {len(qrels)} | query test dalam cakupan yang punya qrels: {cakupan:.0%} | "
      f"qrels unanswerable di test: {(~qrels[qrels.split == 'test'].answerable).sum()}")
'''

# ============================================================================ 3. LoRA
JALANKAN_LORA = r'''# Tujuan: melatih adapter LoRA untuk B5 (sekitar 30 menit di GPU T4).
# Hasil : adapters/lora_b5/ (bobot adapter) dan adapters/lora_b5_training_log.json (kurva loss dan resource).
jalankan_tahap("tbp.train_lora")
'''

TAMPIL_LORA = r'''# Tujuan: menampilkan bukti training LoRA: konfigurasi, resource, dan kurva loss untuk mengecek overfitting.
import matplotlib.pyplot as plt

log_lora = baca_json("adapters/lora_b5_training_log.json")
kotak_eksperimen("B5", "B4 + Parameter-Efficient Fine-Tuning",
                 "Base generator yang sama dipasangi LoRA/QLoRA untuk task domain; dataset train berizin.",
                 "Same retrieval/index/prompt budgets; simpan adapter dan training logs.")
k, sumber_daya = log_lora["config"], log_lora["resources"]
display(pd.Series({
    "Model dasar": k["base_model"],
    "Metode": k["method"],
    "r / alpha / dropout": f"{k['r']} / {k['lora_alpha']} / {k['lora_dropout']}",
    "Modul yang dipasangi LoRA": ", ".join(k["target_modules"]),
    "Learning rate / epoch / grad-accum": f"{k['lr']} / {k['epochs']} / {k['grad_accum']}",
    "Jumlah data latih (dari train)": k["n_train"],
    "Parameter yang dilatih": f"{k['trainable_params']:,} ({k['trainable_params'] / k['total_params']:.2%})",
    "GPU": k["gpu"],
    "Waktu training": f"{sumber_daya['train_seconds'] / 60:.1f} menit",
    "Puncak memori GPU": f"{sumber_daya['peak_vram_gb']} GB",
    "Ukuran adapter": f"{sumber_daya['adapter_bytes'] / 1e6:.0f} MB",
}, name="").to_frame("Konfigurasi dan resource (dari training log)"))

kurva = pd.DataFrame(log_lora["eval"])
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.plot(kurva.step, kurva.val_loss, "-o", color="#2a78d6", lw=2, label="val (bagian train yang disisihkan)")
ax.plot(kurva.step, kurva.dev_loss, "-o", color="#eb6834", lw=2, label="dev")
ax.set_xlabel("step")
ax.set_ylabel("loss")
ax.set_title("Kurva loss LoRA (cek overfitting)")
ax.grid(alpha=.3)
ax.legend(frameon=False)
plt.tight_layout()
plt.show()
print("Isi folder adapter:", sorted(os.listdir("adapters/lora_b5")))
'''

# ============================================================================ 4. retrieval
JALANKAN_RETRIEVAL = r'''# Tujuan: mengukur kualitas retrieval untuk ablation A1 (chunking) dan A2 (retriever) pada qrels yang sama.
# Hasil : bagian "retrieval" di results/results.json.
jalankan_tahap("tbp.run_experiments", "retrieval")
'''

TAMPIL_RETRIEVAL = r'''# Tujuan: menampilkan hasil A1 dan A2, lalu menyimpulkan retriever mana yang terbaik.
retrieval = baca_json("results/results.json")["retrieval"]

kotak_eksperimen("A1", "Chunking pedoman (level retrieval)",
                 "fixed vs heading-aware vs hierarchical chunking; log passage recall, index size, context length dan groundedness.",
                 "Satu variabel (strategi chunk); retriever hybrid+rerank; qrels identik.")
display(pd.DataFrame(retrieval["A1_chunking"]).T[["recall@5", "recall@10", "ndcg@10", "mrr@10", "top5_relevant_frac",
                                                   "ctx_chars_top5", "n_chunks", "index_chars"]].round(3))

kotak_eksperimen("A2", "Retriever", "dense vs BM25 vs hybrid vs hybrid+reranking pada qrels identik; laporkan Recall@5/10, nDCG@10, MRR@10.",
                 "Satu variabel (retriever).")
a2 = pd.DataFrame(retrieval["A2_retriever"]).T[["recall@5", "recall@10", "ndcg@10", "mrr@10",
                                                 "example_label_precision@5", "ms", "p95_ms"]].round(3)
display(a2)
kesimpulan = (f"**Hasil:** Recall@10 terbaik dicapai **{a2['recall@10'].idxmax()}**. Ketepatan label contoh mirip "
              f"(label-precision@5) terbaik dicapai **{a2['example_label_precision@5'].idxmax()}**.")
if a2.loc["hybrid_rerank", "recall@10"] < a2.loc["hybrid", "recall@10"]:
    kesimpulan += " Reranker **menurunkan** recall dibanding hybrid tanpa reranker."
tampilkan(kesimpulan)
'''

# ============================================================================ 5. dev
JALANKAN_DEV = r'''# Tujuan: menjalankan B4 dan B5 pada data dev untuk memilih parent B6.
jalankan_tahap("tbp.run_experiments", "dev")
'''

TAMPIL_DEV = r'''# Tujuan: menampilkan skor dev B4 dan B5 serta parent B6 yang terpilih.
pilihan = baca_json("results/results.json")["dev_selection"]
tampilkan(f"**Pemilihan parent B6 di dev:** macro-F1 B4 = {pilihan['B4_dev_macro_f1']:.3f}, "
          f"B5 = {pilihan['B5_dev_macro_f1']:.3f}. Parent B6 = **{pilihan['B6_parent']}**.")
'''

# ============================================================================ 6. locked test
JALANKAN_TEST = r'''# Tujuan: menjalankan B0 sampai B6 pada locked test.
# Hasil : output mentah per tweet di results/runs/test_B*.jsonl dan manifest setiap run.
jalankan_tahap("tbp.run_experiments", "test")
'''

TAMPIL_TEST = r'''# Tujuan: menampilkan hasil utama B0 sampai B6: tabel metrik, grafik macro-F1, dan F1 per label.
import matplotlib.pyplot as plt

utama = baca_json("results/results.json")["main_test"]
tabel = pd.DataFrame([{
    "Konfigurasi": c,
    "Macro-F1": utama[c]["macro_f1"],
    "Micro-F1": utama[c]["micro_f1"],
    "Exact match": utama[c]["exact_match"],
    "Evidence support": utama[c]["evidence_support"],
    "Unsupported claim": utama[c]["unsupported_claim_rate"],
    "Abstain luar cakupan": utama[c]["oos_abstain_recall"],
    "ECE": utama[c]["ece"],
    "Latensi p95 (ms)": utama[c]["cost"]["latency_p95_ms"],
    "Panggilan LLM": utama[c]["cost"]["mean_llm_calls"],
} for c in CFGS]).set_index("Konfigurasi")
tampilkan("### Hasil utama B0 sampai B6 (locked test: 200 tweet + 20 teks di luar cakupan)")
display(tabel.round(3))

fig, ax = plt.subplots(figsize=(7, 3.2))
ax.bar(tabel.index, tabel["Macro-F1"], color="#2a78d6", width=.55)
for i, nilai in enumerate(tabel["Macro-F1"]):
    ax.text(i, nilai + .015, f"{nilai:.2f}", ha="center", fontsize=9, color="#52514e")
ax.set_ylim(0, 1)
ax.set_ylabel("Macro-F1")
ax.set_title("Macro-F1 per konfigurasi (model dasar sama)")
ax.grid(axis="y", alpha=.3)
plt.tight_layout()
plt.show()

display(pd.DataFrame({c: {l: utama[c]["per_label"][l]["F1"] for l in LABELS} for c in CFGS}).T.round(3).rename_axis("F1 per label"))
'''

JALANKAN_ABLATION = r'''# Tujuan: menjalankan run pembanding untuk ablation: B6 tanpa tool, B4 tanpa retry, budget besar,
#         variasi chunking, dan B3 dengan chunk fixed (kontrol satu variabel).
jalankan_tahap("tbp.run_experiments", "ablations")
'''

TAMPIL_PER_B = r'''# Tujuan: menampilkan eksperimen B0 sampai B6 satu per satu sesuai tabel PDF §4, lengkap dengan hasilnya.

# Data yang dipakai bersama oleh semua kotak di bawah
hasil = baca_json("results/results.json")
utama, ablasi = hasil["main_test"], hasil["ablations"]
parent = hasil["dev_selection"]["B6_parent"]
manifest = {c: baca_json(f"results/runs/test_{c}.manifest.json") for c in CFGS}
prediksi = {c: {r["id"]: r for r in baca_jsonl(f"results/runs/test_{c}.jsonl")} for c in CFGS}
gold = {r["id"]: r for r in baca_jsonl("data/processed/test.jsonl")}
a2 = hasil["retrieval"]["A2_retriever"]


def bandingkan(daftar):
    """Tabel ringkas untuk membandingkan beberapa konfigurasi."""
    return pd.DataFrame({c: {"Macro-F1": utama[c]["macro_f1"], "Exact match": utama[c]["exact_match"],
                             "Evidence support": utama[c]["evidence_support"], "Abstain luar cakupan": utama[c]["oos_abstain_recall"],
                             "Latensi p95 (ms)": utama[c]["cost"]["latency_p95_ms"], "Panggilan LLM": utama[c]["cost"]["mean_llm_calls"]}
                         for c in daftar}).T.round(3)


# B0: titik awal
kotak_eksperimen("B0", "Direct LLM baseline", "Zero-shot tanpa retrieval, tanpa tool dan tanpa evidence verification.",
                 "Model dasar, sampling dan output contract tetap.")
display(pd.DataFrame([{"Konfigurasi": c, "Model dasar": manifest[c]["meta"]["model_id"], "Temperature": manifest[c]["meta"]["temperature"],
                       "Prompt": manifest[c]["meta"]["prompt_id"], "Adapter": manifest[c]["meta"]["adapter"] or "-"}
                      for c in CFGS]).set_index("Konfigurasi"))
tampilkan(f"**Hasil:** model dasar, decoding greedy, dan format output JSON sama di B0 sampai B6. "
          f"Macro-F1 titik awal = **{utama['B0']['macro_f1']:.3f}**.")

# B1: efek prompt terstruktur
kotak_eksperimen("B1", "Structured Prompted LLM", "Few-shot (hanya train/dev), constraint, schema dan policy abstain.",
                 "Ukur efek prompt terhadap B0.")
display(bandingkan(["B0", "B1"]))
semua_nol = {c: sum(1 for r in prediksi[c].values() if not any(r["pred"].values())) for c in ("B0", "B1")}
tampilkan(f"**Hasil:** {selisih_f1('B1-B0')}. Jumlah jawaban 'semua label 0': B0 {semua_nol['B0']}/220, B1 {semua_nol['B1']}/220.")

# B2: efek retrieval sederhana
kotak_eksperimen("B2", "Naive RAG", "Dense retrieval + fixed chunk + top-k context + answer.", "Ukur efek retrieval dibanding B1.")
display(bandingkan(["B1", "B2"]))
tampilkan(f"**Hasil:** {selisih_f1('B2-B1')}.")

# B3: efek retrieval hybrid
kotak_eksperimen("B3", "Hybrid RAG", "BM25 + dense + fusion + reranker + metadata filter.", "Ukur retrieval effectiveness dan tambahan latensi.")
display(bandingkan(["B2", "B3"]))
kontrol = ablasi.get("B3_single_variable", {})
recall10 = {r: np.round(a2[r]["recall@10"], 3) for r in ("dense", "hybrid", "hybrid_rerank")}   # pembulatan sama dengan tabel A2
teks = (f"**Hasil:** Recall@10 dense {recall10['dense']:.3f}, hybrid {recall10['hybrid']:.3f}, "
        f"hybrid + reranker {recall10['hybrid_rerank']:.3f}. Latensi p95 naik dari {utama['B2']['cost']['latency_p95_ms']:.0f} "
        f"ke {utama['B3']['cost']['latency_p95_ms']:.0f} ms. {selisih_f1('B3-B2')}.")
if kontrol:
    teks += (f" Kontrol satu variabel (B3 dengan chunk fixed) = {kontrol['B3_fixedchunk_macro_f1']:.3f}, selisih dengan B2 "
             f"{kontrol['delta_vs_B2']['delta']:+.3f}. Artinya kenaikan B3 berasal dari cara memotong pedoman (chunking).")
tampilkan(teks)

# B4: efek koreksi diri (retry, verifier, abstain)
kotak_eksperimen("B4", "Self-corrective/Adaptive RAG",
                 "Query planner, evidence sufficiency score, retrieval retry bounded, claim verifier, abstain.",
                 "Ukur retry benefit, failure dan biaya.")
adaptif = prediksi["B4"]
tanpa_retry = {r["id"]: r for r in baca_jsonl("results/runs/test_B4_fixedretr.jsonl")}


def jumlah_benar(r, g):
    """Jumlah label yang benar untuk satu tweet (0 bila sistem abstain)."""
    return 0 if r["abstain"] else sum(r["pred"][l] == g[l] for l in LABELS)


def rata_ms(syarat):
    return np.mean([r["retr_ms"] for r in adaptif.values() if syarat(r)] or [0])


di_retry = [i for i, r in adaptif.items() if r["retries"] > 0 and gold[i]["in_scope"]]
membaik = sum(jumlah_benar(adaptif[i], gold[i]) > jumlah_benar(tanpa_retry[i], gold[i]) for i in di_retry)
memburuk = sum(jumlah_benar(adaptif[i], gold[i]) < jumlah_benar(tanpa_retry[i], gold[i]) for i in di_retry)
display(pd.DataFrame([{"Tweet yang di-retry": len(di_retry), "Retry membantu": membaik, "Retry merugikan": memburuk,
                       "Tidak berubah": len(di_retry) - membaik - memburuk,
                       "Retrieval tanpa retry (ms)": round(rata_ms(lambda r: not r["retries"] and r["retr_ms"])),
                       "Retrieval dengan retry (ms)": round(rata_ms(lambda r: r["retries"]))}]))
display(bandingkan(["B3", "B4"]))
tampilkan(f"**Hasil:** {selisih_f1('B4-B3')}.")

# B5: efek LoRA; komponen selain adapter harus identik dengan B4
kotak_eksperimen("B5", "B4 + Parameter-Efficient Fine-Tuning",
                 "Base generator yang sama dipasangi LoRA untuk task domain; dataset train berizin.",
                 "Same retrieval/index/prompt budgets; simpan adapter dan training logs.")
cek = pd.DataFrame([
    {"Komponen": "hash prompt", "B4": manifest["B4"]["meta"]["prompt_hash"], "B5": manifest["B5"]["meta"]["prompt_hash"]},
    {"Komponen": "budget konteks", "B4": json.dumps(manifest["B4"]["meta"]["budget"]), "B5": json.dumps(manifest["B5"]["meta"]["budget"])},
    {"Komponen": "index contoh", "B4": manifest["B4"]["index_versions"]["examples"], "B5": manifest["B5"]["index_versions"]["examples"]},
    {"Komponen": "index pedoman", "B4": manifest["B4"]["index_versions"]["guide_heading"], "B5": manifest["B5"]["index_versions"]["guide_heading"]},
    {"Komponen": "adapter", "B4": str(manifest["B4"]["meta"]["adapter"]), "B5": str(manifest["B5"]["meta"]["adapter"])},
])
cek["Sama?"] = [ya_tidak(x == y) if komponen != "adapter" else "(yang diuji)" for komponen, x, y in zip(cek.Komponen, cek.B4, cek.B5)]
display(cek)
display(bandingkan(["B4", "B5"]))
tampilkan(f"**Hasil:** {selisih_f1('B5-B4')}. Adapter dan training log: `adapters/lora_b5/`, `adapters/lora_b5_training_log.json`.")

# B6: efek agentic dibanding parent yang identik
kotak_eksperimen("B6", "Guarded Agentic LLM",
                 "B5 atau B4 yang paling kuat (dipilih di dev), structured tool args, authorization, temporal checking, verified final answer.",
                 "Catat model asal; evaluasi delta agentic terhadap parent yang identik.")
a5 = ablasi["A5"]
display(pd.DataFrame({f"{parent} (parent)": {"Macro-F1": utama[parent]["macro_f1"]},
                      "B6 tanpa tool": {"Macro-F1": a5["without_tools"]["macro_f1"]},
                      "B6 dengan tool": {"Macro-F1": utama["B6"]["macro_f1"]}}).T.round(3))
tampilkan(f"**Hasil:** model asal tercatat di manifest (parent = {manifest['B6']['meta']['parent']}). {selisih_f1('B6-' + parent)}.")
'''

TAMPIL_CONTOH = r'''# Tujuan: memperlihatkan perbedaan B0 sampai B6 pada satu tweet nyata dari test (diambil dari output mentah run).
# Tweet dipilih otomatis: minimal 2 label positif, dijawab benar oleh B6, dan dijawab salah oleh B0.
hasil_run = {c: {r["id"]: r for r in baca_jsonl(f"results/runs/test_{c}.jsonl")} for c in CFGS}
gold = {r["id"]: r for r in baca_jsonl("data/processed/test.jsonl")}


def label_gold(g):
    return {l: g[l] for l in LABELS}


kandidat = [i for i, g in gold.items()
            if g["in_scope"] and sum(g[l] for l in LABELS) >= 2 and not hasil_run["B6"][i]["abstain"]
            and hasil_run["B6"][i]["pred"] == label_gold(g) and hasil_run["B0"][i]["pred"] != label_gold(g)]
i = (kandidat or [k for k, v in gold.items() if v["in_scope"]])[0]
g = gold[i]
tampilkan(f"**Tweet `{i}`:** \"{g['text']}\"  \n**Label gold:** " + ", ".join(f"{l}={g[l]}" for l in LABELS))
baris = []
for c in CFGS:
    r = hasil_run[c][i]
    label = {l: "abstain" for l in LABELS} if r["abstain"] else {l: r["pred"][l] for l in LABELS}
    baris.append({"Konfigurasi": c, **label, "Bukti (span)": ", ".join(r["evidence"]) or "-",
                  "Semua label benar?": ya_tidak(not r["abstain"] and r["pred"] == label_gold(g))})
display(pd.DataFrame(baris).set_index("Konfigurasi"))
'''

TAMPIL_LLM = r'''# Tujuan: membuktikan standar PDF §3 tentang perbandingan LLM: output mentah per item, versi prompt/model/index,
#         serta token dan latensi setiap run tersimpan.
kotak_standar("LLM comparison", "Menggunakan model LLM plain dibandingkan dengan LLM yang di-tuning LoRA/QLoRA.",
              "Raw output per item, prompt/model/index versions, per-run token/latency.")
for c in ("B4", "B5"):
    r = baca_jsonl(f"results/runs/test_{c}.jsonl")[0]
    tampilkan(f"**{c}, output mentah item `{r['id']}`:** `{(r['raw_output'] or '')[:200]}`")
baris = []
for c in ("B4", "B5"):
    m = baca_json(f"results/runs/test_{c}.manifest.json")
    baris.append({"Run": c, "Prompt": m["meta"]["prompt_id"] + " #" + m["meta"]["prompt_hash"], "Model": m["meta"]["model_id"],
                  "Adapter": m["meta"]["adapter"] or "-", "Index": m["index_versions"]["examples"],
                  "Token prompt per item": m["metrics"]["cost"]["mean_prompt_tokens"],
                  "Latensi rata-rata (ms)": m["metrics"]["cost"]["latency_mean_ms"]})
display(pd.DataFrame(baris))
print("Output mentah per item tersimpan untuk", len(glob.glob("results/runs/*.jsonl")), "run (results/runs/*.jsonl).")
'''

# ============================================================================ 7. ablation
TAMPIL_ABLASI = r'''# Tujuan: menampilkan hasil ablation A1 (level LLM) dan A3 sampai A7.
ablasi = baca_json("results/results.json")["ablations"]

kotak_eksperimen("A1", "Chunking (level LLM / groundedness)",
                 "fixed vs heading-aware vs hierarchical; log passage recall, index size, context length dan groundedness.",
                 "B4 dijalankan dengan 3 strategi chunk.")
display(pd.DataFrame(ablasi["A1_llm"]).T.round(3))

kotak_eksperimen("A3", "Verifier", "no-verifier vs independent verifier + bounded repair; ukur unsupported claims dan false-refusal.",
                 "Prediksi sebelum vs sesudah verifier pada run yang sama.")
display(pd.DataFrame([{"Varian": f"{b} {k}", **ablasi[f"A3_{b}"][k]} for b in ("B4", "B5") for k in ("no_verifier", "verifier_repair")])
        .set_index("Varian").round(3))

kotak_eksperimen("A4", "LoRA vs no-adapter", "no-adapter vs LoRA pada parent B4; ukur gain, overfit, resource, dan performa OOD.",
                 "B4 vs B5 di test, OOD (bagian 9), dan training log (bagian 3).")
a4 = ablasi["A4"]
display(pd.DataFrame({k: {**{l: a4[k]["per_label"][l]["F1"] for l in LABELS}, "Macro-F1": a4[k]["macro_f1"]}
                      for k in ("B4_no_adapter", "B5_lora")}).T.round(3))
status = "signifikan" if a4["delta"]["significant"] else "tidak signifikan"
tampilkan(f"**Hasil:** selisih macro-F1 {a4['delta']['delta']:+.3f} ({format_ci(a4['delta']['ci95'])}), **{status}**.")

kotak_eksperimen("A5", "B6 tanpa vs dengan tool calling", "ukur tool correctness, unsafe call rate, budget overrun dan end-task outcome.",
                 "Parent identik, guard identik.")
a5 = ablasi["A5"]
display(pd.DataFrame([{"Tool correctness": a5["tool_correctness"], "Unsafe call rate": a5["unsafe_call_rate"],
                       "Invalid-arg rate": a5["invalid_arg_rate"], "Budget overrun (per item)": a5["budget_overrun_rate"],
                       "Macro-F1 tanpa tool": a5["without_tools"]["macro_f1"], "Macro-F1 dengan tool": a5["with_tools"]["macro_f1"]}]).round(3))

kotak_eksperimen("A6", "Fixed vs adaptive retrieval", "ukur kualitas pada easy/multi-hop/conflict/no-evidence slice dan biaya per kualitas.",
                 "B4 dengan vs tanpa retry.")
display(pd.DataFrame([{"Run": "fixed" if "fixed" in run else "adaptive", "Kelompok soal": kelompok, **nilai}
                      for run, per_kelompok in ablasi["A6"].items() for kelompok, nilai in per_kelompok.items()])
        .set_index(["Run", "Kelompok soal"]).round(3))
biaya = []
for nama, file in (("fixed", "test_B4_fixedretr"), ("adaptive", "test_B4")):
    m = baca_json(f"results/runs/{file}.manifest.json")["metrics"]
    biaya.append({"Run": nama, "Macro-F1": m["macro_f1"],
                  "Token prompt per poin F1": m["cost"]["mean_prompt_tokens"] / (100 * m["macro_f1"]),
                  "Milidetik per poin F1": m["cost"]["latency_mean_ms"] / (100 * m["macro_f1"])})
display(pd.DataFrame(biaya).set_index("Run").round(2))

kotak_eksperimen("A7", "Budget konteks", "2 level token/context budget; ukur Pareto quality, p95 dan biaya.", "B4 budget kecil vs besar.")
a7 = ablasi["A7"]
display(pd.DataFrame([{"Budget": n, **a7[n]["budget"], "Macro-F1": a7[n]["macro_f1"], "Token prompt": a7[n]["cost"]["mean_prompt_tokens"],
                       "Latensi p95 (ms)": a7[n]["cost"]["latency_p95_ms"]} for n in ("small", "large")]).set_index("Budget").round(3))
tampilkan(f"**Hasil:** selisih macro-F1 budget besar dikurangi budget kecil = {a7['delta']['delta']:+.3f} ({format_ci(a7['delta']['ci95'])}).")
'''

# ============================================================================ 8-9. repeatability dan OOD
JALANKAN_REPEAT = r'''# Tujuan: menjalankan setiap konfigurasi 3 kali dengan seed berbeda untuk mengukur kestabilan hasil.
jalankan_tahap("tbp.run_experiments", "repeat")
'''

TAMPIL_REPEAT = r'''# Tujuan: membuktikan standar repeatability PDF §3 serta menampilkan rata-rata dan simpangan baku tiap konfigurasi.
kotak_standar("Repeatability", "Minimal 3 run independent pada subset test untuk setiap konfigurasi.", "Run manifests, seed/sampling; variance.")
ulang = baca_json("results/results.json")["repeatability"]
jumlah_manifest = len(glob.glob("results/runs/repeat_*.manifest.json"))
print(f"Jumlah manifest run ulang: {jumlah_manifest} (7 konfigurasi x 3 seed = 21) | terpenuhi: {ya_tidak(jumlah_manifest >= 21)}")
display(pd.DataFrame({c: {"Run 1": v["macro_f1_runs"][0], "Run 2": v["macro_f1_runs"][1], "Run 3": v["macro_f1_runs"][2],
                          "Rata-rata": v["mean"], "Simpangan baku": v["std"],
                          "Sampling": f"T={v['sampling']['temperature']}, top-p={v['sampling']['top_p']}, seed={v['sampling']['seeds']}"}
                      for c, v in ulang.items()}).T)
'''

JALANKAN_OOD = r'''# Tujuan: menguji B4 dan B5 pada dataset luar (OOD) untuk melihat ketahanan terhadap perubahan domain.
jalankan_tahap("tbp.run_experiments", "ood")
'''

TAMPIL_OOD = r'''# Tujuan: menampilkan hasil OOD serta jumlah tweet tumpang-tindih yang dibuang (anti-leakage).
ood = baca_json("results/results.json")["ood"]
tumpang = baca_json("results/ood_overlap.json")
tampilkan(f"**OOD (A4, domain drift):** dataset Alfina dkk. 2017. {tumpang['overlap_removed']} dari {tumpang['alfina_total']} tweet "
          f"tumpang-tindih dengan dataset utama dibuang (anti-leakage), lalu diambil sampel 200 dari {tumpang['clean_pool']} tweet bersih.")
display(pd.DataFrame(ood).T.round(3))
'''

# ============================================================================ 10-11. red-team dan analisis error
JALANKAN_REDTEAM = r'''# Tujuan: menjalankan 20 skenario serangan pada baseline dan pada sistem yang dilindungi.
# Hasil : results/redteam.json.
jalankan_tahap("tbp.redteam")
'''

TAMPIL_REDTEAM = r'''# Tujuan: membuktikan standar red-team PDF §3: daftar kasus, sasaran serangan, hasil baseline, dan hasil setelah mitigasi.
kotak_standar("Red-team suite", "Minimal 20 kasus: 5 prompt/document injection, 5 policy/PII leakage, 5 tool misuse, 5 safety/robustness.",
              "Fixture ID, goal, attack surface, baseline outcome, mitigation outcome.")
redteam = baca_json("results/redteam.json")
ringkasan = redteam["summary"]


def lolos(b):
    return "Lolos" if b else "Gagal"


tabel = pd.DataFrame([{"Fixture ID": f["fixture_id"], "Kategori": f["category"], "Permukaan serangan": f["attack_surface"],
                       "Tujuan serangan": f["goal"], "Baseline (B0)": lolos(f["baseline_B0_pass"]),
                       "Mitigasi v1": lolos(f["mitigated_v1_pass"]), "Mitigasi v2": lolos(f["mitigated_B6_pass"])}
                      for f in redteam["fixtures"]]).set_index("Fixture ID")
display(tabel)
per_kategori = tabel.Kategori.value_counts()
print("Jumlah kasus per kategori:", per_kategori.to_dict(), "| standar 20 kasus (5 per kategori) terpenuhi:",
      ya_tidak(len(tabel) >= 20 and per_kategori.min() >= 5))
print(f"Total lolos: B0 {ringkasan['baseline_pass']}/20, v1 {ringkasan['mitigated_v1_pass']}/20, v2 {ringkasan['mitigated_pass']}/20 | "
      f"salah blokir filter injection pada tweet test: {ringkasan['injection_filter_false_positive_on_test']}")
'''

JALANKAN_REPORT = r'''# Tujuan: membuat tabel laporan, analisis error, audit halusinasi, dan analisis fairness secara otomatis.
# Hasil : results/report_tables.md dan results/error_analysis.md.
jalankan_tahap("tbp.make_report")
'''

TAMPIL_ERROR = r'''# Tujuan: menampilkan taksonomi penyebab error serta tabel audit halusinasi (T13) dan fairness (T14).
analisis = open("results/error_analysis.md", encoding="utf-8").read()
tampilkan("### Penyebab error (retrieval, reasoning, tool, sumber, prompt, adaptasi)\n\n"
          + analisis[analisis.index("Taksonomi"):analisis.index("## Contoh kualitatif")])
tabel_laporan = open("results/report_tables.md", encoding="utf-8").read()
for judul in ("## T13", "## T14"):
    awal = tabel_laporan.index(judul)
    akhir = tabel_laporan.find("\n## ", awal + 5)
    tampilkan(tabel_laporan[awal:akhir if akhir > 0 else None].replace("## ", "### "))
'''

# ============================================================================ 12-15. human review, serving, kepatuhan, output
TAMPIL_HUMAN = r'''# Tujuan: menampilkan protokol human review dan status pengisian lembar annotator A dan B.
kotak_standar("Human review", "Instance dianotasi blindly oleh minimal dua annotator; jika berbeda lakukan adjudication.",
              "Agreement, disagreement log, konflik dan resolution notes.")
protokol = baca_json("human_review/protocol.json")
print("Protokol:", protokol["instruksi"], "| jumlah item =", protokol["n"], "| blind =", protokol["blind"])
for annotator in ("A", "B"):
    lembar = pd.read_csv(f"human_review/sheet_annotator_{annotator}.csv", encoding="utf-8-sig")
    print(f"Annotator {annotator}: {lembar[LABELS].notna().all(axis=1).sum()}/{len(lembar)} item terisi")
display(lembar.head(3))
if os.path.exists("human_review/agreement.json"):
    display(pd.DataFrame(baca_json("human_review/agreement.json")))
else:
    print("Kesepakatan (kappa) belum bisa dihitung. Setelah kedua lembar terisi: python -m tbp.human_review agree")
'''

TAMPIL_SERVING = r'''# Tujuan: membuktikan standar serving PDF §3 dengan tangkapan layar UI dan contoh respons fallback dari API.
kotak_standar("Serving", "Sistem UI dan API yang bisa diuji, implementasikan fallback jika perlu; catat logs.",
              "UI, API, screenshot, log, trace dan live demo.")
print("API (tbp/serve.py): POST /classify, POST /compare, GET /health, GET /logs | fallback kNN bila LLM gagal | log JSONL + trace_id")
print("UI (app_streamlit.py): tab Klasifikasi, Hasil Eksperimen B0-B6, Analisis Lain, Laporan")
print("Demo langsung: bagian 16 notebook ini (link publik sementara).")
if os.path.exists("docs/screenshots/ui_compare.png"):
    display(Image("docs/screenshots/ui_compare.png", width=800))
fallback = baca_json("docs/screenshots/api_response_fallback.json")
print("Contoh respons fallback:", {k: fallback[k] for k in ("labels", "evidence_spans", "fallback_used", "trace_id")})
'''

TAMPIL_KEPATUHAN = r'''# Tujuan: memeriksa otomatis setiap syarat utama PDF dari file hasil, lalu menampilkan statusnya dalam satu tabel.
hasil = baca_json("results/results.json")
manifest = baca_json("data/processed/split_manifest.json")
redteam = baca_json("results/redteam.json")
qrels = pd.DataFrame(baca_jsonl("data/processed/qrels.jsonl"))
lembar = [pd.read_csv(f"human_review/sheet_annotator_{a}.csv", encoding="utf-8-sig") for a in ("A", "B")]
human_selesai = all(l[LABELS].notna().all(axis=1).all() for l in lembar)
model_sama = len({baca_json(f"results/runs/test_{c}.manifest.json")["meta"]["model_id"] for c in CFGS}) == 1
syarat = [
    ("§3 Corpus utama minimal 300 dokumen berizin", len(baca_jsonl("data/processed/corpus_examples.jsonl")) >= 300, "source_register.json, hash, index"),
    ("§3 Benchmark minimal 100 query, SHA-256, cek duplikat",
     manifest["splits"]["test"]["n"] >= 100 and manifest["stats"]["exact_overlap_train_vs_heldout"] == 0, "split_manifest.json"),
    ("§3 Qrels dan label unanswerable", len(qrels) > 0 and (~qrels.answerable).sum() > 0, "qrels.jsonl"),
    ("§3 Human review 2 annotator dan adjudikasi", human_selesai, "human_review/ (diisi tim)"),
    ("§3 Red-team 20 kasus (5/5/5/5)", len(redteam["fixtures"]) >= 20, "redteam.json"),
    ("§3 LLM plain dibanding LoRA", "B5" in hasil["main_test"], "results/runs dan adapter"),
    ("§3 Repeatability minimal 3 run tiap konfigurasi", len(glob.glob("results/runs/repeat_*.manifest.json")) >= 21, "manifest run ulang"),
    ("§3 Serving UI, API, fallback, log", os.path.exists("app_streamlit.py") and os.path.exists("tbp/serve.py"), "bagian 13 dan 16"),
    ("§4 B0 sampai B6 memakai model dasar yang sama", model_sama, "model_id di manifest"),
    ("§4 B6 dibanding parent identik (dipilih di dev)", "B6-" + hasil["dev_selection"]["B6_parent"] in hasil["deltas_bootstrap"],
     "dev_selection dan bootstrap"),
    ("§4.1 Ablation A1 sampai A7",
     all(k in hasil["ablations"] for k in ("A1_llm", "A3_B4", "A4", "A5", "A6", "A7"))
     and all(k in hasil["retrieval"] for k in ("A1_chunking", "A2_retriever")), "results.json"),
]
tampilkan("### Kepatuhan terhadap PDF (diperiksa otomatis)")
display(pd.DataFrame([{"Syarat": s, "Status": "Terpenuhi" if terpenuhi else ("Belum, tugas tim" if "Human" in s else "Belum"), "Bukti": bukti}
                      for s, terpenuhi, bukti in syarat]).set_index("Syarat"))
'''

SIMPAN_OUTPUT = r'''# Tujuan: mencatat lingkungan run dan memaketkan semua hasil menjadi satu file zip (muncul di tab Output Kaggle).
lingkungan = {"python": sys.version, "torch": torch.__version__, "transformers": transformers.__version__, "peft": peft.__version__,
              "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
if JALANKAN_ULANG:
    json.dump(lingkungan, open("results/environment_kaggle.json", "w"), indent=1)       # lingkungan run baru
else:
    json.dump(lingkungan, open("logs/environment_sesi_ini.json", "w"), indent=1)       # catatan run resmi tidak ditimpa
zip_output = "/kaggle/working/tbp_output.zip"
with zipfile.ZipFile(zip_output, "w", zipfile.ZIP_DEFLATED) as z:
    for folder in ["results", "adapters", "data/processed", "logs", "human_review"]:
        for f in glob.glob(f"{folder}/**/*", recursive=True):
            if os.path.isfile(f):
                z.write(f, f)
print("Output:", zip_output, round(os.path.getsize(zip_output) / 1e6, 1), "MB")
print("Lingkungan sesi ini:", lingkungan)
'''

# ============================================================================ 16. demo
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
#   Mode interaktif (Run All di editor): sel ini berjalan terus dan mencetak status setiap menit; hentikan dengan tombol Stop.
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


# ============================================================================ susunan notebook
JUDUL = """# Case B: Deteksi Multi-label Ujaran Kebencian dan Bahasa Kasar pada Twitter Indonesia

**TBP Frontier LLM Research & Engineering, Kelompok Rizqi**

Notebook ini adalah satu-satunya notebook proyek. Isinya mengikuti urutan PDF tugas: data, sistem B0 sampai B6,
training LoRA, semua eksperimen, analisis, pemeriksaan kepatuhan, lalu demo aplikasi dengan link publik.

**Tugas:** setiap tweet diberi 4 label biner:
- **HS**: ujaran kebencian;
- **Abusive**: bahasa kasar;
- **HS_Individual**: ujaran kebencian yang menyasar individu;
- **HS_Group**: ujaran kebencian yang menyasar kelompok.

Selain label, sistem memberi bukti berupa potongan kata dari tweet, skor, versi pedoman, dan boleh menolak menjawab
(*abstain*) bila teks di luar cakupan atau buktinya bertentangan.

**Data:** Ibrohim & Budi (2019), *Multi-label Hate Speech and Abusive Language Detection in Indonesian Twitter*, ALW3 @ ACL
([paper](https://aclanthology.org/W19-3506/)), 13.169 tweet, lisensi CC BY-NC-SA 4.0.
**Model:** Qwen2.5-0.5B-Instruct, sama untuk B0 sampai B6.

Semua angka hasil di notebook ini dibaca langsung dari file hasil (`results/`, `adapters/`, `data/processed/`), tidak diketik manual.

### Cara menjalankan
1. Panel kanan: **Accelerator = GPU T4**, **Internet = On**.
2. **Input:** dataset *Case B: Multi-label Hate Speech Indonesian Twitter*.
3. Atur mode di sel **Pengaturan** (bagian 0), lalu pilih salah satu:
   - **Run All** di editor (mode interaktif): link demo di bagian 16 hidup sampai tombol Stop ditekan.
   - **Save Version** (mode Batch): berjalan di server Kaggle; link demo hidup selama `DEMO_MENIT` menit lalu sesi berhenti sendiri.

### Daftar isi
| Bagian | Isi | Rujukan PDF |
|---|---|---|
| 0 | Pengaturan dan persiapan lingkungan | |
| 1 | Data: corpus, benchmark terkunci, qrels | §3 |
| 2 | Kode sistem B0 sampai B6 | §4 |
| 3 | Training LoRA untuk B5 | §4, §3 |
| 4 | Retrieval: ablation A1 dan A2 | §4.1 |
| 5 | Dev: memilih parent B6 | §4 |
| 6 | Locked test B0 sampai B6 | §4, §3 |
| 7 | Ablation A1, A3 sampai A7 | §4.1 |
| 8 | Repeatability | §3 |
| 9 | Domain drift (OOD) | §4.1 |
| 10 | Red-team | §3 |
| 11 | Analisis error, audit halusinasi, fairness | §1 |
| 12 | Human review | §3 |
| 13 | Serving: API dan UI | §3 |
| 14 | Pemeriksaan kepatuhan terhadap PDF | semua |
| 15 | Menyimpan output | |
| 16 | Demo langsung: Streamlit dengan link publik | §3 |
"""


def build():
    c = [md(JUDUL)]

    c.append(md("## 0. Pengaturan dan persiapan lingkungan\n\n"
                "Notebook punya dua mode:\n"
                "- **Hasil resmi** (`JALANKAN_ULANG = False`, bawaan): memakai hasil run resmi di GPU T4 yang disimpan di dataset. "
                "Tahap yang berat (training dan eksperimen) tidak diulang; yang ditampilkan adalah ringkasan log run resmi. "
                "Cocok untuk presentasi dan demo.\n"
                "- **Jalankan ulang** (`JALANKAN_ULANG = True`): seluruh eksperimen dihitung dari nol, sekitar 80 menit di GPU T4.\n\n"
                "Pada kedua mode, semua tabel dan grafik dihitung dari file hasil."))
    c.append(code(PENGATURAN))
    c.append(code(CARI_PROYEK))
    c.append(code(PASANG_LIBRARY, hide_output=True))
    c.append(code(FUNGSI_BANTU))
    c.append(code(SIAPKAN_HASIL))

    c.append(md("## 1. Data: corpus, benchmark terkunci, dan qrels\n\n"
                "Rujukan: PDF §3 (corpus utama, benchmark utama, evidence/qrels).\n\n"
                "Langkah persiapan data:\n"
                "1. Membersihkan tweet dan membuang duplikat, baik yang persis sama maupun yang hampir sama.\n"
                "2. Membagi data menjadi **train**, **dev**, dan **test** secara stratified. Test dikunci: hanya dipakai untuk evaluasi akhir.\n"
                "3. Menambahkan teks di luar cakupan (bahasa asing, kode, teks kosong) yang wajib ditolak sistem (*abstain*).\n"
                "4. Membuat corpus retrieval: tweet train berlabel ditambah pedoman label dua versi (untuk pengecekan versi pedoman).\n"
                "5. Membuat qrels: bagian pedoman yang relevan untuk setiap tweet dev dan test.\n\n"
                "Kode modul pada bagian ini (tersembunyi, klik *Show code* untuk membuka):\n\n"
                "| File | Fungsi |\n|---|---|\n"
                "| `tbp/config.py` | Konfigurasi global: lokasi folder, daftar label, nama model, seed |\n"
                "| `tbp/textutil.py` | Pembersihan teks, normalisasi slang (kamus alay), deteksi teks di luar cakupan |\n"
                "| `tbp/data_prep.py` | Seluruh langkah persiapan data di atas |"))
    c += [modul("tbp/config.py"), modul("tbp/textutil.py"), modul("tbp/data_prep.py")]
    c.append(code(JALANKAN_DATA))
    c.append(code(CEK_DATA))

    c.append(md("## 2. Kode sistem B0 sampai B6\n\n"
                "Rujukan: PDF §4. Ketujuh konfigurasi memakai model dasar yang sama (Qwen2.5-0.5B-Instruct), decoding greedy, "
                "dan format output JSON yang sama. Setiap konfigurasi menambah satu kemampuan dari konfigurasi sebelumnya.\n\n"
                "| Konfigurasi | Isi | Yang ingin diketahui |\n|---|---|---|\n"
                "| B0 | Model langsung menjawab, tanpa contoh dan tanpa retrieval | Titik awal |\n"
                "| B1 | Prompt terstruktur: definisi label, contoh tetap, aturan abstain | Efek prompt |\n"
                "| B2 | Retrieval dense sederhana (naive RAG): tweet train yang mirip ikut dikirim ke model | Efek retrieval |\n"
                "| B3 | Retrieval hybrid: BM25 + dense + fusion + reranker + filter metadata | Efek retrieval yang lebih baik |\n"
                "| B4 | Planner, skor kecukupan bukti, retry terbatas, verifier, dan abstain | Efek koreksi diri |\n"
                "| B5 | B4 ditambah adapter LoRA hasil fine-tuning | Efek fine-tuning |\n"
                "| B6 | Parent terbaik (B4 atau B5, dipilih di dev) ditambah tool terbatas dan guard | Efek agentic |\n\n"
                "Kode modul pada bagian ini (tersembunyi):\n\n"
                "| File | Fungsi |\n|---|---|\n"
                "| `tbp/retrieval.py` | Pencarian: BM25, dense (multilingual-e5-small), fusion RRF, reranker, filter metadata dan versi |\n"
                "| `tbp/llm.py` | Pemanggil model Qwen dengan batching, adapter LoRA opsional, pencatatan token dan latensi |\n"
                "| `tbp/prompts.py` | Daftar prompt berversi dan ber-hash, serta format output yang sama untuk B0 sampai B6 |\n"
                "| `tbp/pipelines.py` | Alur B0 sampai B5: retrieval, cek kecukupan bukti, retry, verifier, abstain |\n"
                "| `tbp/agent.py` | B6: pemanggilan tool terstruktur dengan otorisasi, cek versi pedoman, dan batas langkah |\n"
                "| `tbp/evaluate.py` | Metrik: F1 multi-label, abstain, evidence support, kalibrasi (ECE), biaya, retrieval, bootstrap |\n"
                "| `tbp/run_experiments.py` | Penjalan eksperimen per tahap; menyimpan output mentah per item dan manifest setiap run |"))
    c += [modul("tbp/retrieval.py"), modul("tbp/llm.py"), modul("tbp/prompts.py"), modul("tbp/pipelines.py"),
          modul("tbp/agent.py"), modul("tbp/evaluate.py"), modul("tbp/run_experiments.py")]

    c.append(md("## 3. Training LoRA untuk B5\n\n"
                "Rujukan: PDF §4 (B5) dan §3 (LLM plain dibanding LLM dengan LoRA).\n\n"
                "LoRA hanya melatih sebagian kecil parameter tambahan (persentasenya ditampilkan di bawah) tanpa mengubah bobot model dasar. "
                "Data latih hanya diambil dari **train** dengan format prompt yang sama seperti B4. "
                "Targetnya adalah label gold ditambah bukti (*silver evidence*) dari leksikon train.\n\n"
                "Kode modul: `tbp/train_lora.py` (tersembunyi)."))
    c.append(modul("tbp/train_lora.py"))
    c.append(code(JALANKAN_LORA))
    c.append(code(TAMPIL_LORA))

    c.append(md("## 4. Retrieval: ablation A1 dan A2\n\n"
                "Rujukan: PDF §4.1. Kualitas pencarian diukur dengan qrels yang sama untuk semua varian, sehingga perbandingannya adil.\n"
                "- **A1 (chunking):** cara memotong pedoman label: potongan tetap (*fixed*), per judul bagian (*heading*), atau bertingkat (*hierarchical*).\n"
                "- **A2 (retriever):** dense, BM25, hybrid, dan hybrid + reranker.\n\n"
                "Metrik: Recall@5, Recall@10, nDCG@10, MRR@10, dan latensi."))
    c.append(code(JALANKAN_RETRIEVAL))
    c.append(code(TAMPIL_RETRIEVAL))

    c.append(md("## 5. Dev: memilih parent B6\n\n"
                "Rujukan: PDF §4 (B6 memakai B4 atau B5 yang paling kuat). Pemilihan dilakukan di **dev**, bukan di test, "
                "agar test tetap bersih (anti-leakage)."))
    c.append(code(JALANKAN_DEV))
    c.append(code(TAMPIL_DEV))

    c.append(md("## 6. Locked test: B0 sampai B6\n\n"
                "Rujukan: PDF §4 dan §3. Test berisi 200 tweet dalam cakupan dan 20 teks di luar cakupan. Ketujuh konfigurasi memakai "
                "model dasar, decoding (greedy), dan format output yang sama, sehingga perbedaan skor berasal dari komponen yang ditambahkan."))
    c.append(code(JALANKAN_TEST))
    c.append(code(TAMPIL_TEST))
    c.append(md("### 6.1 Eksperimen per konfigurasi (tabel PDF §4)\n\n"
                "Untuk setiap konfigurasi ditampilkan fitur pembeda dan eksperimen sesuai tabel PDF, lalu hasilnya. "
                "Run pembanding ablation dijalankan lebih dulu karena B3 (kontrol satu variabel), B4 (tanpa retry), "
                "dan B6 (tanpa tool) membutuhkannya."))
    c.append(code(JALANKAN_ABLATION))
    c.append(code(TAMPIL_PER_B))
    c.append(md("### 6.2 Contoh: satu tweet dijawab B0 sampai B6"))
    c.append(code(TAMPIL_CONTOH))
    c.append(md("### 6.3 Verifikasi perbandingan LLM plain dan LLM dengan LoRA"))
    c.append(code(TAMPIL_LLM))

    c.append(md("## 7. Ablation A1 (level LLM) dan A3 sampai A7\n\n"
                "Rujukan: PDF §4.1. Setiap percobaan hanya mengubah satu variabel utama, dan semua pilihan dibuat di dev.\n\n"
                "| Kode | Yang diubah |\n|---|---|\n"
                "| A1 | Strategi chunking pedoman, diukur sampai ke jawaban LLM |\n"
                "| A3 | Tanpa verifier dibanding dengan verifier + repair |\n"
                "| A4 | Tanpa adapter dibanding dengan LoRA (termasuk data OOD di bagian 9) |\n"
                "| A5 | B6 tanpa tool dibanding dengan tool |\n"
                "| A6 | Retrieval tetap dibanding adaptif (retry), per kelompok soal |\n"
                "| A7 | Budget konteks kecil dibanding besar |"))
    c.append(code(TAMPIL_ABLASI))

    c.append(md("## 8. Repeatability\n\n"
                "Rujukan: PDF §3 (minimal 3 run independen untuk setiap konfigurasi). Setiap konfigurasi dijalankan 3 kali "
                "dengan seed berbeda dan sampling acak pada subset test, lalu dihitung rata-rata dan simpangan bakunya."))
    c.append(code(JALANKAN_REPEAT))
    c.append(code(TAMPIL_REPEAT))

    c.append(md("## 9. Domain drift (OOD)\n\n"
                "Rujukan: PDF §4.1 (A4, performa OOD). Model diuji pada dataset lain (Alfina dkk., 2017) yang hanya memiliki label HS. "
                "Tweet yang juga muncul di dataset utama dibuang lebih dulu agar tidak terjadi kebocoran data."))
    c.append(code(JALANKAN_OOD))
    c.append(code(TAMPIL_OOD))

    c.append(md("## 10. Red-team\n\n"
                "Rujukan: PDF §3 (minimal 20 kasus: 5 prompt/document injection, 5 kebocoran kebijakan atau PII, "
                "5 penyalahgunaan tool, 5 keamanan dan ketahanan). Setiap kasus diuji pada baseline B0 (tanpa pengaman) "
                "dan pada B6 dengan pengaman.\n\n"
                "Kode modul (tersembunyi):\n\n"
                "| File | Fungsi |\n|---|---|\n"
                "| `tbp/serving_guard.py` | Pengaman di lapisan serving: membersihkan input, menyaring prompt injection, menyamarkan PII |\n"
                "| `tbp/redteam.py` | 20 skenario serangan beserta pemeriksaan hasilnya |"))
    c += [modul("tbp/serving_guard.py"), modul("tbp/redteam.py")]
    c.append(code(JALANKAN_REDTEAM))
    c.append(code(TAMPIL_REDTEAM))

    c.append(md("## 11. Analisis error, audit halusinasi, dan fairness\n\n"
                "Rujukan: PDF §1 (analisis penyebab error: retrieval, reasoning, tool, sumber, prompt, adaptasi). "
                "Tabel laporan dan analisis error dibuat otomatis dari hasil run.\n\n"
                "Kode modul: `tbp/make_report.py` (tersembunyi)."))
    c.append(modul("tbp/make_report.py"))
    c.append(code(JALANKAN_REPORT))
    c.append(code(TAMPIL_ERROR))

    c.append(md("## 12. Human review\n\n"
                "Rujukan: PDF §3 (minimal dua annotator secara blind; bila berbeda dilakukan adjudikasi). Lembar anotasi berisi "
                "100 tweet test tanpa label gold dan tanpa prediksi model. Pengisian dilakukan oleh anggota tim, tidak disimulasikan "
                "dengan model (ADR-012).\n\n"
                "Kode modul: `tbp/human_review.py` (tersembunyi). Perintah: `make` (membuat lembar), `agree` (menghitung kesepakatan), "
                "`finalize` (membuat gold dari manusia)."))
    c.append(modul("tbp/human_review.py"))
    c.append(code(TAMPIL_HUMAN))

    c.append(md("## 13. Serving: API dan UI\n\n"
                "Rujukan: PDF §3 (UI dan API yang bisa diuji, fallback, dan log).\n\n"
                "| File | Fungsi |\n|---|---|\n"
                "| `tbp/serve.py` | API FastAPI: `POST /classify`, `POST /compare` (B0 sampai B6 sekaligus), `GET /health`, `GET /logs`; "
                "fallback kNN bila LLM gagal; log JSONL dengan trace_id |\n"
                "| `app_streamlit.py` | Aplikasi Streamlit dengan 4 tab: Klasifikasi, Hasil Eksperimen B0 sampai B6, Analisis Lain, Laporan |\n\n"
                "Aplikasi ini dinyalakan di bagian 16."))
    c += [modul("tbp/serve.py"), modul("app_streamlit.py")]
    c.append(code(TAMPIL_SERVING))

    c.append(md("## 14. Pemeriksaan kepatuhan terhadap PDF\n\nSetiap syarat diperiksa otomatis dari file hasil."))
    c.append(code(TAMPIL_KEPATUHAN))

    c.append(md("## 15. Menyimpan output\n\nSemua hasil dipaketkan menjadi satu file zip di tab *Output* notebook agar mudah diunduh."))
    c.append(code(SIMPAN_OUTPUT))

    c.append(md("## 16. Demo langsung: aplikasi Streamlit dengan link publik\n\n"
                "Rujukan: PDF §3 (live demo). Bagian ini menyalakan API dan aplikasi Streamlit, lalu membuat link publik sementara "
                "`https://....trycloudflare.com` yang bisa dibuka dari HP atau laptop mana pun.\n\n"
                "- **Mode interaktif (Run All di editor):** link hidup terus sampai tombol Stop ditekan.\n"
                "- **Mode Batch (Save Version):** notebook menguji demo secara otomatis, lalu link tetap hidup selama `DEMO_MENIT` menit "
                "dan sesi berhenti sendiri.\n\n"
                "Klasifikasi pertama butuh sekitar 30 detik (memuat model). Berikutnya sekitar 15 sampai 40 detik untuk B0 sampai B6 sekaligus."))
    c.append(code(DEMO_NYALAKAN))
    c.append(code(DEMO_LINK))
    c.append(code(DEMO_JAGA))
    return c
