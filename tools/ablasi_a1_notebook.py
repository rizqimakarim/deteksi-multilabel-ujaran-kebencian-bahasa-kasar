"""Generator notebook 3 (ablasi A1 tambahan: pedoman utuh tanpa chunking dan tanpa pedoman).

Notebook ini tidak mengubah notebook 1 dan 2. Inputnya sama dengan notebook demo:
  1. Dataset proyek: kode (tbp/) dan file input.
  2. Output notebook 1 (eksperimen): tbp_output.zip berisi data olahan, index, dan hasil A1 resmi.
Yang dijalankan hanya B4 pada data test untuk dua varian baru, ditambah satu run heading sebagai cek ulang.
Setiap sel kode diawali komentar "# Tujuan:". Notebook ditulis tanpa emoji.

    python tools/ablasi_a1_notebook.py rizqimakarim     (membuat dist/ablasi-a1-tanpa-chunking-case-b-hate-speech/)
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo_notebook import PATH_INPUT  # noqa: E402
from story_notebook import code, langkah, md  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SLUG = "ablasi-a1-tanpa-chunking-case-b-hate-speech"
TITLE = "Ablasi A1 Tanpa Chunking - Case B Hate Speech"
DATASET_SLUG = "case-b-multi-label-hate-speech-indonesian-twitter"
NOTEBOOK1_SLUG = "case-b-multilabel-hate-speech-indonesian-twitter"

PASANG_LIBRARY = r'''# Tujuan: memasang library model dan pencarian dengan versi yang sama dengan notebook eksperimen (output disembunyikan).
!pip install -q transformers==5.23.0 peft==0.22.0 accelerate==1.16.0 sentence-transformers==6.3.0 rank-bm25==0.2.2
'''

IMPORT_LIBRARY = r'''# Tujuan: memuat library yang dipakai notebook, lalu mengecek GPU yang aktif.
import glob
import json
import os
import shutil
import sys
import time
import zipfile

import matplotlib.pyplot as plt
import pandas as pd
import torch
from IPython.display import display

print("Python :", sys.version.split()[0])
print("PyTorch:", torch.__version__)
print("GPU    :", torch.cuda.get_device_name(0) if torch.cuda.is_available()
      else "tidak terdeteksi (aktifkan Accelerator = GPU T4 di panel kanan)")
'''

SIAPKAN_KERJA = r'''# Tujuan: menyiapkan folder kerja: kode dari dataset, lalu data olahan, index, dan hasil resmi dari output notebook eksperimen.
FOLDER_KERJA = "/kaggle/working/tbp_ablasi"
FOLDER_HASIL = ["results", "data/processed"]

shutil.rmtree(FOLDER_KERJA, ignore_errors=True)
shutil.copytree(KODE, FOLDER_KERJA)
os.chdir(FOLDER_KERJA)
sys.path.insert(0, FOLDER_KERJA)
for folder in FOLDER_HASIL:
    shutil.rmtree(folder, ignore_errors=True)
if JENIS_OUTPUT == "zip":
    with zipfile.ZipFile(OUTPUT) as z:
        z.extractall(FOLDER_KERJA, [n for n in z.namelist() if n.startswith(("results/", "data/processed/"))])
else:
    for folder in FOLDER_HASIL:
        shutil.copytree(os.path.join(OUTPUT, folder), folder)

LOKASI_INPUT = {"re_dataset.csv": "data/raw", "new_kamusalay.csv": "data/raw", "abusive.csv": "data/raw",
                "label_policy_v1.0.md": "data/guidelines"}
for nama, tujuan in LOKASI_INPUT.items():
    if os.path.exists(os.path.join(tujuan, nama)):
        continue
    calon = sorted(glob.glob(f"/kaggle/input/**/{nama}", recursive=True), key=lambda h: (NAMA_DATASET not in h, len(h)))
    if calon:
        os.makedirs(tujuan, exist_ok=True)
        shutil.copy(calon[0], os.path.join(tujuan, nama))

wajib = ["results/results.json", "results/runs/test_B4.jsonl", "data/processed/test.jsonl",
         "data/processed/corpus_examples.jsonl", "data/processed/guide_chunks_heading.jsonl",
         "data/processed/lexicon.json", "data/raw/new_kamusalay.csv", "data/guidelines/label_policy_v1.0.md"]
display(pd.DataFrame([{"File": f, "Tersedia": "Ya" if os.path.exists(f) else "TIDAK"} for f in wajib]).set_index("File"))
if not all(os.path.exists(f) for f in wajib):
    raise FileNotFoundError("Ada file wajib yang tidak tersedia. Perbarui input notebook eksperimen.")
print("Folder kerja:", os.getcwd())
'''

SIAPKAN_VARIAN = r'''# Tujuan: menyiapkan dua varian baru.
#   utuh          : seluruh pedoman menjadi SATU dokumen (tanpa chunking) dan dimasukkan utuh ke prompt.
#   tanpa_pedoman : prompt hanya berisi 4 tweet contoh hasil pencarian, tanpa pedoman sama sekali.
import tbp.pipelines as pl
from tbp.config import BUDGET_SMALL, PROC
from tbp.data_prep import parse_guideline

meta, body = parse_guideline("data/guidelines/label_policy_v1.0.md")
dok_utuh = {"doc_type": "guideline", "version": meta["version"], "valid_from": meta["valid_from"],
            "valid_to": meta["valid_to"], "source": "label_policy_v1.0.md", "chunk": "utuh", "text": body.strip(),
            "parent_text": None, "keys": [], "title": "Pedoman lengkap", "doc_id": f"G{meta['version']}_utuh"}
with open(PROC / "guide_chunks_utuh.jsonl", "w", encoding="utf-8") as f:
    f.write(json.dumps(dok_utuh, ensure_ascii=False) + "\n")


def build_context_tanpa_potong(examples, guides, budget):
    """Sama dengan build_context asli, kecuali dokumen pedoman utuh tidak dipotong 700 karakter."""
    lines = []
    gv = sorted({g["version"] for g in guides})
    for g in guides:
        t = g.get("parent_text") or g["text"]
        lines.append(f"[Pedoman v{g['version']}] " + (t if g.get("chunk") == "utuh" else t[:700]))
    for e in examples:
        lines.append(f'- Contoh: "{e["text"][:200]}" -> {pl.fmt_labels(e["labels"])}')
    ctx, n = [], 0
    for ln in lines:
        if n + len(ln) > budget["max_ctx_chars"]:
            break
        ctx.append(ln); n += len(ln)
    return "\n".join(ctx), gv


pl.build_context = build_context_tanpa_potong   # tidak mengubah varian lain: potongan biasa tetap dipotong 700

# Ruang untuk 4 tweet contoh sama dengan versi utama (1.400 - 700 karakter), ditambah seluruh pedoman.
BUDGET_UTUH = {**BUDGET_SMALL, "max_ctx_chars": BUDGET_SMALL["max_ctx_chars"] - 700 + len(dok_utuh["text"]) + 50}
BUDGET_TANPA = {**BUDGET_SMALL, "k_guides": 0}
display(pd.DataFrame([
    {"Varian": "tanpa_pedoman", "Pedoman di prompt": "tidak ada", "Budget konteks (karakter)": BUDGET_TANPA["max_ctx_chars"]},
    {"Varian": "heading (versi utama)", "Pedoman di prompt": "1 potongan per judul, maks 700 karakter",
     "Budget konteks (karakter)": BUDGET_SMALL["max_ctx_chars"]},
    {"Varian": "utuh", "Pedoman di prompt": f"seluruh pedoman, {len(dok_utuh['text']):,} karakter",
     "Budget konteks (karakter)": BUDGET_UTUH["max_ctx_chars"]},
]).set_index("Varian"))
'''

JALANKAN = r'''# Tujuan: menjalankan B4 (tanpa LoRA) pada 220 tweet test untuk setiap varian, lalu menyimpan hasilnya.
#   heading_ulang dijalankan sebagai cek: hasilnya harus sama dengan run resmi B4.
from tbp.pipelines import Pipeline
from tbp.run_experiments import load, load_run, save_run

test = load("test")
VARIAN = {
    "heading_ulang": dict(guide_strategy="heading", budget=BUDGET_SMALL),
    "tanpa_pedoman": dict(guide_strategy="heading", budget=BUDGET_TANPA),
    "utuh": dict(guide_strategy="utuh", budget=BUDGET_UTUH),
}
metrik_baru, waktu_run = {}, {}
for nama, opsi in VARIAN.items():
    t0 = time.time()
    metrik_baru[nama] = save_run(f"test_B4_a1_{nama}", Pipeline("B4", **opsi).run(test), test)
    waktu_run[nama] = round((time.time() - t0) / 60, 1)
    print(f"{nama}: selesai dalam {waktu_run[nama]} menit")
'''

TABEL = r'''# Tujuan: menggabungkan hasil baru dengan hasil A1 resmi (fixed, heading, hierarchical), lalu menguji selisihnya terhadap heading.
from tbp.evaluate import bootstrap_delta

resmi = json.load(open("results/results.json", encoding="utf-8"))["ablations"]["A1_llm"]
cek = metrik_baru["heading_ulang"]["macro_f1"]
print(f"Cek ulang heading: {cek} (run resmi {resmi['heading']['macro_f1']})",
      "-> sama" if abs(cek - resmi["heading"]["macro_f1"]) < 1e-9 else "-> BERBEDA, baca catatan pada tabel")

JUMLAH_POTONGAN = {"tanpa_pedoman": 0, "fixed": 16, "heading": 21, "hierarchical": 40, "utuh": 1}
RUN_ID = {"tanpa_pedoman": "test_B4_a1_tanpa_pedoman", "fixed": "test_B4_chunk_fixed", "heading": "test_B4",
          "hierarchical": "test_B4_chunk_hierarchical", "utuh": "test_B4_a1_utuh"}
acuan = load_run("test_B4")
baris = []
for v in ["tanpa_pedoman", "fixed", "heading", "hierarchical", "utuh"]:
    m = metrik_baru[v] if v in metrik_baru else resmi[v]
    tok = m["cost"]["mean_prompt_tokens"] if "cost" in m else m["mean_prompt_tokens"]
    p95 = m["cost"]["latency_p95_ms"] if "cost" in m else m["latency_p95_ms"]
    d = bootstrap_delta(test, acuan, load_run(RUN_ID[v])) if v != "heading" else None
    baris.append({"Varian": v, "Potongan pedoman": JUMLAH_POTONGAN[v], "Macro-F1": m["macro_f1"],
                  "Selisih vs heading": "-" if d is None else f"{d['delta']:+.3f}",
                  "CI95": "-" if d is None else f"[{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}]",
                  "Signifikan": "-" if d is None else ("ya" if d["significant"] else "tidak"),
                  "Bukti valid": m["evidence_support"], "Klaim tanpa bukti": m["unsupported_claim_rate"],
                  "Token prompt rata-rata": round(tok), "Latensi p95 (ms)": round(p95),
                  "Sumber": "run baru" if v in metrik_baru else "run resmi"})
tabel = pd.DataFrame(baris).set_index("Varian")
display(tabel)
'''

GRAFIK = r'''# Tujuan: menggambar tiga grafik berdampingan (macro-F1, token prompt, latensi p95) untuk kelima varian.
os.makedirs("/kaggle/working/ablasi_a1", exist_ok=True)
nama_tampil = {"tanpa_pedoman": "Tanpa\npedoman", "fixed": "Fixed\n(450 kar.)", "heading": "Heading\n(utama)",
               "hierarchical": "Hierarchical", "utuh": "Utuh\n(tanpa chunk)"}
x = [nama_tampil[v] for v in tabel.index]
warna = ["#C55A11" if v == "heading" else "#1F4E79" for v in tabel.index]
kolom = [("Macro-F1", "Macro-F1 (makin tinggi makin baik)", "{:.3f}"),
         ("Token prompt rata-rata", "Token prompt per tweet", "{:,.0f}"),
         ("Latensi p95 (ms)", "Latensi p95 (ms, makin kecil makin cepat)", "{:,.0f}")]
fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
for ax, (k, judul, fmt) in zip(axes, kolom):
    nilai = tabel[k].astype(float).tolist()
    batang = ax.bar(x, nilai, color=warna, width=0.6)
    for b, v in zip(batang, nilai):
        ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
    ax.set_title(judul, fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="x", labelsize=8.5)
    ax.set_ylim(0, max(nilai) * 1.18)
fig.suptitle("Ablasi A1 pada B4 (220 tweet test): pengaruh cara memakai pedoman label", fontsize=12)
fig.tight_layout()
fig.savefig("/kaggle/working/ablasi_a1/a1_tanpa_chunking.png", dpi=200, bbox_inches="tight")
plt.show()
'''

KESIMPULAN = r'''# Tujuan: menulis kesimpulan otomatis dari tabel, lalu menyimpan tabel, grafik, dan run baru ke folder output.
def kalimat(v):
    r = tabel.loc[v]
    arah = "lebih tinggi" if r["Selisih vs heading"].startswith("+") else "lebih rendah"
    sig = "signifikan" if r["Signifikan"] == "ya" else "tidak signifikan"
    return (f"{v}: macro-F1 {r['Macro-F1']:.3f}, {arah} {r['Selisih vs heading'].lstrip('+')} dari heading ({sig}), "
            f"token prompt {r['Token prompt rata-rata']:,} dan latensi p95 {r['Latensi p95 (ms)']:,} ms.")

terbaik = tabel["Macro-F1"].astype(float).idxmax()
print("Varian dengan macro-F1 tertinggi:", terbaik)
for v in ["tanpa_pedoman", "utuh", "fixed", "hierarchical"]:
    print("-", kalimat(v))

hasil = {"waktu_run_menit": waktu_run, "cek_heading_ulang": cek, "tabel": json.loads(tabel.reset_index().to_json(orient="records")),
         "budget": {"tanpa_pedoman": BUDGET_TANPA, "heading": BUDGET_SMALL, "utuh": BUDGET_UTUH}}
json.dump(hasil, open("/kaggle/working/ablasi_a1/hasil_a1_tanpa_chunking.json", "w"), indent=1, ensure_ascii=False)
for nama in VARIAN:
    for akhir in (".jsonl", ".manifest.json"):
        shutil.copy(f"results/runs/test_B4_a1_{nama}{akhir}", "/kaggle/working/ablasi_a1/")
os.chdir("/kaggle/working")
shutil.rmtree(FOLDER_KERJA, ignore_errors=True)     # output notebook hanya berisi folder ablasi_a1
print("Tersimpan:", sorted(os.listdir("/kaggle/working/ablasi_a1")))
'''

JUDUL = """# Ablasi A1 Tambahan: Pedoman Utuh Tanpa Chunking

**Kelompok Rizqi**

## Tujuan

Ablasi A1 membandingkan tiga cara memotong pedoman label (fixed, heading, hierarchical). Pedoman proyek ini hanya
sekitar 2.000 token, sehingga sebenarnya muat di konteks model tanpa dipotong. Notebook ini menambah dua pembanding
untuk menjawab apakah chunking memang diperlukan:

| Varian | Isi prompt B4 |
|---|---|
| Tanpa pedoman | Hanya 4 tweet contoh hasil pencarian |
| Fixed, heading, hierarchical | 4 tweet contoh + 1 potongan pedoman (hasil resmi notebook eksperimen) |
| **Utuh** | 4 tweet contoh + **seluruh pedoman** sebagai satu dokumen, tanpa chunking |

Semua varian memakai B4 (tanpa LoRA) dan 220 tweet test yang sama. Varian heading dijalankan ulang sekali sebagai cek
bahwa hasil notebook ini sama dengan run resmi.

## Data input

| Input | Isi |
|---|---|
| Dataset *Case B: Multi-label Hate Speech Indonesian Twitter* | Kode proyek (`tbp/`) dan file input |
| Notebook *Case B: Multilabel Hate Speech Indonesian Twitter* | `tbp_output.zip`: data olahan, index pencarian, dan hasil A1 resmi |

## Catatan

Varian utuh membuat prompt lebih panjang, sehingga ada dua hal yang berubah bersamaan: cara memakai pedoman dan panjang
konteks. Ruang untuk 4 tweet contoh dibuat sama dengan versi utama agar perbedaannya hanya berasal dari pedoman.
"""


def build():
    c = [md(JUDUL), md("## 1. Pengaturan dan Library")]
    c += [md("### 1.1 Memasang library\n\nVersi library sama dengan notebook eksperimen."), code(PASANG_LIBRARY, hide_output=True)]
    c += langkah("1.2 Import library", "Memuat library dan mengecek GPU.", IMPORT_LIBRARY,
                 "GPU harus Tesla T4. Tanpa GPU, notebook tetap berjalan tetapi jauh lebih lambat.")
    c.append(md("## 2. Data Input"))
    c += langkah("2.1 Lokasi input", "Mencari kode proyek dan output notebook eksperimen di `/kaggle/input`.", PATH_INPUT,
                 "Kedua path harus terisi. Bila tidak, tambahkan input lewat Add Input.")
    c += langkah("2.2 Folder kerja", "Menyalin kode, data olahan, index, dan hasil resmi ke satu folder kerja.", SIAPKAN_KERJA,
                 "Semua file wajib harus bertanda Ya.")
    c.append(md("## 3. Menjalankan Varian"))
    c += langkah("3.1 Menyiapkan varian", "Membuat dokumen pedoman utuh dan mengatur budget konteks setiap varian.",
                 SIAPKAN_VARIAN, "Varian utuh memasukkan seluruh pedoman; ruang untuk tweet contoh tetap sama.")
    c += langkah("3.2 Menjalankan B4", "Setiap varian menilai 220 tweet test. Lama setiap varian dicetak.", JALANKAN,
                 "Setiap baris menampilkan macro-F1, bukti valid, abstain luar cakupan, dan latensi p95 varian itu.")
    c.append(md("## 4. Hasil"))
    c += langkah("4.1 Tabel perbandingan", "Hasil baru digabung dengan hasil A1 resmi. Selisih terhadap heading diuji "
                 "dengan bootstrap berpasangan 1.000 kali.", TABEL,
                 "Selisih disebut signifikan bila rentang CI95 tidak melewati 0.")
    c += langkah("4.2 Visualisasi", "Tiga grafik berdampingan: kualitas, panjang prompt, dan kecepatan. Heading (versi "
                 "utama) berwarna oranye.", GRAFIK,
                 "Grafik kiri menunjukkan kualitas, dua grafik kanan menunjukkan biayanya.")
    c += langkah("4.3 Kesimpulan dan penyimpanan", "Kesimpulan dibuat otomatis dari tabel. Tabel, grafik, dan run baru "
                 "disimpan di folder `ablasi_a1` pada tab Output.", KESIMPULAN,
                 "Folder output berisi grafik PNG, ringkasan JSON, dan file run setiap varian.")
    return c


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else "YOUR_KAGGLE_USERNAME"
    cells = build()
    for i, c in enumerate(cells):
        c["id"] = f"cell-{i:03d}"
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                      "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    d = ROOT / "dist" / SLUG
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    fn = f"{SLUG}.ipynb"
    json.dump(nb, open(d / fn, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump({"id": f"{user}/{SLUG}", "title": TITLE, "code_file": fn, "language": "python", "kernel_type": "notebook",
               "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
               "machine_shape": "", "dataset_sources": [f"{user}/{DATASET_SLUG}"], "competition_sources": [],
               "kernel_sources": [f"{user}/{NOTEBOOK1_SLUG}"], "model_sources": []},
              open(d / "kernel-metadata.json", "w"), indent=2)
    (ROOT / "kaggle").mkdir(exist_ok=True)
    shutil.copy(d / fn, ROOT / "kaggle" / fn)
    print(f"Notebook: {(d / fn).relative_to(ROOT)} ({len(cells)} sel)")


if __name__ == "__main__":
    main()
