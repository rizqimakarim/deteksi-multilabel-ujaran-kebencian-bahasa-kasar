"""Membangun paket Kaggle proyek Case B.

  dist/kaggle_dataset/ : 5 file input dengan nama aslinya + tbp_project.zip + dataset-metadata.json
      Dataset PRIVATE: kode, data mentah, pedoman, dokumen, dan hasil run resmi GPU T4
      (results/, adapters/, data/processed/, log tiap tahap) untuk mode "hasil resmi" di notebook.
  dist/<NOTEBOOK_SLUG>/
      Notebook 1 (eksperimen). Isinya dibuat oleh tools/story_notebook.py. Output: tbp_output.zip.
  dist/<DEMO_SLUG>/
      Notebook 2 (demo aplikasi Streamlit). Isinya dibuat oleh tools/demo_notebook.py. Input: dataset + output notebook 1.

Jalankan dari root proyek:  python tools/make_kaggle_package.py <kaggle_username>
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
USER = sys.argv[1] if len(sys.argv) > 1 else "YOUR_KAGGLE_USERNAME"
DATASET_SLUG = "case-b-multi-label-hate-speech-indonesian-twitter"
DATASET_TITLE = "Case B: Multi-label Hate Speech Indonesian Twitter"
NOTEBOOK_SLUG = "case-b-multilabel-hate-speech-indonesian-twitter"
NOTEBOOK_TITLE = "Case B: Multilabel Hate Speech Indonesian Twitter"
DEMO_SLUG = "streamlit-case-b-hate-speech-indonesian-twitter"
DEMO_TITLE = "Streamlit - Case B: Hate Speech Indonesian Twitter"

# Kode, data, dan dokumen proyek
INCLUDE = ["tbp", "tools", "app_streamlit.py", "run_all.sh", "start_demo.sh", "requirements.txt", ".streamlit",
           "data/raw/README.md", "data/ood/README.md", "human_review", "docs/ADR.md", "docs/screenshots",
           "docs/references/Ibrohim_Budi_2019_W19-3506.pdf", "README.md", "LAPORAN.md", "RINGKASAN_PROYEK.md",
           "NLP_IR.pdf", "archive", "KAGGLE_PANDUAN.md", "ALUR_END_TO_END.md", "kaggle"]
# File input diunggah terpisah dengan nama aslinya (terlihat langsung di dataset Kaggle); notebook membaca path-nya
# lalu menyalinnya ke data/raw, data/guidelines, dan data/ood di folder kerja.
FILE_INPUT = ["data/raw/re_dataset.csv", "data/raw/new_kamusalay.csv", "data/raw/abusive.csv",
              "data/guidelines/label_policy_v1.0.md", "data/ood/IDHSD_RIO_unbalanced_713_2017.txt"]
# Hasil run resmi GPU T4 (dipakai notebook bila JALANKAN_ULANG = False)
INCLUDE += ["results", "adapters", "data/processed", "data/source_register.json", "logs/durasi_tahap_run_resmi.json",
            "logs/data_prep.log", "logs/train_lora.log", "logs/redteam.log", "logs/make_report.log"]
INCLUDE += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "logs").glob("run_experiments_*.log"))]
SKIP_PARTS = {"__pycache__", ".ipynb_checkpoints", "lora_b5_adapter"}   # adapter laptop lama tidak diunggah


def build_zip(dst):
    """Membungkus semua isi INCLUDE ke dalam satu zip dengan folder induk tbp_project/."""
    n = 0
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for item in INCLUDE:
            p = ROOT / item
            if not p.exists():
                print("  (lewati, tidak ada)", item)
                continue
            files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()]
            for f in files:
                if SKIP_PARTS & set(f.parts):
                    continue
                z.write(f, Path("tbp_project") / f.relative_to(ROOT))
                n += 1
    return n


def notebook(cells):
    for i, c in enumerate(cells):
        c["id"] = f"cell-{i:03d}"
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                          "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


def main():
    if DIST.exists():
        shutil.rmtree(DIST)

    # 1) Notebook 1 (eksperimen) dan notebook 2 (demo aplikasi, membaca output notebook 1)
    sys.path.insert(0, str(ROOT / "tools"))
    import demo_notebook
    import story_notebook
    (ROOT / "kaggle").mkdir(exist_ok=True)
    for slug, title, cells, sumber_kernel in (
            (NOTEBOOK_SLUG, NOTEBOOK_TITLE, story_notebook.build(), []),
            (DEMO_SLUG, DEMO_TITLE, demo_notebook.build(), [f"{USER}/{NOTEBOOK_SLUG}"])):
        nb = notebook(cells)
        d = DIST / slug
        d.mkdir(parents=True, exist_ok=True)
        fn = f"{slug}.ipynb"
        json.dump(nb, open(d / fn, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        json.dump({"id": f"{USER}/{slug}", "title": title, "code_file": fn, "language": "python",
                   "kernel_type": "notebook", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
                   "enable_internet": "true", "machine_shape": "", "dataset_sources": [f"{USER}/{DATASET_SLUG}"],
                   "competition_sources": [], "kernel_sources": sumber_kernel, "model_sources": []},
                  open(d / "kernel-metadata.json", "w"), indent=2)
        shutil.copy(d / fn, ROOT / "kaggle" / fn)
        print(f"Notebook: {(d / fn).relative_to(ROOT)} ({len(nb['cells'])} sel)")

    # 2) Dataset (private); dibuat setelah notebook agar file .ipynb terbaru ikut di zip (tab Laporan > Notebook)
    ds = DIST / "kaggle_dataset"
    ds.mkdir(parents=True)
    n = build_zip(ds / "tbp_project.zip")
    for f in FILE_INPUT:
        shutil.copy(ROOT / f, ds / Path(f).name)
    json.dump({"title": DATASET_TITLE, "id": f"{USER}/{DATASET_SLUG}", "licenses": [{"name": "CC-BY-NC-SA-4.0"}]},
              open(ds / "dataset-metadata.json", "w"), indent=2)

    print(f"Dataset : {ds / 'tbp_project.zip'} ({n} file, {(ds / 'tbp_project.zip').stat().st_size / 1e6:.1f} MB)"
          f" + {len(FILE_INPUT)} file input: {', '.join(Path(f).name for f in FILE_INPUT)}")


if __name__ == "__main__":
    main()
