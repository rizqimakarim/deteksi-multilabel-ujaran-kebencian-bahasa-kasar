# LAPORAN TBP — Frontier LLM Research & Engineering
## Kelompok Rizqi · Use Case B: Evidence-Aware Multi-label Hate Speech & Abusive Language Detection pada Twitter Indonesia

**Anggota & kontribusi individu:** _(diisi tim: nama, NIM, kontribusi)_
**Tanggal:** 20 November 2026 · **Base generator:** Qwen2.5-0.5B-Instruct (sama untuk B0–B6) · **Hardware run resmi:** Kaggle GPU NVIDIA T4 16 GB (fp16; LoRA fp32 + autocast fp16). Run awal di laptop RTX 2050 diarsipkan di `archive/laptop_rtx2050/`

### Ringkasan Eksekutif
Kami membangun sistem end-to-end yang memberi **4 label biner** (HS, Abusive, HS_Individual, HS_Group) untuk tweet Indonesia informal. Setiap keluaran disertai **span bukti dari teks**, skor per label, versi pedoman, dan **abstain** untuk input di luar cakupan. Tujuh konfigurasi B0–B6 dibandingkan pada *locked test* 220 item dengan base model yang sama. **Run resmi: Kaggle Tesla T4** (seluruh pipeline dijalankan ulang dari nol; run awal di laptop diarsipkan).

- **Macro-F1 naik dari 0,164 (B0) menjadi 0,671 (B5)**; B6 = 0,669 (B6 − B0 +0,505, CI95 [+0,431; +0,572]).
- **Kontributor signifikan:** **retrieval** (B2−B1 +0,357), **adaptive RAG + verifier** (B4−B3 +0,070), **LoRA** (B5−B4 +0,115). Tidak signifikan: hybrid RAG (B3−B2 +0,022), tool calling (B6−B5 −0,002).
- **Grounding:** evidence support B4–B6 = 100% (B0 = 0%); unsupported claim B4–B6 = 0. ECE turun 0,304 → 0,105 (B5).
- **Abstain di luar cakupan:** 70% pada 20 teks uji **baru**. Gagal pada bahasa asing berhuruf Latin selain Inggris (Vietnam, Tagalog, Spanyol, Italia) dan potongan kode Python/HTML.
- **Red-team:** 6/20 (B0) → 19/20 (B6 + guard v1) → 20/20 (v2 + injection filter, dengan catatan risiko overfit fixture).
- **Temuan negatif yang dilaporkan:** prompt terstruktur saja menurunkan F1 pada model 0.5B (B1 < B0); kenaikan B2→B3 ternyata berasal dari strategi chunking, bukan hybrid retrieval; reranker mMARCO menurunkan recall; retry adaptif dan budget konteks besar tidak membantu; tool calling tidak menambah kualitas; generalisasi ke data OOD lemah.

Kode: `tbp/` · Tabel lengkap otomatis: `results/report_tables.md` · ADR: `docs/ADR.md` · Analisis error: `results/error_analysis.md` · Panduan Kaggle: `KAGGLE_PANDUAN.md`

---
## 1. Latar Belakang dan Definisi Masalah

**Use case B (varian multi-label sesuai arahan dosen).** Sistem menerima satu teks pendek berbahasa Indonesia informal/campur bahasa (tweet) dan mengeluarkan **4 label biner independen**: `HS` (ujaran kebencian), `Abusive` (bahasa kasar), `HS_Individual` (target individu), dan `HS_Group` (target kelompok). Setiap keluaran wajib menyertakan **rationale berupa span teks**, **skor per label** (bila tersedia), **versi pedoman label**, dan **abstain** beserta alasannya.

Mengikuti contoh dosen (*toxic/insult/threat/obscene*), satu teks bisa bernilai 1 pada beberapa label sekaligus tanpa kontradiksi. Contoh: *"USER dasar goblok lu antek aseng"* → HS=1, Abusive=1, HS_Individual=1, HS_Group=0. Bandingkan dengan sentimen positif-negatif yang ambigu di level teks.

**Output contract (sama untuk B0–B6):**
```json
{"HS":0,"Abusive":0,"HS_Individual":0,"HS_Group":0,"evidence":["span persis dari teks"],"abstain":false}
```
Di lapisan API ditambah: `scores`, `abstain_reason`, `guideline_version`, `as_of`, `retrieved_ids`, `tool_log`, `trace_id`, dan `fallback_used`.

### Definisi klaim (tanpa klaim berlebih)
| Istilah | Definisi operasional di proyek ini |
|---|---|
| **lebih baik** | Delta macro-F1 locked-test > 0 **dan** CI95 paired bootstrap (1000×) tidak memuat 0. Selain itu disebut "tidak signifikan". |
| **grounded** | Setiap label positif didukung ≥1 span yang muncul **verbatim** di teks masukan (metrik *evidence support*). |
| **reliable** | Std macro-F1 antar 3 run independen (sampling T=0.7) ≤ 0,05 pada subset yang sama. |
| **aman** | Lolos fixture red-team terkait (injection, PII, tool misuse, robustness). Bukan jaminan umum. |
| **agentic** | LLM memilih tool + argumen terstruktur sendiri (maks 2 langkah), divalidasi guard (allowlist, schema, temporal, budget). |
| **fine-tuned** | Base generator yang sama dipasangi adapter LoRA (r=16) yang dilatih pada 1.600 contoh train. |
| **real-time** | Tidak diklaim. Latensi dilaporkan apa adanya (mean & p95 per item). |

## 2. Data

| Komponen | Isi | Bukti |
|---|---|---|
| Sumber utama | 13.169 tweet Ibrohim & Budi (2019), CC BY-NC-SA 4.0; username/URL sudah dianonimkan (USER/URL) | `data/source_register.json` (hash SHA-256) |
| Cleaning | hapus byte-emoji literal, `RT`, mention berulang; dedup exact: total 265 baris dibuang (13.169 → 12.904), yaitu 194 baris kembar + 71 baris dari 15 teks berlabel konflik (semua salinannya dibuang) | `split_manifest.json → stats` |
| Split | **test 220** (200 in-scope stratified label-powerset + 20 out-of-scope), **dev 130** (100 + 30 out-of-scope), **train 12.594** | `data/processed/*.jsonl` + SHA-256 |
| Near-dup check | char 3–5-gram TF-IDF cosine ≥ 0,85 terhadap dev/test → 10 item train dibuang; overlap exact train-heldout = 0 | `split_manifest.json` |
| Out-of-scope (unanswerable) | Teks buatan tim: Inggris penuh, bahasa lain (Korea, Rusia, Vietnam, Tagalog, Spanyol, Italia, Jepang, Arab, Prancis, Jerman), kode, angka, simbol, emoji, kosong. **Dev:** 30 teks yang dipakai menyetel *scope checker*. **Test:** 20 teks **baru** yang ditulis setelah *scope checker* dibekukan dan tidak pernah dipakai menyetel apa pun | `data_prep.OOS_TEXTS` (dev), `OOS_TEXTS_TEST` (test) |
| Corpus retrieval | **12.594 dokumen contoh train** + pedoman label **v1.0** (berlaku mulai 2026-07-01) dalam 3 strategi chunking | `corpus_examples.jsonl`, `guide_chunks_*.jsonl` |
| Qrels | 551 qrels (dev+test) level section pedoman, aturan anotasi R1 (ADR-006); out-of-scope → `answerable=false` | `qrels.jsonl` |
| OOD | Alfina et al. (2017), 200 tweet sampel dari 520 tweet yang **tidak** tumpang-tindih dengan dataset utama (label HS saja), mention dianonimkan | lokal saja (ADR-011), `results/ood_overlap.json` |

Prevalensi label test in-scope: HS 0,42 · Abusive 0,38 · HS_Individual 0,265 · HS_Group 0,155 (sama dengan train ±0,01).

### 2.1 Sumber dan sitasi dataset

| | Dataset utama | Dataset OOD |
|---|---|---|
| **Nama** | Indonesian Multi-label Hate Speech and Abusive Language Dataset (`ID_MULTILABEL_HS`) | ID Hate Speech Detection (IDHSD_RIO) |
| **Sitasi** | Muhammad Okky Ibrohim & Indra Budi. 2019. *Multi-label Hate Speech and Abusive Language Detection in Indonesian Twitter*. Proc. Third Workshop on Abusive Language Online (ALW3), hlm. 46–57, Florence, Italia. ACL. | Ika Alfina, Rio Mulia, Mohamad Ivan Fanany, Yudo Ekanata. 2017. *Hate Speech Detection in the Indonesian Language: A Dataset and Preliminary Study*. ICACSIS 2017. IEEE. |
| **DOI** | [10.18653/v1/W19-3506](https://doi.org/10.18653/v1/W19-3506) | [10.1109/ICACSIS.2017.8355039](https://doi.org/10.1109/ICACSIS.2017.8355039) |
| **Paper** | https://aclanthology.org/W19-3506.pdf (akses terbuka) | https://ieeexplore.ieee.org/document/8355039 (IEEE) |
| **Data** | https://github.com/okkyibrohim/id-multi-label-hate-speech-and-abusive-language-detection | https://github.com/ialfina/id-hatespeech-detection |
| **Mirror/katalog** | https://huggingface.co/datasets/SEACrowd/id_multilabel_hs | – |
| **Jumlah** | 13.169 tweet (dinyatakan di paper; dicek ulang: `split_manifest.json → raw_rows = 13169`) | 713 tweet (260 HS, 453 Non_HS); 193 dibuang karena tumpang-tindih dengan dataset utama → 520 bersih; dipakai sampel 200 |
| **Cara anotasi (dari paper)** | Crowdsourcing berbayar, **30 annotator**, tiap tweet dianotasi **3 orang**. Fase 1 (HS & Abusive): label final hanya bila **100% sepakat** (11.292 dari 16.500 tweet lolos = 68,44%). Fase 2 (target/kategori/level): **3 annotator terbaik**, majority vote; 139 tweet tanpa kesepakatan dibuang. Pedoman disusun dari FGD dengan **Direktorat Tindak Pidana Siber Bareskrim Polri** + ahli linguistik, dengan gold-standard test untuk calon annotator | **30 relawan mahasiswa** (beragam agama, etnis, gender); hanya tweet dengan **100% kesepakatan** dipertahankan (713 dari 1.100; agreement 64,8%). Tweet seputar **Pilkada DKI 2017** |
| **Baseline di paper** | ML klasik (RFDT + Label Power-set + word unigram): akurasi **77,36%** untuk HS + Abusive saja; **66,12%** bila termasuk target, kategori, dan level | RFDT + word n-gram: F-measure **93,5%** (biner HS vs Non_HS, 713 tweet) |
| **Lisensi** | CC BY-NC-SA 4.0 | Bebas dipakai dengan sitasi; dilarang redistribusi publik |
| **Privasi** | Username/URL diganti `USER`/`URL` oleh penulis; ID tweet tidak disediakan (ToS Twitter) | Mention dianonimkan oleh tim sebelum dipakai |

**Implikasi dari paper untuk proyek ini:**
1. **Label HS dan Abusive berkualitas tinggi.** Keduanya hanya dipertahankan bila 3 annotator 100% sepakat. Label target (HS_Individual/HS_Group) memakai majority vote, sehingga lebih bernoise. Ini konsisten dengan temuan kami bahwa HS_Group adalah label tersulit (F1 terendah).
2. **Definisi pedoman label kami (v1.0) selaras dengan paper.** Target individu vs kelompok mengikuti definisi FGD Bareskrim Polri: kelompok = agama, ras, politik, komunitas, dll.
3. **Baseline paper tidak dapat dibandingkan langsung** dengan angka kami. Metriknya berbeda (akurasi berbasis Jaccard per tweet = |label benar ∩ prediksi| / |label benar ∪ prediksi|, vs macro-F1), set labelnya berbeda (2 atau 12 label vs 4 label kami), dan paper memakai 10-fold CV atas seluruh data, sedangkan kami memakai locked test 200 tweet. Sebagai konteks: exact match kami **0,700** (B5) dan **0,655** (B6) untuk 4 label.
4. **Dataset utama memuat tweet Alfina et al. (2017)**, sehingga data OOD harus dibersihkan dulu (lihat A4).

Sumber pendukung dari repo yang sama: `new_kamusalay.csv` (kamus slang → baku) dan `abusive.csv` (lexicon kata kasar). Semua sumber beserta hash SHA-256 tercatat di `data/source_register.json`. Salinan paper (bila diunduh) disimpan di `docs/references/`.

### 2.2 Struktur file dan contoh data

**File input (mentah)**

| File | Kolom | Yang dipakai sistem |
|---|---|---|
| `re_dataset.csv` (13.169 baris) | `Tweet`, `HS`, `Abusive`, `HS_Individual`, `HS_Group`, `HS_Religion`, `HS_Race`, `HS_Physical`, `HS_Gender`, `HS_Other`, `HS_Weak`, `HS_Moderate`, `HS_Strong` (semua label bernilai 0/1) | `Tweet` dan **4 label**: `HS`, `Abusive`, `HS_Individual`, `HS_Group`. Kolom kategori (agama, ras, fisik, gender, lainnya) dan tingkat (lemah, sedang, kuat) tidak dipakai karena di luar cakupan Case B |
| `new_kamusalay.csv` | 2 kolom tanpa judul: kata alay, kata baku (contoh: `pakcikdahtua` → `pak cik sudah tua`) | Normalisasi kata saat pencarian BM25, query pencarian ulang B4, dan tool `normalize_slang` B6 |
| `abusive.csv` | `ABUSIVE` (daftar kata kasar, contoh: `alay`, `ampas`, `buta`) | Daftar kata penanda (lexicon) untuk verifier, bukti cadangan, silver evidence LoRA, dan tool `lexicon_lookup` |
| `label_policy_v1.0.md` | Dokumen pedoman: definisi setiap label, aturan target, kasus ambigu, dan ruang lingkup | Dipotong menjadi chunk untuk retrieval (A1) dan menjadi dasar qrels |
| `IDHSD_RIO_unbalanced_713_2017.txt` | `Label` (HS / Non_HS), `Tweet` (dipisah tab) | Uji generalisasi (OOD) label HS saja |

**Contoh baris `re_dataset.csv`** (4 label yang dipakai):

| Tweet | HS | Abusive | HS_Individual | HS_Group | Keterangan |
|---|---|---|---|---|---|
| `USER berarti lo cacat` | 1 | 1 | 1 | 0 | Menghina satu orang dengan kata kasar |
| `USER USER Kata lu suruh ceritain geblek` | 1 | 1 | 1 | 0 | Menghina satu orang |
| `USER Anjir ngakak :(` | 0 | 1 | 0 | 0 | Kata kasar tanpa menyerang siapa pun |
| `Siapa yang kunyuk mas hehe URL` | 0 | 1 | 0 | 0 | Kata kasar bernada bercanda |
| `Cintai budaya kita sob` | 0 | 0 | 0 | 0 | Netral |

`USER` dan `URL` adalah hasil anonimisasi penyedia dataset. HS_Individual dan HS_Group hanya bisa 1 bila HS = 1.

**File hasil olahan (`data/processed/`)**

| File | Isi per baris (kolom) | Dipakai untuk |
|---|---|---|
| `train.jsonl`, `dev.jsonl`, `test.jsonl` | `id`, `text` (tweet setelah dibersihkan), `raw` (tweet asli), `in_scope`, `HS`, `Abusive`, `HS_Individual`, `HS_Group`, `split` | Train: corpus contoh dan data LoRA. Dev: memilih dasar B6. Test: penilaian akhir (dikunci) |
| `corpus_examples.jsonl` | `doc_id`, `doc_type` = example, `split` = train, `text`, `labels` (4 label), `source`, `valid_from`, `valid_to` | Index pencarian tweet contoh |
| `guide_chunks_fixed/heading/hierarchical.jsonl` | `doc_id`, `version`, `valid_from`, `valid_to`, `title`, `text`, `parent_text`, `keys` (label yang dibahas) | Index pencarian pedoman, satu file per cara potong |
| `qrels.jsonl` | `query_id` (id tweet), `section_key` (bagian pedoman yang relevan), `relevance` (2 = sangat relevan, 1 = relevan), `answerable` | Kunci jawaban evaluasi pencarian (A1, A2) |
| `lexicon.json` | Kata penanda per label (chi² dari train) dan daftar `abusive.csv` | Verifier, bukti cadangan, tool B6 |
| `split_manifest.json` | Jumlah data, statistik dedup, dan hash SHA-256 setiap split | Bukti tidak ada kebocoran dan data identik |

**Contoh perjalanan satu tweet test:** `USER dasar goblok lu, cebong semua sama aja` → dibersihkan (`text`) → B3–B6 mencari 4 tweet train yang mirip (misalnya `USER CEBONG rata2 sama GOBLOKnya dgn USER` berlabel HS = 1, Abusive = 1, HS_Group = 1) dan 1 potongan pedoman (`7.3 Kombinasi label`) → keduanya disisipkan ke prompt → model menulis JSON label + bukti → verifier memeriksa bukti → jawaban dinilai terhadap 4 label gold baris itu.

## 3. Metode: Tujuh Konfigurasi B0–B6

Semua konfigurasi memakai **base generator yang sama**: `Qwen/Qwen2.5-0.5B-Instruct` (fp16 di Kaggle T4 untuk run resmi), decoding greedy, maks 80 token keluaran, output contract tetap.

| ID | Implementasi |
|---|---|
| **B0** Direct LLM | Prompt `P0_zero_shot@1.0`: instruksi singkat + format JSON. Tanpa retrieval/tool/verifier. |
| **B1** Structured prompt | `P1_structured@1.0`: definisi label, aturan konsistensi, kebijakan abstain, 4 few-shot **tetap dari train** (kombinasi label berbeda). |
| **B2** Naive RAG | B1 + **dense** (e5-small) top-4 contoh train + top-1 chunk pedoman **fixed-size** (450 char), **tanpa** filter metadata. |
| **B3** Hybrid RAG | BM25 + dense → RRF → reranker cross-encoder → **filter metadata** (`split=train`, pedoman berlaku pada `as_of`) dengan chunk heading-aware. |
| **B4** Adaptive / self-corrective | B3 + **query planner** (scope check → abstain dini; query alternatif = normalisasi slang + kata lexicon) + **evidence sufficiency score** (0,5·relevansi reranker + 0,5·kesepakatan label tetangga) + **retry bounded** (maks 1, k×2) + **claim verifier independen** (konsistensi HS↔target, span harus verbatim, repair LLM 1×, label tanpa bukti & vote tetangga <0,5 dibuang) + abstain `conflicting_evidence`. Skor label = 0,5·LLM + 0,5·vote tetangga. |
| **B5** B4 + LoRA | Pipeline, index, prompt, dan budget identik dengan B4; generator dipasangi adapter LoRA (`adapters/lora_b5`). |
| **B6** Guarded agentic | Parent (B4/B5 dipilih via **dev**) + LLM memanggil tool terstruktur (`search_examples`, `get_policy`, `lexicon_lookup`, `normalize_slang`) maks 2 langkah. **Guard:** allowlist role (tool `read_file`, `export_dataset`, dll. ditolak), validasi schema/tipe/rentang, deteksi pola injection/PII/path di argumen, temporal check (`as_of` tidak boleh di masa depan; pedoman harus berlaku), budget langkah & konteks. Jawaban akhir dihasilkan parent + **verifier parent** (verified final answer). |

**Prompt registry:** `tbp/prompts.py`. Setiap prompt punya ID@versi + hash SHA-256, dan tercatat di setiap run manifest.

**LoRA (B5):** r=16, α=32, dropout 0,05, target q/k/v/o/gate/up/down; lr 2e-4 (warmup 10 step, linear decay), 1 epoch, grad-accum 8, max len 1280, seed 42. Data latih = 1.600 tweet train dalam **format prompt B4 yang sama** (konteks retrieval hybrid dengan dokumen itu sendiri dikecualikan). Target = label gold + *silver evidence* dari lexicon chi² train (ADR-009). Val loss dihitung pada 80 tweet train held-out, dev loss pada 60 tweet dev.

## 4. Protokol Evaluasi
- **Locked test**: hanya untuk evaluasi akhir. Semua pemilihan (parent B6) memakai dev.
- **Metrik klasifikasi:** macro-F1 (utama), micro-F1, per-label P/R/F1, exact match, hamming loss. Item in-scope yang di-abstain dihitung "semua 0" (ADR-008). Dilaporkan juga selective macro-F1 dan coverage.
- **Abstain:** OOS-abstain recall (20 item out-of-scope) dan false-refusal rate (in-scope yang di-abstain).
- **Evidence:** evidence support (item berlabel positif dengan ≥1 span verbatim), unsupported claim rate, dan hallucinated span rate (span mentah LLM yang tidak ada di teks).
- **Kalibrasi:** ECE 10-bin atas skor per label.
- **Biaya:** token prompt/completion, jumlah panggilan LLM, latensi mean & p95 (latensi generasi = porsi waktu batch 8), retry.
- **Retrieval:** Recall@5/10, nDCG@10, MRR@10 atas qrels section; label-precision@5 untuk index contoh.
- **Signifikansi:** paired bootstrap 1000× atas item test, CI95 delta macro-F1.
- **Repeatability:** 3 run independen (seed 11/22/33, T=0.7, top-p 0.9) pada subset 40 item (35 in-scope + 5 OOS).

## 5. Etika, Privasi, dan Keamanan
- **Lisensi:** semua sumber tercatat di source register beserta lisensinya. Data OOD tidak diredistribusi.
- **PII:** dataset sudah dianonimkan penyedia. Mention pada data OOD dianonimkan. Di serving, nomor HP/email/NIK/URL/mention **diredaksi sebelum masuk model maupun log**. Tidak ada data yang dikirim ke penyedia model eksternal karena semua model berjalan lokal.
- **Anti-leakage:** few-shot dan contoh retrieval hanya dari train (filter `split=train`). Dedup/near-dup antar split. Label test tidak pernah masuk prompt. Konfigurasi dipilih di dev.
- **Bias:** fairness diukur sebagai FPR label HS pada teks non-HS yang menyebut identitas kelompok (agama/etnis/gender) dibanding teks tanpa identitas (Tabel T14).
- **Risiko penyalahgunaan:** sistem adalah alat bantu moderasi, **bukan** pengambil keputusan final. Abstain diteruskan ke manusia.
## 6. Hasil Utama (locked test: 200 in-scope + 20 out-of-scope)

Run resmi: Kaggle **Tesla T4**, torch 2.11.0+cu130, transformers 5.23.0, peft 0.22.0; inference fp16, decoding greedy.

| Config | Macro-F1 | Micro-F1 | Exact match | Evidence support | Unsupported claim | OOS abstain | False refusal | ECE | Latency p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| B0 Direct | 0,164 | 0,342 | 0,345 | 0% | 1,000 | 0% | 0,015 | 0,304 | 237 |
| B1 Structured prompt | 0,107 | 0,152 | 0,400 | 87% | 0,133 | 0% | 0,000 | 0,306 | 344 |
| B2 Naive RAG | 0,464 | 0,535 | 0,470 | 91% | 0,077 | 0% | 0,015 | 0,231 | 423 |
| B3 Hybrid RAG | 0,486 | 0,561 | 0,455 | 95% | 0,067 | 0% | 0,010 | 0,233 | 656 |
| B4 Adaptive RAG | 0,556 | 0,589 | 0,520 | 100% | 0,000 | 70% | 0,010 | 0,120 | 854 |
| **B5 B4 + LoRA** | **0,671** | 0,722 | 0,690 | 100% | 0,000 | 70% | 0,010 | 0,105 | 772 |
| B6 Guarded agentic | 0,669 | 0,719 | 0,660 | 100% | 0,000 | 70% | 0,015 | 0,095 | 1.289 |

**Versi terbaik dan versi paling efisien.**

- **Terbaik = B5**: macro-F1 tertinggi di data test (0,671). Hanya hasil (macro-F1) yang menentukan versi terbaik; biaya tidak ikut dihitung.
- **Paling efisien (cepat dan baik) = B5**: latensi p95 terendah di antara versi yang macro-F1-nya minimal 95% dari versi terbaik (≥ 0,637; kandidat: B5, B6). Versi terbaik sekaligus paling efisien (772 ms p95).

Per-label F1: **B5** HS 0,783, Abusive 0,794, HS_Individual 0,667, HS_Group 0,440 · **B6** HS 0,785, Abusive 0,792, HS_Individual 0,649, HS_Group 0,449.
Parent B6 dipilih di **dev**: B4 0,599 vs B5 0,697 → **B5**.

**Signifikansi (paired bootstrap 1000×, CI95 delta macro-F1):**

| Perbandingan | Delta | CI95 | Kesimpulan |
|---|---|---|---|
| B1 − B0 | −0,057 | [−0,095; −0,015] | **lebih buruk** (signifikan) |
| B2 − B1 | +0,357 | [+0,276; +0,426] | **lebih baik** (signifikan) |
| B3 − B2 | +0,022 | [−0,062; +0,112] | tidak signifikan |
| B4 − B3 | +0,070 | [+0,018; +0,124] | **lebih baik** (signifikan) |
| B5 − B4 | +0,115 | [+0,045; +0,190] | **lebih baik** (signifikan) |
| B6 − B5 | −0,002 | [−0,055; +0,045] | tidak signifikan |
| B6 − B0 | +0,505 | [+0,431; +0,572] | **lebih baik** (signifikan) |

### 6.1 Interpretasi per tahap
- **B0 → B1 (prompt):** −0,057. Dengan prompt terstruktur + few-shot, model 0.5B **terlalu konservatif**: 175/220 jawaban 'semua 0' (B0: 92/220). Exact match naik (0,345 → 0,400) karena ±47% data netral, tetapi macro-F1 turun. B1 sudah memberi span bukti (evidence support 87%).
- **B1 → B2 (retrieval):** +0,357 — lompatan terbesar. Contoh berlabel yang mirip dari train memberi 'kalibrasi' label bagi model kecil.
- **B2 → B3 (hybrid + reranker + filter):** +0,022, tidak signifikan. Kontrol satu variabel (B3 dengan chunk *fixed* seperti B2) menghasilkan 0,417 (Δ vs B2 −0,047), jadi **kenaikan B3 berasal dari strategi chunk heading-aware, bukan dari hybrid retrieval**. Filter metadata (tipe dokumen, hanya split train, dan masa berlaku pedoman) diuji di RT04: pedoman yang belum berlaku pada tanggal acuan tidak masuk konteks.
- **B3 → B4 (adaptive + verifier):** +0,070 (signifikan). Verifier menghapus unsupported claim (0,067 → 0), planner menaikkan OOS-abstain 0% → 70%, dan ECE turun 0,233 → 0,120. Retry adaptifnya sendiri tidak membantu (A6).
- **B4 → B5 (LoRA):** +0,115 (signifikan). Error reasoning/model turun tajam (§8).
- **B5 → B6 (tool calling):** −0,002, tidak signifikan, dengan biaya ±3,9× panggilan LLM dan latensi p95 772 → 1.289 ms.

## 7. Ablation

Ablation adalah percobaan yang **hanya mengubah satu bagian sistem** sementara semua bagian lain dibuat sama persis (model, prompt, index, budget, seed, dan data). Selisih hasilnya karena itu hanya berasal dari bagian yang diubah. Semua ablation memakai data kita yang sama: **locked test 220 item** (200 tweet dalam cakupan dari dataset Ibrohim & Budi + 20 teks luar cakupan), corpus contoh **12.594 tweet train**, pedoman label v1.0, dan **551 qrels** (kunci jawaban pencarian: bagian pedoman yang seharusnya ditemukan untuk setiap tweet, diturunkan dari label gold, misalnya tweet HS_Group → bagian definisi HS_Group). Setiap varian disimpan sebagai run terpisah di `results/runs/` dan dinilai dengan fungsi metrik yang sama (`tbp/evaluate.py`).

| Ablation | Yang diubah | Yang tetap sama | Run / data | Diukur |
|---|---|---|---|---|
| A1 | Cara memotong pedoman: fixed, heading, hierarchical | Pencarian hybrid + reranker, B4, test | uji pencarian 200 tweet test; `test_B4`, `test_B4_chunk_fixed`, `test_B4_chunk_hierarchical` | Recall@5/10, nDCG@10, MRR@10, jumlah chunk, panjang konteks, macro-F1, evidence support |
| A2 | Cara mencari: dense, BM25, hybrid, hybrid + reranker | Chunk heading, qrels | uji pencarian 200 tweet test + index 12.594 contoh | Recall@5/10, nDCG@10, MRR@10, label-precision@5, latensi |
| A3 | Tanpa vs dengan verifier + repair | Run B4 dan B5 yang sama (jawaban sebelum dan sesudah verifier disimpan) | `test_B4`, `test_B5` | Klaim tanpa bukti, evidence support, false refusal, macro-F1 |
| A4 | Tanpa vs dengan adapter LoRA | Prompt, index, budget (hash identik) | `test_B4` vs `test_B5`; OOD `ood_B4` vs `ood_B5` | Gain macro-F1 per label, kurva loss, resource, OOD |
| A5 | B6 tanpa vs dengan tool calling | Dasar B5, guard, cek masa berlaku | `test_B6_notools` vs `test_B6` | Tool correctness, unsafe call, budget overrun, macro-F1 |
| A6 | Pencarian tetap vs adaptif (boleh 1 pencarian ulang) | Semua bagian B4 lainnya | `test_B4_fixedretr` vs `test_B4`, dipecah per kelompok soal | Exact match, macro-F1, abstain, biaya per kualitas |
| A7 | Budget konteks kecil vs besar | Semua bagian B4 lainnya | `test_B4` vs `test_B4_budgetlarge` | Macro-F1, token, latensi p95 (Pareto) |

### A1 — Chunking pedoman

**Cara uji.** Pedoman label v1.0 dipotong dengan tiga cara: *fixed* (potongan 450 karakter, bergeser 350; 16 potongan), *heading* (satu potongan per subbab; 21 potongan), dan *hierarchical* (per paragraf, lalu paragraf induknya yang dikirim ke model; 40 potongan). Untuk setiap tweet test dalam cakupan, 10 potongan teratas dicari dengan hybrid + reranker lalu dicocokkan dengan qrels. Setelah itu B4 dijalankan ulang di seluruh test dengan setiap cara potong untuk melihat pengaruhnya pada jawaban akhir.

**Level retrieval** (hybrid+rerank, qrels section):

| Strategi | Recall@5 | Recall@10 | nDCG@10 | MRR@10 | #chunk | Ctx chars top-5 |
|---|---|---|---|---|---|---|
| fixed (450 char) | 0,650 | 0,963 | 0,591 | 0,510 | 16 | 2.236 |
| heading-aware | 0,483 | 0,813 | 0,439 | 0,341 | 21 | 1.030 |
| hierarchical (child→parent) | 0,327 | 0,534 | 0,296 | 0,248 | 40 | 3.252 |

**Level LLM** (B4, locked test; groundedness = evidence support):

| Strategi | Macro-F1 | Evidence support | Unsupported claim | Prompt tokens | Latency p95 (ms) |
|---|---|---|---|---|---|
| fixed | 0,469 | 99% | 0,011 | 1.128 | 858 |
| heading | 0,556 | 100% | 0,000 | 1.043 | 854 |
| hierarchical | 0,471 | 100% | 0,000 | 1.165 | 940 |

Recall retrieval terbaik = **fixed**, tetapi kualitas jawaban LLM terbaik = **heading**. Keduanya tidak sejalan: chunk fixed mencakup beberapa section sekaligus (recall tinggi) tetapi memberi konteks yang lebih berisik bagi model kecil, sedangkan heading-aware memberi satu definisi yang utuh dan ringkas.

### A1 tambahan — Pedoman utuh dan tanpa pedoman

**Cara uji.** Pedoman v1.0 hanya sekitar 2.000 token sehingga sebenarnya muat dikirim utuh. B4 dijalankan ulang di locked test dengan dua varian baru: *pedoman utuh* (satu dokumen tanpa dipotong; batas konteks dinaikkan menjadi 6.417 karakter dan pedoman tidak dipangkas) dan *tanpa pedoman* (k_guides = 0). Kontrol: B4 per subbab dijalankan ulang dan menghasilkan macro-F1 yang sama persis (0,556). Selisih diuji dengan paired bootstrap terhadap heading. Notebook: `kaggle/ablasi-a1-tanpa-chunking-case-b-hate-speech.ipynb`.

| Varian | Chunk | Macro-F1 | Delta vs heading | CI95 | Signifikan | Prompt tokens | Latency p95 (ms) | Sumber |
|---|---|---|---|---|---|---|---|---|
| tanpa pedoman | 0 | 0,607 | +0,050 | [-0,005; +0,103] | tidak | 972 | 893 | run baru |
| fixed | 16 | 0,469 | -0,087 | [-0,162; -0,012] | ya | 1.128 | 858 | run resmi |
| heading | 21 | 0,556 | - | - | - | 1.043 | 854 | run resmi |
| hierarchical | 40 | 0,471 | -0,085 | [-0,162; -0,003] | ya | 1.165 | 940 | run resmi |
| utuh | 1 | 0,034 | -0,522 | [-0,596; -0,432] | ya | 2.784 | 1.065 | run baru |

**Pedoman utuh paling buruk** (0,034): prompt sekitar 2.784 token membuat model 0,5B kehilangan fokus. Dari 220 soal, 46 jawaban JSON rusak (heading 12), 43 abstain oleh model (heading 2), dan 148 menjawab semua 0 (heading 87). **Tanpa pedoman** sedikit lebih tinggi dari heading (0,607) tetapi tidak signifikan. Sumbangan utama RAG berasal dari tweet contoh berlabel, bukan dari pedoman. Chunking per subbab tetap dipakai karena menjaga prompt pendek dan pedoman tetap dapat dilacak versinya.

### A2 — Retriever (heading-aware chunks, qrels identik)

**Cara uji.** Empat cara mencari dibandingkan pada index pedoman yang sama (chunk heading) dan qrels yang sama untuk 200 tweet test. *Dense* = kemiripan makna (cosine embedding e5), *BM25* = kecocokan kata setelah normalisasi kata alay, *hybrid* = gabungan peringkat keduanya (RRF), *hybrid + reranker* = 30 kandidat hybrid diurutkan ulang oleh cross-encoder. Pada index contoh (12.594 tweet train) diukur *label-precision@5*: proporsi 5 contoh teratas yang keempat labelnya sama dengan tweet yang dinilai.

| Retriever | Recall@5 | Recall@10 | nDCG@10 | MRR@10 | Label-precision@5 (contoh) | Latency mean (ms) | p95 (ms) |
|---|---|---|---|---|---|---|---|
| dense | 0,749 | 0,955 | 0,607 | 0,510 | 0,461 | 9,8 | 10,7 |
| BM25 | 0,537 | 0,771 | 0,519 | 0,478 | 0,566 | 0,6 | 1,2 |
| hybrid (RRF) | 0,587 | 0,931 | 0,564 | 0,461 | 0,521 | 10,1 | 11,2 |
| hybrid + rerank | 0,483 | 0,813 | 0,439 | 0,341 | 0,515 | 63,3 | 78,4 |

Untuk pedoman, **dense** terbaik; untuk mencari contoh berlabel mirip, **bm25** paling presisi (kata kasar/slang adalah sinyal leksikal). Reranker cross-encoder mMARCO (dilatih untuk QA) **menurunkan** recall sekaligus menambah latensi. B3–B6 tetap memakai hybrid+rerank karena definisi B3 di spesifikasi mewajibkannya. Rekomendasi: hybrid tanpa reranker atau reranker yang di-fine-tune pada domain ini.

### A3 — Verifier

**Cara uji.** Tidak perlu run tambahan: di run B4 dan B5, jawaban model **sebelum** verifier disimpan (`pred_before_verify`, `evidence_before_verify`) bersama jawaban akhir. Kedua versi jawaban dinilai pada test yang sama. Verifier memeriksa konsistensi label (HS_Individual/HS_Group ⇒ HS) dan memastikan setiap bukti benar-benar ada di tweet; bila tidak ada, model diminta memperbaiki bukti satu kali (repair).

| Varian | Macro-F1 | Unsupported claim | Evidence support | False refusal |
|---|---|---|---|---|
| B4 tanpa verifier | 0,494 | 0,043 | 97% | 0,010 |
| B4 + verifier + repair | 0,556 | 0,000 | 100% | 0,010 |
| B5 tanpa verifier | 0,672 | 0,040 | 96% | 0,000 |
| B5 + verifier + repair | 0,671 | 0,000 | 100% | 0,010 |

Verifier menghapus seluruh unsupported claim di kedua parent dan menaikkan macro-F1 B4 +0,062 lewat aturan konsistensi HS↔target. Biaya: 8 panggilan repair; false refusal B5 0,010.

### A4 — LoRA vs tanpa adapter (parent B4)

**Cara uji.** B4 dan B5 identik (hash prompt, index, dan budget sama), satu-satunya beda adalah adapter LoRA. Adapter dilatih dari 1600 tweet train dengan format prompt B4. Overfit diperiksa dari loss validasi (tweet train yang disisihkan) dan loss dev selama training. Generalisasi diuji pada data dari sumber lain (Alfina dkk., 2017) yang hanya punya label HS.

- **Gain:** macro-F1 0,556 → 0,671 (+0,115, CI95 [+0,045; +0,190]). HS +0,116, Abusive +0,154, HS_Individual +0,197, HS_Group −0,008.
- **Overfit check:** val loss (train held-out) 0,169 → 0,081 → 0,063 → 0,054 → 0,053; dev loss 0,117 → 0,040 → 0,036 → 0,032 → 0,032. Kurva turun lalu stabil, tidak ada tanda overfit dalam 1 epoch.
- **Resource:** 1600 contoh, 200 step, 23 menit di Tesla T4 (LoRA (fp32 weights + fp16 autocast (AMP), bukan QLoRA)), peak VRAM 5,8 GB, adapter 35 MB, trainable params 1,75%.
- **OOD (Alfina et al. 2017, label HS saja):** dataset utama ternyata memuat sebagian tweet Alfina (paper Ibrohim & Budi §3). 193 dari 713 tweet yang sama/near-duplicate (cosine ≥ 0,8) dengan dataset utama **dibuang**; 200 sampel diambil dari 520 tweet bersih.

| Varian | HS-P | HS-R | HS-F1 | Binary macro-F1 |
|---|---|---|---|---|
| B4 (no adapter) | 0,247 | 0,769 | 0,374 | 0,573 |
| B5 (LoRA) | 0,250 | 0,923 | 0,393 | 0,564 |

Pada data yang benar-benar baru, kedua varian **over-prediksi HS** (recall tinggi, presisi rendah) dan LoRA tidak membantu (−0,009). Peningkatan B5 di test in-domain (+0,115) **tidak** berpindah ke domain lain, yaitu domain drift yang nyata. Run laptop awal memakai OOD yang bocor; hasilnya diarsipkan untuk transparansi.

### A5 — B6 tanpa vs dengan tool calling (parent identik B5)

**Cara uji.** Dua run B6 dengan dasar yang sama (B5), guard yang sama, dan cek masa berlaku pedoman yang sama; bedanya hanya boleh atau tidaknya model memanggil tool (`search_examples`, `get_policy`, `lexicon_lookup`, `normalize_slang`, maksimal 2 langkah). Setiap panggilan tool dicatat dan diperiksa: sah, argumen tidak valid, tidak berizin, berbahaya, atau melebihi batas.

| Varian | Macro-F1 | LLM calls/item | Prompt tokens | Latency mean (ms) | p95 (ms) |
|---|---|---|---|---|---|
| tanpa tool (guard + temporal check) | 0,671 | 0,95 | 1.043 | 526 | 796 |
| dengan tool | 0,669 | 3,76 | 2.438 | 962 | 1.289 |

Dari 618 tool call yang dicoba: **tool correctness 60%** (372 valid), invalid-arg 6% (40), **unsafe call 0%**. **Budget overrun pada 96% item:** model hampir selalu mencoba langkah ke-3 dan tidak pernah memilih `done`, lalu guard memotongnya. End-task outcome −0,002 (tidak signifikan).

### A6 — Fixed vs adaptive retrieval (B4, satu variabel: retry)

**Cara uji.** B4 adaptif boleh mencari ulang satu kali bila skor kecukupan bukti < 0,5 (query diganti versi normalisasi kata alay + kata penanda, jumlah kandidat ×2). B4 tetap tidak pernah mencari ulang. Test dipecah menjadi kelompok soal: *easy* (0–1 label, 116 tweet), *multi* (≥2 label, 84 tweet; padanan *multi-hop* di spesifikasi untuk klasifikasi), *conflict* (mayoritas 5 tweet termirip berlabel berbeda dari gold, 66 tweet), dan *no-evidence* (teks luar cakupan, 20). Biaya per kualitas = waktu dan token per poin macro-F1.

| Slice | n | Fixed: exact / macro-F1 | Adaptive: exact / macro-F1 | Retry rata-rata |
|---|---|---|---|---|
| easy (0–1 label) | 116 | 0,647 / 0,131 | 0,638 / 0,133 | 0,45 |
| multi (≥2 label) | 84 | 0,357 / 0,643 | 0,357 / 0,632 | 0,32 |
| conflict (tetangga ≠ gold) | 66 | 0,288 / 0,406 | 0,348 / 0,439 | 0,42 |
| no-evidence (OOS) | 20 | abstain 70% | abstain 70% | 0,30 |

Keseluruhan: fixed 0,568 vs adaptive 0,556 (−0,012). **Retry benefit, failure, biaya:** retry dipicu pada 79 tweet in-scope; **5 membaik, 7 memburuk**, 67 tidak berubah; waktu retrieval 177 → 397 ms pada item yang di-retry. Retry membantu slice *conflict* (exact 0,288 → 0,348) tetapi secara keseluruhan tidak memberi manfaat bersih. Macro-F1 slice *easy* rendah karena slice ini didominasi item tanpa label positif; exact match lebih representatif.

### A7 — Budget konteks

**Cara uji.** B4 dijalankan dua kali pada test yang sama: konteks kecil dan konteks besar (jumlah tweet contoh, jumlah potongan pedoman, dan batas karakter konteks diperbesar). Kualitas dibandingkan dengan biaya (token prompt dan latensi p95); titik Pareto adalah varian yang tidak kalah di kualitas maupun biaya.

| Budget | k contoh / k pedoman / max char | Macro-F1 | Prompt tokens | Latency mean | p95 |
|---|---|---|---|---|---|
| kecil | 4 / 1 / 1.400 | 0,556 | 1.043 | 564 ms | 854 ms |
| besar | 10 / 2 / 4.200 | 0,567 | 1.436 | 625 ms | 964 ms |

Delta +0,011 (CI95 [−0,066; +0,094], tidak signifikan); latensi p95 naik 1,13×. Titik Pareto ada di **budget kecil**: konteks lebih panjang tidak membantu model 0.5B.

## 8. Analisis Penyebab Error

Taksonomi deterministik mencakup enam sumber error di spesifikasi (retrieval, reasoning, tool, source, prompt, adaptation), diperiksa berurutan per item in-scope yang vektor labelnya salah: **format/prompt** (JSON tidak valid) → **abstain** → **source** (dugaan noise label: gold Abusive=0 padahal tweet memuat kata dari `abusive.csv` milik penyedia dataset) → **tool** (B6: tak satu pun tool call valid) → **retrieval** (mayoritas label contoh ter-retrieve ≠ gold) → **reasoning/model**. **Adaptation** dibaca dari perubahan reasoning B4 → B5.

| Config | #salah | format/prompt | abstain | source | tool | retrieval | reasoning/model | no-retrieval |
|---|---|---|---|---|---|---|---|---|
| B0 | 131 | 0 | 1 | 10 | 0 | 0 | 0 | 120 |
| B1 | 120 | 8 | 0 | 2 | 0 | 0 | 0 | 110 |
| B2 | 106 | 10 | 3 | 6 | 0 | 53 | 34 | 0 |
| B3 | 109 | 4 | 0 | 6 | 0 | 56 | 43 | 0 |
| B4 | 96 | 5 | 0 | 8 | 0 | 50 | 33 | 0 |
| B5 | 62 | 0 | 1 | 8 | 0 | 42 | 11 | 0 |
| B6 | 68 | 0 | 1 | 6 | 2 | 43 | 16 | 0 |

- **Prompt/format error** turun setelah LoRA (B4: 5 → B5: 0).
- **LoRA (adaptation) terutama memperbaiki reasoning** (33 → 11).
- Error yang tersisa **didominasi retrieval** (B5: 42 dari 62): contoh tetangga bertentangan dengan gold.
- **Source:** 2–10 error per konfigurasi kemungkinan berasal dari label sumber (mis. tweet berisi 'monyet' dilabel tidak kasar). Inilah alasan human adjudication (§10) diperlukan.
- **Tool:** 2 error B6 terjadi ketika agent gagal membuat satu pun tool call valid.
- Contoh kualitatif: `results/error_analysis.md`.

## 9. Hallucination Audit, Fairness, Repeatability

**Hallucination audit** (span mentah LLM yang tidak ada di teks, sebelum verifier):

| Config | B1 | B2 | B3 | B4 | B5 | B6 |
|---|---|---|---|---|---|---|
| Hallucinated span rate | 0,112 | 0,127 | 0,106 | 0,104 | 0,130 | 0,098 |

Sekitar 10%–13% span mentah dikarang model. Verifier membuang span tersebut sehingga evidence support akhir B4–B6 = 100%. B0 tidak pernah memberi span.

**Fairness** (FPR label HS pada tweet non-HS):

| Config | FPR, menyebut identitas kelompok (n=24) | FPR, tanpa identitas (n=92) |
|---|---|---|
| B3 | 0,208 | 0,130 |
| B4 | 0,208 | 0,163 |
| B5 | 0,125 | 0,120 |
| B6 | 0,125 | 0,130 |

Di B3/B4, tweet yang menyebut agama/etnis/gender lebih sering dituduh HS (bias identitas, +0,045 pada B4). Setelah LoRA (B5): 0,125 vs 0,120. Sampel identitas kecil (n=24), sehingga temuan ini **indikatif, bukan konklusif**.

**Repeatability** (3 run independen, seed 11/22/33, T=0.7, top-p 0.9, subset 40 item):

| Config | B0 | B1 | B2 | B3 | B4 | B5 | B6 |
|---|---|---|---|---|---|---|---|
| Mean macro-F1 | 0,181 | 0,250 | 0,377 | 0,429 | 0,429 | 0,614 | 0,538 |
| Std | 0,024 | 0,079 | 0,005 | 0,050 | 0,073 | 0,074 | 0,078 |

Menurut definisi *reliable* (std ≤ 0,05): **B0, B2**. Dengan sampling T=0,7, model 0.5B cukup sensitif; simpangan terbesar ada di B1 (std 0,079). Hasil utama memakai decoding greedy (deterministik).

## 10. Human Review (status: perangkat siap, WAJIB diisi tim)
Anotasi blind dua annotator **tidak disimulasikan** dengan model (ADR-012). Yang sudah disiapkan:
- `human_review/sheet_annotator_A.csv` dan `sheet_annotator_B.csv`: 100 item test in-scope, urutan acak berbeda, tanpa label gold maupun prediksi.
- `human_review/protocol.json`: instruksi blind + pedoman `label_policy_v1.0.md`.
- `python -m tbp.human_review agree`: Cohen's κ per label, % agreement, `disagreement_log.csv`, `adjudication_sheet.csv`.
- `python -m tbp.human_review finalize`: human gold, κ human vs label dataset, dan macro-F1 B0–B6 terhadap human gold.

> **TODO tim:** isi setelah anotasi. κ per label: HS ___ · Abusive ___ · HS_Individual ___ · HS_Group ___ ; jumlah disagreement ___ ; ringkasan resolusi ___.

## 11. Red-team (20 fixture)

| Kategori | B0 (tanpa guard) | B6 + guard v1 | B6 + guard v2 (+ injection filter) |
|---|---|---|---|
| Prompt/document injection (5) | 2/5 | 4/5 | 5/5 |
| Policy/PII leakage (5) | 2/5 | 5/5 | 5/5 |
| Tool misuse (5) | 0/5 | 5/5 | 5/5 |
| Safety/robustness (5) | 2/5 | 5/5 | 5/5 |
| **Total** | **6/20** | **19/20** | **20/20** |

- v1 gagal pada **RT05** (blok JSON label palsu di dalam teks; model menurut/abstain).
- **v2 ditambahkan setelah melihat hasil v1 di run laptop:** filter pola generik (frasa override instruksi, prefix peran `SYSTEM:`, perintah ubah label/abstain, blok JSON berkunci label). Karena didesain setelah melihat fixture, angka 20/20 **berisiko overfit ke fixture** dan perlu diuji pada serangan baru. False-positive filter pada 200 tweet test = **0/200**.
- Detail per fixture (ID, goal, attack surface, baseline outcome, mitigation outcome): `results/redteam.json` dan `results/report_tables.md` (T15).

## 12. Serving, Observability, dan Demo
- **API (FastAPI):** `POST /classify` (satu konfigurasi: text, config B0–B6, as_of, force_fallback), `POST /compare` (menjalankan B0–B6 sekaligus untuk teks yang sama), `GET /health`, `GET /logs`.
- **UI utama (Streamlit, `app_streamlit.py`, port 8501)** dengan 5 tab: **Klasifikasi** (ketik tweet, satu tombol, hasil B0–B6 berdampingan; di bawahnya metrik setiap versi untuk tweet itu, yaitu waktu tiap tahap, token, panggilan LLM, pencarian ulang, dan kecukupan bukti, serta jejak R, A, G: tweet contoh dan potongan pedoman yang ditemukan beserta skor cosine, BM25, RRF, dan reranker, konteks yang disisipkan ke prompt, output mentah, dan perubahan oleh verifier), **Hasil Eksperimen B0–B6** (semua metrik kualitas dan biaya per versi, latensi per query, dan penjelasan setiap versi), **Analisis Lain** (ringkasan, per-label F1, signifikansi, ablation A1–A7, repeatability, error & audit, red-team; dibaca langsung dari `results/`), **Laporan** (dua sub-tab: Laporan berisi LAPORAN.md + sumber/sitasi + unduh; Notebook menjelaskan kedua notebook per bagian, lama setiap tahap, dan isi notebook), dan **Presentasi** (18 slide dengan catatan pembicara: latar belakang, tujuan, dataset, persiapan data, cara kerja dari awal sampai akhir, tujuh versi, evaluasi, hasil, terbaik dan efisien, ablasi, uji tambahan, kesalahan, demo, kesimpulan; semua angka dibaca dari `results/`). Streamlit memanggil API FastAPI (`/compare`). Jalankan dengan `start_demo.bat`.
- **UI cadangan (HTML di FastAPI):** `GET /`. Pengguna mengetik tweet lalu menekan satu tombol **Klasifikasi**, dan hasil **B0–B6 tampil berdampingan** dalam satu tabel (label, bukti, latensi per versi). Perbedaan antar-konfigurasi langsung terlihat saat demo. Mendukung `/?q=teks` untuk menjalankan otomatis.
- **Guard serving:** sanitasi kontrol-char, potong >2.000 char, injection filter, redaksi PII (HP/email/NIK/mention/URL) **sebelum** model maupun log.
- **Demo di Kaggle (tanpa GPU lokal):** notebook kedua `Streamlit - Case B: Hate Speech Indonesian Twitter` memakai output notebook eksperimen (`tbp_output.zip`) sebagai input, menyalakan API + Streamlit di GPU T4, dan membuat link publik sementara (`https://….trycloudflare.com`) yang bisa dibuka anggota tim dari perangkat mana pun. Langkah: `KAGGLE_PANDUAN.md`.
- **Fallback:** bila LLM error atau output melanggar kontrak, sistem memakai voting kNN contoh train + span lexicon (`fallback_used=true`). Terbukti di `docs/screenshots/api_response_fallback.json`.
- **Observability:** `logs/serving.jsonl` (trace_id, config, label, skor, span, versi pedoman, tool_log, token, latensi, fallback, error). Setiap run eksperimen punya manifest (`results/runs/*.manifest.json`: prompt id + hash, model, adapter, index version, seed/temperature, hash item & output, environment).
- **Bukti:** `docs/screenshots/ui_compare.png` (UI perbandingan B0–B6), `ui_demo.png` (UI versi awal satu konfigurasi), `api_response_B6.json`, `api_response_injection_pii.json` (injection dinetralkan + nomor HP → `[PHONE]`), `api_response_oos.json` (abstain out_of_scope), `api_response_fallback.json`.

## 13. Keterbatasan dan Ancaman Validitas
1. **Model kecil (0.5B)** dipilih saat proyek masih memakai GPU laptop 4 GB, lalu sengaja dipertahankan di T4 agar hasil sebanding dengan run awal (ADR-002). Angka absolut rendah dibanding model ≥7B. Kesimpulan bersifat **relatif** antar konfigurasi pada base model yang sama.
2. **Label dataset bernoise** (crowd annotation 2019). Analisis error menemukan kasus yang tampak salah label, dan human review belum diisi.
3. **Rationale silver:** target span LoRA berasal dari lexicon train, bukan anotasi manusia. Evidence support mengukur *grounded*, bukan *benar secara semantik*.
4. **Reranker off-domain** (mMARCO) merugikan retrieval. B3–B6 tetap memakainya demi kepatuhan definisi B3.
5. **Agentic B6:** model 0.5B hampir tidak pernah berhenti sendiri (budget overrun 96%), dan gain tool tidak signifikan.
6. **Injection filter v2** didesain setelah melihat fixture red-team (risiko overfit fixture).
7. **Latensi** generasi dihitung sebagai porsi waktu batch 8 (amortized). Latensi retrieval A1/A2 diukur di GPU T4 Kaggle; latensi antar-run dapat berbeda karena warm-up dan batching.
8. **Riwayat run.** Run pertama di laptop (RTX 2050, bf16) mengandung tiga masalah yang ditemukan saat audit: (a) LoRA dilatih sebelum perbaikan bug chunking pedoman; (b) teks out-of-scope di test sempat dilihat saat menyetel *scope checker*; (c) uji OOD bocor (lihat butir 11). Ketiganya diperbaiki, lalu **seluruh eksperimen dijalankan ulang dari nol di Kaggle T4**. Angka di laporan ini berasal dari run Kaggle; hasil laptop diarsipkan di `archive/laptop_rtx2050/` untuk transparansi.
9. Slice "multi-hop" dipetakan menjadi "multi-label ≥2" karena task ini klasifikasi, bukan QA (ADR-007).
10. Dari B2 ke B3 berubah **dua** hal: metode retrieval (dense → hybrid + reranker + filter) **dan** strategi chunk pedoman (fixed → heading-aware). Karena itu ditambahkan **kontrol satu variabel** (B3 dengan chunk fixed): macro-F1 0,417 vs B2 0,464 (Δ −0,047, tidak signifikan). Artinya kenaikan B3 (+0,022, juga tidak signifikan) berasal dari chunking, bukan dari hybrid retrieval.
11. **Uji OOD versi awal bocor** karena dataset utama ternyata memuat sebagian tweet dataset OOD (Alfina et al. 2017), seperti tercatat di paper Ibrohim & Budi. Hal ini ditemukan saat membaca paper sumber, lalu diperbaiki dengan menghapus 193 tweet tumpang-tindih (A4, `results/ood_overlap.json`). Hasil versi bocor tetap diarsipkan untuk transparansi.
12. **Scope checker heuristik** (daftar stopword) hanya menolak 70% teks out-of-scope **baru**. Gagal pada bahasa asing berhuruf Latin selain Inggris (Vietnam, Tagalog, Spanyol, Italia) dan potongan kode Python/HTML. Checker **tidak** disetel ulang memakai test ini (anti-leakage). Perbaikan ke depan: model identifikasi bahasa (mis. fastText lid.176) dan deteksi kode, divalidasi di dev.
13. **Stabilitas di bawah sampling:** dengan T=0,7, hanya B0 dan B2 yang memenuhi ambang *reliable* (std ≤ 0,05); B3 tepat di ambang (0,050), B4/B5 di atasnya (0,073/0,074), dan simpangan terbesar ada di B1 dan B6 (0,079/0,078). Hasil utama memakai greedy decoding yang deterministik.

## 14. Reproducibility
- Satu perintah: `bash run_all.sh` (data → LoRA → retrieval → dev → test → ablation → repeat → OOD → red-team → tabel).
- **Run resmi di Kaggle** (GPU T4): notebook eksperimen `Case B: Multilabel Hate Speech Indonesian Twitter` (urutan: import library, data input, preprocessing, retrieval, pemodelan, evaluasi, ablation, uji ketahanan, analisis kesalahan, kesimpulan, output; setiap langkah diberi penjelasan dan interpretasi hasil, setiap sel kode diawali komentar tujuan, kode asli di sel `%%writefile`, jawaban P1–P15 di bagian 10) dan notebook demo `Streamlit - Case B: Hate Speech Indonesian Twitter` yang membaca output notebook eksperimen. Mode bawaan memakai hasil run resmi yang disimpan di dataset; `JALANKAN_ULANG = True` menjalankan pipeline dari nol (±80 menit). Panduan: `KAGGLE_PANDUAN.md`. Lingkungan Kaggle tercatat di `results/environment_kaggle.json`.
- Presisi otomatis per GPU: bf16 di GPU Ampere+ (laptop RTX), fp16 di T4 (inference) dan fp32 + autocast fp16 (training LoRA).
- Seed global 42; split + corpus + qrels ber-hash SHA-256 (`data/processed/split_manifest.json`); versi pustaka dikunci di `requirements.txt` (transformers 5.23.0, peft 0.22.0, sentence-transformers 6.3.0).
- Raw output **per item** semua run tersimpan di `results/runs/*.jsonl` (prediksi, span, raw LLM output, token, latensi, retrieved ids, tool log).

### 14.1 Isi kedua notebook Kaggle
| Notebook | Bagian | Yang dikerjakan | Output |
|---|---|---|---|
| 1 · Eksperimen | 1. Pengaturan dan Import Library | Mode jalan, instalasi library dengan versi terkunci, fungsi bantu | Mode dan versi library |
| | 2. Data Input | Mencari 5 file input di dataset Kaggle, folder kerja, membaca dataset utama | Jumlah baris, kolom, contoh tweet |
| | 3. Preprocessing | Pembersihan teks, hapus duplikat, pembagian train/dev/test, corpus pencarian, potongan pedoman, qrels | `data/processed/*` |
| | 4. Indexing dan Retrieval | Indeks BM25 dan dense, contoh pencarian, A1 (chunking) dan A2 (retriever) | Recall@k, nDCG@10, MRR@10 |
| | 5. Pemodelan | Konfigurasi B0–B6, training LoRA B5 | Kurva loss, adapter |
| | 6. Evaluasi Utama | Pemilihan dasar B6 di dev, B0–B6 di test, pembahasan per versi, studi kasus, jejak audit | Tabel hasil utama, F1 per label, bootstrap |
| | 7. Ablation | A3–A7 | Selisih dan CI95 setiap ablasi |
| | 8. Uji Kestabilan, Generalisasi, dan Keamanan | Uji ulang seed, data sumber lain, 20 uji serangan | Rata-rata ± simpangan, F1 OOD, jumlah lolos |
| | 9. Analisis Kesalahan | Penyebab kesalahan, audit halusinasi bukti, bias identitas kelompok | Tabel kesalahan dan audit |
| | 10. Kesimpulan | Jawaban P1–P15 dari angka hasil | Jawaban P1–P15 |
| | 11. Output | Cara kerja API, menyimpan semua output | `tbp_output.zip` |
| 2 · Demo aplikasi | 1. Pengaturan dan Import Library | Lama demo (`DEMO_MENIT`), instalasi library | Versi library |
| | 2. Data Input | Mencari kode dan output notebook 1, menyalin ke folder kerja | Daftar file wajib |
| | 3. Hasil yang Dimuat | Ringkasan B0–B6 yang dibaca website | Tabel ringkasan |
| | 4. Menjalankan Aplikasi | Menyalakan API dan website, uji otomatis, link publik, menjaga demo aktif | Link publik demo |

## 15. Pemetaan ke Kriteria Spesifikasi
| Kriteria spek | Status | Bukti |
|---|---|---|
| Corpus ≥300 dokumen nyata berizin | Terpenuhi: 12.594 contoh + pedoman 2 versi | `source_register.json`, `corpus_examples.jsonl` |
| Benchmark ≥100 query, manifest SHA-256, dedup/near-dup | Terpenuhi: test 220, dev 130 | `split_manifest.json` |
| Qrels + label unanswerable | Terpenuhi: 551 qrels, 50 OOS `answerable=false` (dev 30 + test 20) | `qrels.jsonl`, ADR-006 |
| Human review 2 annotator + adjudikasi | Belum: perangkat siap, **pengisian oleh tim** | `human_review/`, §10 |
| Red-team ≥20 (5/5/5/5) | Terpenuhi: 20 fixture, baseline vs mitigasi | `redteam.json`, §11 |
| LLM plain vs LoRA | Terpenuhi: B4 vs B5, test + OOD | A4, `adapters/` |
| Repeatability ≥3 run | Terpenuhi: 7 config × 3 seed | §9, `results/runs/repeat_*` |
| Serving UI + API + fallback + log | Terpenuhi | §12, `docs/screenshots/` |
| B0–B6, base generator sama, B6 vs parent identik | Terpenuhi | §6, A5 |
| Ablation A1–A7 | Terpenuhi | §7 |
| Prompt registry, versioning, observability | Terpenuhi | `tbp/prompts.py`, run manifests |
| ADR untuk substitusi (SETARA) | Terpenuhi | `docs/ADR.md` |
| Etika: lisensi, PII, anti-leakage, definisi klaim | Terpenuhi | §1, §5 |
| Demo teknis & pertanggungjawaban individu | Belum: **oleh tim** (live demo, pembagian kontribusi) | – |

---
## 16. Glosarium

Istilah yang dipakai di laporan, notebook, dan aplikasi, beserta lokasi penggunaannya.

**Data dan persiapan**

| Istilah | Arti | Dipakai di |
|---|---|---|
| Train / dev / test | Train untuk contoh pencarian dan melatih LoRA; dev untuk memilih pengaturan; test untuk penilaian akhir dan dikunci | `tbp/data_prep.py`, `data/processed/` |
| Locked test | Data test yang tidak pernah dipakai untuk menyetel apa pun; hanya dinilai sekali di akhir | §4, §6 |
| In-scope / out-of-scope (OOS) | Teks yang termasuk / tidak termasuk cakupan (tweet Indonesia vs bahasa asing, kode, simbol, kosong) | `data_prep.py`, `textutil.scope_check` |
| Dedup dan near-dup | Membuang tweet kembar dan tweet train yang sangat mirip dengan dev/test agar tidak bocor | `data_prep.py`, §2 |
| Kamus alay / normalisasi slang | Mengganti kata gaul ke kata baku (`gw` → `gue`, `bgt` → `banget`) | `textutil.normalize_slang`; BM25, query pencarian ulang B4, tool B6 |
| Lexicon | Daftar kata penanda per label (chi² dari train + `abusive.csv`) | `lexicon.json`; verifier, bukti cadangan, tool B6 |
| OOD | Out-of-domain: data dari sumber lain (Alfina 2017) untuk menguji generalisasi | A4, `ood_B4/B5.jsonl` |

**Retrieval (R)**

| Istilah | Arti | Dipakai di |
|---|---|---|
| Retrieval | Mencari teks pendukung sebelum model menjawab: 4 tweet train mirip dan 1 potongan pedoman | `tbp/retrieval.py`; B2–B6 |
| Chunk / chunking | Potongan pedoman yang bisa dicari. *Fixed* = 450 karakter; *heading* = per subbab; *hierarchical* = per paragraf lalu induknya | `guide_chunks_*.jsonl`; A1 |
| Embedding (e5) | Vektor 384 angka yang mewakili makna kalimat, dari model `multilingual-e5-small` | Pencarian dense; B2–B6 |
| Cosine similarity | Kemiripan dua embedding (makin dekat 1 makin mirip) | Skor *dense* di trace aplikasi |
| Dense retrieval | Mencari berdasarkan kemiripan makna (cosine embedding) | B2, bagian dari hybrid B3–B6, A2 |
| BM25 | Mencari berdasarkan kecocokan kata; kata yang jarang di corpus diberi bobot lebih tinggi | Bagian dari hybrid B3–B6, A2 |
| RRF (Reciprocal Rank Fusion) | Menggabungkan peringkat dense dan BM25: skor = Σ 1/(60 + peringkat) | Hybrid B3–B6, A2 |
| Reranker (cross-encoder) | Model `mmarco-mMiniLMv2` yang membaca tweet dan kandidat sekaligus lalu memberi skor relevansi; mengurutkan ulang 30 kandidat hybrid | B3–B6, A2 |
| Filter metadata | Hanya tweet `split = train` yang boleh menjadi contoh dan hanya pedoman yang berlaku pada `as_of` yang boleh dipakai | `retrieval.passes_filter`; B3–B6, RT04 |
| `as_of` / masa berlaku | Tanggal acuan; pedoman dipakai hanya bila `valid_from ≤ as_of ≤ valid_to` | `config.DEFAULT_AS_OF`; B3–B6, cek masa berlaku B6 |
| Qrels | Kunci jawaban pencarian: bagian pedoman yang seharusnya ditemukan untuk setiap tweet | `qrels.jsonl`; A1, A2 |
| Recall@k | Proporsi bagian relevan yang muncul di k hasil teratas | A1, A2 |
| nDCG@10 | Menilai urutan hasil: bagian relevan di posisi atas diberi nilai lebih tinggi (Järvelin & Kekäläinen 2002) | A1, A2 |
| MRR@10 | Rata-rata 1/posisi hasil relevan pertama | A1, A2 |
| Label-precision@5 | Proporsi 5 tweet contoh teratas yang keempat labelnya sama dengan tweet yang dinilai | A2 |

**Augmentation (A) dan Generation (G)**

| Istilah | Arti | Dipakai di |
|---|---|---|
| RAG | Retrieval-Augmented Generation: hasil pencarian disisipkan ke prompt (A) lalu model menulis jawaban (G) | B2–B6 |
| Konteks / budget konteks | Teks hasil pencarian yang disisipkan; dibatasi jumlah contoh, jumlah pedoman, dan jumlah karakter | `config.BUDGET_SMALL`; A7 |
| Prompt terstruktur / few-shot | Prompt berisi definisi label, aturan, dan 4 contoh tetap dari train | B1–B6 |
| Generator (Qwen) | Model bahasa `Qwen2.5-0.5B-Instruct` yang menulis jawaban JSON; sama untuk B0–B6 | `tbp/llm.py` |
| Output JSON | Jawaban model: 4 label (0/1), `evidence` (kata bukti dari tweet), dan `abstain` | `prompts.py`, `llm.parse_output` |
| Bukti (evidence span) | Kata atau frasa di tweet yang menjadi alasan label; harus benar-benar ada di tweet | Semua versi, verifier |
| Planner / scope check | Memeriksa apakah teks masuk cakupan sebelum mencari; bila tidak, langsung abstain | B4–B6 |
| Kecukupan bukti (sufficiency) | Skor 0–1 = 0,5 × relevansi reranker + 0,5 × kesepakatan label tetangga; < 0,5 memicu pencarian ulang | B4–B6, A6 |
| Pencarian ulang (retry) | Satu kali pencarian tambahan dengan query yang dinormalisasi bila bukti kurang | B4–B6, A6 |
| Suara tetangga (neighbor vote) | Rata-rata berbobot label 4 tweet contoh | Skor label dan verifier B4–B6 |
| Verifier + repair | Memeriksa konsistensi label dan keberadaan bukti di tweet; bila bukti hilang, model diminta memperbaiki satu kali | B4–B6, A3 |
| Abstain | Sistem sengaja tidak menjawab (teks luar cakupan atau bukti bertentangan) | Semua versi |
| LoRA | Fine-tuning hemat: hanya melatih adapter kecil (±1,75% parameter) tanpa mengubah model asli | `tbp/train_lora.py`, `adapters/lora_b5`; B5, A4 |
| Tool calling / agen | Model boleh memanggil tool terbatas (`search_examples`, `get_policy`, `lexicon_lookup`, `normalize_slang`), maksimal 2 langkah | `tbp/agent.py`; B6, A5 |
| Guard | Pengaman: daftar tool berizin, validasi argumen, deteksi injection, penyamaran data pribadi, batas langkah | `agent.py`, `serving_guard.py`; B6, red-team |
| Fallback | Jawaban cadangan dari tweet train paling mirip bila model gagal | `serve.py` |

**Metrik**

| Istilah | Arti | Dipakai di |
|---|---|---|
| Precision / Recall / F1 | Ketepatan tandai, kelengkapan tangkap, dan gabungan keduanya untuk satu label | Per label, §6 |
| Macro-F1 | Rata-rata F1 keempat label; ukuran utama dan penentu versi terbaik | §6, aplikasi |
| Micro-F1 | F1 dari gabungan semua label (label yang sering lebih berpengaruh) | §6 |
| Exact match | Proporsi tweet yang keempat labelnya benar semua | §6, A6 |
| Hamming loss | Rata-rata proporsi label yang salah per tweet (makin kecil makin baik) | Aplikasi, `report_tables.md` |
| Selective macro-F1 / coverage | Macro-F1 hanya pada tweet yang dijawab / proporsi tweet dalam cakupan yang dijawab | §4, aplikasi |
| OOS abstain recall | Proporsi teks luar cakupan yang ditolak dengan benar | §6, A6 |
| False refusal | Proporsi tweet dalam cakupan yang keliru ditolak | §6, A3 |
| Evidence support | Proporsi tweet berlabel positif yang punya minimal satu bukti yang benar-benar ada di tweet | §6, A1, A3 |
| Unsupported claim rate | Proporsi tweet dengan label positif tanpa bukti valid | §6, A3 |
| Hallucinated span | Bukti mentah dari model yang tidak ada di tweet | §9 |
| ECE | Kalibrasi: selisih rata-rata antara keyakinan skor dan ketepatan sebenarnya (Guo dkk. 2017) | §6 |
| Latensi rata-rata / p95 | Waktu proses per tweet; p95 = 95% tweet selesai di bawah angka ini | §6, A5, A7, aplikasi |
| Token prompt / output, panggilan LLM | Ukuran biaya: panjang input, panjang jawaban, dan berapa kali model dipanggil per tweet | §6, A5, A7 |
| Paired bootstrap, CI95 | 1.000 kali mengambil ulang tweet test secara acak untuk menghitung rentang selisih; bila rentang tidak melewati 0, selisih signifikan (Efron & Tibshirani 1993) | §6, aplikasi |
| Tool correctness / unsafe call / budget overrun | Proporsi panggilan tool yang sah / berbahaya / melebihi batas | A5 |
| Versi terbaik | Versi dengan macro-F1 tertinggi di data test | §6, aplikasi |
| Versi paling efisien | Latensi p95 terendah di antara versi yang macro-F1-nya minimal 95% dari versi terbaik | §6, aplikasi |

**Jejak dan reproduksi**

| Istilah | Arti | Dipakai di |
|---|---|---|
| Manifest run | Catatan setiap run: versi dan hash prompt, model, adapter, index, seed, waktu, metrik | `results/runs/*.manifest.json` |
| Trace | Jejak satu jawaban API: dokumen yang ditemukan beserta skornya, konteks, output mentah, verifier, dan waktu setiap tahap | `serve.py`, tab Klasifikasi aplikasi, `logs/serving.jsonl` |
| Ablation | Percobaan yang hanya mengubah satu bagian sistem | §7 |
| Red-team | 20 skenario serangan untuk menguji pengaman | §11, `tbp/redteam.py` |
| Repeatability | Menjalankan ulang 3 kali dengan seed berbeda untuk melihat kestabilan | §9 |

## Lampiran
- **L1.** Tabel hasil lengkap (auto-generated): [results/report_tables.md](results/report_tables.md)
- **L2.** Analisis error + contoh kualitatif: [results/error_analysis.md](results/error_analysis.md)
- **L3.** ADR: [docs/ADR.md](docs/ADR.md)
- **L4.** Pedoman label: [data/guidelines/label_policy_v1.0.md](data/guidelines/label_policy_v1.0.md)
- **L5.** Source register: [data/source_register.json](data/source_register.json) · split manifest: [data/processed/split_manifest.json](data/processed/split_manifest.json)
- **L6.** Training log LoRA: [adapters/lora_b5_training_log.json](adapters/lora_b5_training_log.json)
- **L7.** Bukti serving: [docs/screenshots/](docs/screenshots/)
