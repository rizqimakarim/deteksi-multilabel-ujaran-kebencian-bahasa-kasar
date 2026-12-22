"""Membuat gambar untuk laporan IEEE (docx) dari hasil eksperimen di results/.

Jalankan dari root proyek:  .venv/Scripts/python tools/laporan/buat_gambar.py
Output: tools/laporan/gambar/*.png (300 dpi, lebar satu kolom IEEE = 3,4 inci).
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "gambar"
OUT.mkdir(exist_ok=True)

D = json.loads((ROOT / "tools" / "presentasi" / "deck_data.json").read_text(encoding="utf-8"))
LOG = json.loads((ROOT / "adapters" / "lora_b5_training_log.json").read_text(encoding="utf-8"))

UTAMA = "#1F4E79"   # biru tua: seri utama
SOROT = "#C55A11"   # oranye: versi terbaik
ABU = "#9AA5B1"     # abu: pembanding
TEKS = "#222222"
GRID = "#D9D9D9"

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 8,
    "axes.edgecolor": "#888888",
    "axes.labelcolor": TEKS,
    "xtick.color": TEKS,
    "ytick.color": TEKS,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

KONFIG = ["B0", "B1", "B2", "B3", "B4", "B5", "B6"]


def koma(x, n=3):
    return f"{x:.{n}f}".replace(".", ",")


def simpan(fig, nama):
    fig.savefig(OUT / nama, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# Gambar 2: macro-F1 B0-B6
def gambar_macro():
    nilai = [D["main"][k]["macro_f1"] for k in KONFIG]
    terbaik = D["terbaik"]
    fig, ax = plt.subplots(figsize=(3.4, 1.9))
    warna = [SOROT if k == terbaik else UTAMA for k in KONFIG]
    bar = ax.bar(KONFIG, nilai, color=warna, width=0.62, edgecolor="white", linewidth=1)
    for b, v in zip(bar, nilai):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.012, koma(v), ha="center", va="bottom", fontsize=7, color=TEKS)
    ax.set_ylim(0, 0.8)
    ax.set_ylabel("Macro-F1 (locked test)")
    ax.yaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: koma(v, 1)))
    simpan(fig, "macro_f1.png")


# Gambar 3: F1 per label B4 vs B5
def gambar_per_label():
    label = ["HS", "Abusive", "HS_Individual", "HS_Group"]
    b4 = [D["ablasi"]["A4"]["B4_no_adapter"]["per_label"][l]["F1"] for l in label]
    b5 = [D["ablasi"]["A4"]["B5_lora"]["per_label"][l]["F1"] for l in label]
    fig, ax = plt.subplots(figsize=(3.4, 1.9))
    x = range(len(label))
    w = 0.36
    r1 = ax.bar([i - w / 2 - 0.01 for i in x], b4, w, color=ABU, label="B4 (tanpa LoRA)", edgecolor="white")
    r2 = ax.bar([i + w / 2 + 0.01 for i in x], b5, w, color=UTAMA, label="B5 (dengan LoRA)", edgecolor="white")
    for rr in (r1, r2):
        for b in rr:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, koma(v, 2), ha="center", va="bottom", fontsize=6.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels(["HS", "Abusive", "HS_Ind.", "HS_Group"])
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("F1 per label")
    ax.yaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: koma(v, 1)))
    ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
    simpan(fig, "per_label.png")


# Gambar 4: kurva loss LoRA
def gambar_loss():
    langkah = LOG["steps"]
    xs = [s["step"] for s in langkah]
    ys = [s["train_loss"] for s in langkah]
    # rata-rata bergerak 10 langkah agar tren terbaca
    halus = [sum(ys[max(0, i - 9):i + 1]) / len(ys[max(0, i - 9):i + 1]) for i in range(len(ys))]
    ev = D["ablasi"]["A4"].get("overfit_check", {}).get("eval_curve") or LOG["eval"]
    ex = [e["step"] for e in ev]
    fig, ax = plt.subplots(figsize=(3.4, 1.9))
    ax.plot(xs, ys, color=GRID, linewidth=0.8)
    ax.plot(xs, halus, color=ABU, linewidth=1.5, label="train (rata-rata 10 langkah)")
    ax.plot(ex, [e["val_loss"] for e in ev], color=UTAMA, linewidth=2, marker="o", markersize=4, label="val (train disisihkan)")
    ax.plot(ex, [e["dev_loss"] for e in ev], color=SOROT, linewidth=2, marker="s", markersize=4, label="dev")
    ax.legend(frameon=False, fontsize=6.8, loc="upper right")
    ax.set_xlim(0, xs[-1] + 5)
    ax.set_xlabel("Langkah optimisasi")
    ax.set_ylabel("Loss")
    ax.yaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: koma(v, 2)))
    simpan(fig, "loss_lora.png")


# Gambar 5: kualitas vs latensi
def gambar_pareto():
    fig, ax = plt.subplots(figsize=(3.4, 2.1))
    geser = {"B0": (6, -2), "B1": (6, -2), "B2": (6, -2), "B3": (6, -2), "B4": (6, -2), "B5": (-14, 5), "B6": (-14, 5)}
    for k in KONFIG:
        m = D["main"][k]
        x, y = m["cost"]["latency_p95_ms"], m["macro_f1"]
        warna = SOROT if k == D["terbaik"] else UTAMA
        ax.scatter([x], [y], s=34, color=warna, edgecolor="white", linewidth=1.2, zorder=3)
        ax.annotate(k, (x, y), textcoords="offset points", xytext=geser[k], fontsize=7, color=TEKS)
    ax.axhline(D["batas"], color=SOROT, linewidth=0.8, linestyle="--")
    ax.text(1390, D["batas"] - 0.05, f"batas efisien = 95% x terbaik ({koma(D['batas'])})", fontsize=6.5, color=SOROT, ha="right")
    ax.set_xlim(150, 1400)
    ax.set_ylim(0, 0.8)
    ax.set_xlabel("Latensi p95 per tweet (ms)")
    ax.set_ylabel("Macro-F1")
    ax.yaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: koma(v, 1)))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
    simpan(fig, "pareto.png")


# Gambar 1: arsitektur offline/online
def kotak(ax, x, y, teks, catatan=None, w=1.62, h=0.78, warna="#FFFFFF", tepi=UTAMA):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=warna, edgecolor=tepi, linewidth=0.9, zorder=2))
    ax.text(x, y, teks, ha="center", va="center", fontsize=6.3, color=TEKS, zorder=3, linespacing=1.15)
    if catatan:
        ax.text(x, y - h / 2 - 0.12, catatan, ha="center", va="top", fontsize=5.8, color="#555555", style="italic", zorder=3)


def panah(ax, x1, y1, x2, y2, gaya="-|>", garis="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=gaya, color="#444444", linewidth=0.9, linestyle=garis,
                                shrinkA=0, shrinkB=0, mutation_scale=8), zorder=1)


def gambar_arsitektur():
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.0)
    ax.axis("off")
    # pita offline dan online
    ax.add_patch(FancyBboxPatch((0.05, 3.55), 9.9, 1.38, boxstyle="round,pad=0,rounding_size=0.1",
                                facecolor="#F2F2F2", edgecolor="none", zorder=0))
    ax.add_patch(FancyBboxPatch((0.05, 0.05), 9.9, 3.35, boxstyle="round,pad=0,rounding_size=0.1",
                                facecolor="#EAF1F8", edgecolor="none", zorder=0))
    ax.text(0.15, 4.83, "OFFLINE  (dikerjakan sekali sebelum sistem dipakai)", fontsize=7, weight="bold", color=TEKS, va="top")
    ax.text(0.15, 3.30, "ONLINE  (dikerjakan untuk setiap tweet yang masuk)", fontsize=7, weight="bold", color=TEKS, va="top")

    xs = [1.0, 3.0, 5.0, 7.0, 9.0]
    y0 = 4.1
    off = ["Dataset mentah\n13.169 tweet", "Pembersihan\n+ dedup (12.904)", "Split train / dev / test\n12.594 / 130 / 220",
           "Indeks BM25 + e5\n(contoh + pedoman)", "Latih adapter LoRA\n1.600 tweet train"]
    for x, t in zip(xs, off):
        kotak(ax, x, y0, t, warna="#FFFFFF", tepi="#7F7F7F")
    for a, b in zip(xs[:-1], xs[1:]):
        panah(ax, a + 0.81, y0, b - 0.81, y0)

    y1 = 2.55
    on1 = ["Tweet masuk\n(+ tanggal as_of)", "Guard serving\nPII, injection", "Planner\ncek cakupan",
           "Retrieval hybrid\nBM25 + dense, RRF,\nreranker, filter", "Kecukupan bukti\n< 0,5: cari ulang 1x\n(B4-B6)"]
    cat1 = [None, "semua versi", "B4-B6 (luar cakupan: abstain)", "B2: dense saja; B3-B6", None]
    for x, t, c in zip(xs, on1, cat1):
        kotak(ax, x, y1, t, c, h=0.86)
    for a, b in zip(xs[:-1], xs[1:]):
        panah(ax, a + 0.81, y1, b - 0.81, y1)

    y2 = 0.85
    on2 = [(9.0, "Prompt + konteks\n4 contoh + 1 pedoman", "B6: + hasil tool agen (maks 2)"),
           (7.0, "Qwen2.5-0.5B-Instruct\n(+ adapter LoRA)", "sama B0-B6; LoRA di B5-B6"),
           (5.0, "Verifier + repair\nbukti harus ada di teks", "B4-B6"),
           (3.0, "Output JSON\n4 label, bukti, abstain", "semua versi")]
    for x, t, c in on2:
        kotak(ax, x, y2, t, c, h=0.86, warna="#FFFFFF" if x != 3.0 else "#FBE5D6", tepi=UTAMA if x != 3.0 else SOROT)
    panah(ax, 9.0, y1 - 0.43, 9.0, y2 + 0.43)
    for a, b in [(9.0, 7.0), (7.0, 5.0), (5.0, 3.0)]:
        panah(ax, a - 0.81, y2, b + 0.81, y2)
    kotak(ax, 1.0, y2, "Log + trace\nlabel, skor, bukti,\nwaktu tiap tahap", None, h=0.86, warna="#FFFFFF", tepi="#7F7F7F")
    panah(ax, 3.0 - 0.81, y2, 1.81, y2)
    # indeks offline dipakai retrieval online
    panah(ax, 7.0, y0 - 0.39, 7.0, y1 + 0.43, garis="--")
    simpan(fig, "arsitektur.png")


if __name__ == "__main__":
    gambar_arsitektur()
    gambar_macro()
    gambar_per_label()
    gambar_loss()
    gambar_pareto()
    print("gambar:", sorted(p.name for p in OUT.glob("*.png")))
