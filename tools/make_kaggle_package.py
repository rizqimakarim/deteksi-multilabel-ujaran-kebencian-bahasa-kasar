"""Membangun paket Kaggle proyek Case B.

  dist/kaggle_dataset/tbp_project.zip + dataset-metadata.json
      Dataset PRIVATE: kode, data mentah, pedoman, dokumen, dan hasil run resmi GPU T4
      (results/, adapters/, data/processed/, log tiap tahap) untuk mode "hasil resmi" di notebook.
  dist/<NOTEBOOK_SLUG>/
      Satu-satunya notebook (eksperimen + demo Streamlit). Isinya dibuat oleh tools/story_notebook.py.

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

# Kode, data, dan dokumen proyek
INCLUDE = ["tbp", "tools", "app_streamlit.py", "run_all.sh", "start_demo.sh", "requirements.txt", ".streamlit",
           "data/raw", "data/guidelines", "data/ood", "human_review", "docs/ADR.md", "docs/screenshots",
           "docs/references/Ibrohim_Budi_2019_W19-3506.pdf", "README.md", "LAPORAN.md", "RINGKASAN_PROYEK.md",
           "NLP_IR.pdf", "archive", "KAGGLE_PANDUAN.md", "ALUR_END_TO_END.md"]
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

    # 1) Dataset (private)
    ds = DIST / "kaggle_dataset"
    ds.mkdir(parents=True)
    n = build_zip(ds / "tbp_project.zip")
    json.dump({"title": DATASET_TITLE, "id": f"{USER}/{DATASET_SLUG}", "licenses": [{"name": "CC-BY-NC-SA-4.0"}]},
              open(ds / "dataset-metadata.json", "w"), indent=2)

    # 2) Satu notebook (eksperimen + demo)
    sys.path.insert(0, str(ROOT / "tools"))
    import story_notebook
    nb = notebook(story_notebook.build())
    d = DIST / NOTEBOOK_SLUG
    d.mkdir(parents=True)
    fn = f"{NOTEBOOK_SLUG}.ipynb"
    json.dump(nb, open(d / fn, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump({"id": f"{USER}/{NOTEBOOK_SLUG}", "title": NOTEBOOK_TITLE, "code_file": fn, "language": "python",
               "kernel_type": "notebook", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
               "enable_internet": "true", "machine_shape": "", "dataset_sources": [f"{USER}/{DATASET_SLUG}"],
               "competition_sources": [], "kernel_sources": [], "model_sources": []},
              open(d / "kernel-metadata.json", "w"), indent=2)
    if (ROOT / "kaggle").exists():
        shutil.copy(d / fn, ROOT / "kaggle" / fn)

    print(f"Dataset : {ds / 'tbp_project.zip'} ({n} file, {(ds / 'tbp_project.zip').stat().st_size / 1e6:.1f} MB)")
    print(f"Notebook: {(d / fn).relative_to(ROOT)} ({len(nb['cells'])} sel)")


if __name__ == "__main__":
    main()
