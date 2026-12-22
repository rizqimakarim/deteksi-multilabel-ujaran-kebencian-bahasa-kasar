"""Mengumpulkan angka dan contoh untuk presentasi PowerPoint ke satu file JSON (dibaca build_ppt.js).

Semua angka dibaca dari results/ dan data/processed/, jadi presentasi selalu sama dengan hasil eksperimen terbaru.
Jalankan dari root proyek:  python tools/presentasi/data_ppt.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tbp.config import LABELS  # noqa: E402
from tbp.pipelines import few_shot_pairs  # noqa: E402
from tbp.textutil import normalize_slang  # noqa: E402

OUT = Path(__file__).resolve().parent / "deck_data.json"


def baca(rel):
    return json.load(open(ROOT / rel, encoding="utf-8"))


def baca_jsonl(rel):
    return [json.loads(b) for b in open(ROOT / rel, encoding="utf-8")]


def main():
    R = baca("results/results.json")
    M = baca("data/processed/split_manifest.json")
    MT = R["main_test"]
    terbaik = max(MT, key=lambda c: MT[c]["macro_f1"])
    batas = 0.95 * MT[terbaik]["macro_f1"]
    efisien = min((c for c in MT if MT[c]["macro_f1"] >= batas), key=lambda c: MT[c]["cost"]["latency_p95_ms"])

    raw = pd.read_csv(ROOT / "data/raw/re_dataset.csv", encoding="latin-1")
    silang = pd.crosstab(raw.HS, raw.Abusive)
    relasi = {"hs_sama_ind_plus_grp": float(((raw.HS_Individual + raw.HS_Group) == raw.HS).mean()),
              "ind_dan_grp": int(((raw.HS_Individual == 1) & (raw.HS_Group == 1)).sum()),
              "hs0_ab0": int(silang.loc[0, 0]), "hs0_ab1": int(silang.loc[0, 1]),
              "hs1_ab0": int(silang.loc[1, 0]), "hs1_ab1": int(silang.loc[1, 1]),
              "n_hs": int(raw.HS.sum()), "n_ab": int(raw.Abusive.sum()), "n_ind": int(raw.HS_Individual.sum()),
              "n_grp": int(raw.HS_Group.sum()), "n": len(raw)}

    train = baca_jsonl("data/processed/train.jsonl")
    pola = [(0, 0, 0, 0), (0, 1, 0, 0), (1, 0, 1, 0), (1, 1, 1, 0), (1, 0, 0, 1)]
    contoh, dapat = [], set()
    for r in train:
        k = tuple(int(r[l]) for l in LABELS)
        if k in pola and k not in dapat and 40 <= len(r["text"]) <= 105:
            dapat.add(k)
            contoh.append({"text": r["text"], **{l: int(r[l]) for l in LABELS}})
    contoh.sort(key=lambda r: pola.index(tuple(r[l] for l in LABELS)))
    bersih = next(r for r in train if r["raw"].startswith("RT ") and "\\x" in r["raw"] and len(r["raw"]) < 140)
    slang = next(r["text"] for r in train if 50 <= len(r["text"]) <= 90 and normalize_slang(r["text"]) != r["text"].lower()
                 and sum(w in ("yg", "gw", "gak", "bgt", "aja", "udah", "tdk", "dgn") for w in r["text"].lower().split()) >= 2)
    korpus = next(json.loads(b) for b in open(ROOT / "data/processed/corpus_examples.jsonl", encoding="utf-8"))
    pedoman = [json.loads(b) for b in open(ROOT / "data/processed/guide_chunks_heading.jsonl", encoding="utf-8")]

    # A6: efek pencarian ulang per tweet (adaptif vs tetap), sama dengan perhitungan di LAPORAN
    T = {r["id"]: r for r in baca_jsonl("data/processed/test.jsonl")}
    A = {r["id"]: r for r in baca_jsonl("results/runs/test_B4.jsonl")}
    Fx = {r["id"]: r for r in baca_jsonl("results/runs/test_B4_fixedretr.jsonl")}
    benar = lambda r, g: 0 if r["abstain"] else sum(r["pred"][l] == g[l] for l in LABELS)
    rids = [i for i, r in A.items() if r["retries"] > 0 and T[i]["in_scope"]]
    rata = lambda c: sum(r["retr_ms"] for r in A.values() if c(r)) / max(1, sum(1 for r in A.values() if c(r)))
    a6_retry = {"n": len(rids), "membaik": sum(benar(A[i], T[i]) > benar(Fx[i], T[i]) for i in rids),
                "memburuk": sum(benar(A[i], T[i]) < benar(Fx[i], T[i]) for i in rids),
                "ms_tanpa": rata(lambda r: not r["retries"] and r["retr_ms"]), "ms_dengan": rata(lambda r: r["retries"]),
                "fixed_macro": baca("results/runs/test_B4_fixedretr.manifest.json")["metrics"]["macro_f1"]}
    bab = next((json.loads(b) for b in open(ROOT / "data/processed/guide_chunks_heading.jsonl", encoding="utf-8")
                if "Definisi HS" in json.loads(b).get("title", "")), pedoman[0])
    jejak = json.load(open(Path(__file__).resolve().parent / "contoh_trace.json", encoding="utf-8"))

    ab = R["ablations"]
    data = {
        "terbaik": terbaik, "efisien": efisien, "batas": batas, "parent": R["dev_selection"]["B6_parent"],
        "dev": R["dev_selection"], "main": MT, "delta": R["deltas_bootstrap"], "ablasi": ab,
        "retrieval": R["retrieval"], "repeat": R["repeatability"], "ood": R["ood"],
        "redteam": baca("results/redteam.json")["summary"], "manifest": {k: M[k] for k in ("stats", "splits", "corpus", "chunk_stats")},
        "relasi": relasi, "contoh": contoh,
        "bersih": {"raw": bersih["raw"], "text": bersih["text"]},
        "slang": {"asli": slang, "normal": normalize_slang(slang)},
        "korpus": {k: korpus[k] for k in ("doc_id", "doc_type", "split", "text", "labels", "valid_from", "valid_to")},
        "pedoman": {"n": len(pedoman), "contoh": {k: pedoman[0].get(k) for k in ("doc_id", "title", "version", "valid_from", "valid_to")}},
        "durasi": baca("logs/durasi_tahap_run_resmi.json")["durasi_menit"],
        "a6_retry": a6_retry, "fewshot": [{"text": t, "jawab": a} for t, a in few_shot_pairs()],
        "bab_contoh": {"title": bab.get("title"), "text": bab["text"]}, "jejak": jejak,
        "pedoman_chars": len(open(ROOT / "data/guidelines/label_policy_v1.0.md", encoding="utf-8").read()),
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Tersimpan:", OUT.relative_to(ROOT), "| terbaik", terbaik, "| efisien", efisien)


if __name__ == "__main__":
    main()
