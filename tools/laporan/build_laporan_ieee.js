// Membuat laporan IR format IEEE (Word .docx) dari hasil eksperimen.
// Jalankan dari root proyek:
//   .venv/Scripts/python tools/laporan/buat_gambar.py
//   node tools/laporan/build_laporan_ieee.js
// Angka dibaca dari tools/presentasi/deck_data.json (dibuat oleh tools/presentasi/data_ppt.py dari results/)
// dan results/report_tables.md, sehingga laporan selalu sama dengan hasil run resmi.
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Footer, PageNumber,
  AlignmentType, WidthType, BorderStyle, SectionType, HeadingLevel, TabStopType, LevelFormat,
  VerticalAlign, ShadingType,
} = require(path.join(ROOT, "tools", "presentasi", "node_modules", "docx"));

const D = JSON.parse(fs.readFileSync(path.join(ROOT, "tools", "presentasi", "deck_data.json"), "utf8"));
const TABEL_MD = fs.readFileSync(path.join(ROOT, "results", "report_tables.md"), "utf8");
const LAPORAN_MD = fs.readFileSync(path.join(ROOT, "LAPORAN.md"), "utf8");
// ablasi A1 tambahan (pedoman utuh dan tanpa pedoman), dari notebook Kaggle ablasi A1
const A1X = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "ablasi_a1_tanpa_chunking.json"), "utf8"));
const A1T = Object.fromEntries(A1X.tabel.map((r) => [r.Varian, r]));
const GAMBAR = path.join(__dirname, "gambar");
const OUT = process.env.DOCX_OUT || path.join(ROOT, "docs", "Laporan_IEEE_Deteksi_Ujaran_Kebencian.docx");

// ---------- tata letak IEEE (A4) ----------
const PAGE = { width: 11906, height: 16838 };
const MARGIN = { top: 1077, bottom: 1440, left: 812, right: 812 };
const GAP = 239;                                   // jarak antarkolom 4,22 mm
const FULLW = PAGE.width - MARGIN.left - MARGIN.right; // 10282
const COLW = Math.floor((FULLW - GAP) / 2);            // 5021
const FONT = "Times New Roman";
const MONO = "Courier New";

// ---------- format angka (desimal koma, ribuan titik) ----------
const minus = (s) => s.replace(/^-/, "\u2212");
const f = (x, n = 3) => (x === null || x === undefined ? "\u2013" : minus(Number(x).toFixed(n).replace(".", ",")));
const fs_ = (x, n = 3) => (x > 0 ? "+" : "") + f(x, n);
const ribu = (n) => Math.round(n).toLocaleString("de-DE");
const pct = (x, n = 0) => f(x * 100, n) + "%";
const ci = (c) => `[${fs_(c[0])}; ${fs_(c[1])}]`;
const ROMAWI = Array.from({ length: 80 }, (_, n) => { if (!n) return ""; let r = "", x = n;
  for (const [v, h] of [[50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]) while (x >= v) { r += h; x -= v; }
  return r; });

const K = ["B0", "B1", "B2", "B3", "B4", "B5", "B6"];
const M = D.main, DL = D.delta, AB = D.ablasi, RT = D.retrieval, MF = D.manifest;
const NAMA = { B0: "B0 Direct LLM", B1: "B1 Prompt terstruktur", B2: "B2 Naive RAG", B3: "B3 Hybrid RAG",
  B4: "B4 Adaptive RAG", B5: "B5 B4 + LoRA", B6: "B6 Agen + guard" };

// ---------- sitasi bernomor sesuai urutan kemunculan ----------
const PUSTAKA = {
  schmidt: "A. Schmidt dan M. Wiegand, \u201cA survey on hate speech detection using natural language processing,\u201d dalam *Proc. 5th Int. Workshop on Natural Language Processing for Social Media (SocialNLP)*, Valencia, Spanyol, 2017, hlm. 1\u201310.",
  ibrohim: "M. O. Ibrohim dan I. Budi, \u201cMulti-label hate speech and abusive language detection in Indonesian Twitter,\u201d dalam *Proc. Third Workshop on Abusive Language Online (ALW3)*, Florence, Italia, 2019, hlm. 46\u201357, doi: 10.18653/v1/W19-3506.",
  alfina: "I. Alfina, R. Mulia, M. I. Fanany, dan Y. Ekanata, \u201cHate speech detection in the Indonesian language: A dataset and preliminary study,\u201d dalam *Proc. Int. Conf. Advanced Computer Science and Information Systems (ICACSIS)*, 2017, doi: 10.1109/ICACSIS.2017.8355039.",
  lewis: "P. Lewis *et al.*, \u201cRetrieval-augmented generation for knowledge-intensive NLP tasks,\u201d dalam *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 33, 2020, hlm. 9459\u20139474.",
  qwen: "Qwen Team, \u201cQwen2.5 technical report,\u201d arXiv:2412.15115, 2024.",
  tsoumakas: "G. Tsoumakas dan I. Katakis, \u201cMulti-label classification: An overview,\u201d *Int. J. Data Warehousing and Mining*, vol. 3, no. 3, hlm. 1\u201313, 2007.",
  gao: "Y. Gao *et al.*, \u201cRetrieval-augmented generation for large language models: A survey,\u201d arXiv:2312.10997, 2023.",
  adaptive: "S. Jeong, J. Baek, S. Cho, S. J. Hwang, dan J. C. Park, \u201cAdaptive-RAG: Learning to adapt retrieval-augmented large language models through question complexity,\u201d dalam *Proc. NAACL*, 2024.",
  selfrag: "A. Asai, Z. Wu, Y. Wang, A. Sil, dan H. Hajishirzi, \u201cSelf-RAG: Learning to retrieve, generate, and critique through self-reflection,\u201d dalam *Proc. ICLR*, 2024.",
  crag: "S.-Q. Yan, J.-C. Gu, Y. Zhu, dan Z.-H. Ling, \u201cCorrective retrieval augmented generation,\u201d arXiv:2401.15884, 2024.",
  bm25: "S. Robertson dan H. Zaragoza, \u201cThe probabilistic relevance framework: BM25 and beyond,\u201d *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, hlm. 333\u2013389, 2009.",
  e5: "L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, dan F. Wei, \u201cMultilingual E5 text embeddings: A technical report,\u201d arXiv:2402.05672, 2024.",
  rrf: "G. V. Cormack, C. L. A. Clarke, dan S. B\u00fcttcher, \u201cReciprocal rank fusion outperforms Condorcet and individual rank learning methods,\u201d dalam *Proc. ACM SIGIR*, 2009, hlm. 758\u2013759.",
  nogueira: "R. Nogueira dan K. Cho, \u201cPassage re-ranking with BERT,\u201d arXiv:1901.04085, 2019.",
  mmarco: "L. Bonifacio *et al.*, \u201cmMARCO: A multilingual version of the MS MARCO passage ranking dataset,\u201d arXiv:2108.13897, 2021.",
  lora: "E. J. Hu *et al.*, \u201cLoRA: Low-rank adaptation of large language models,\u201d dalam *Proc. ICLR*, 2022.",
  react: "S. Yao *et al.*, \u201cReAct: Synergizing reasoning and acting in language models,\u201d dalam *Proc. ICLR*, 2023.",
  ndcg: "K. J\u00e4rvelin dan J. Kek\u00e4l\u00e4inen, \u201cCumulated gain-based evaluation of IR techniques,\u201d *ACM Trans. Information Systems*, vol. 20, no. 4, hlm. 422\u2013446, 2002.",
  ece: "C. Guo, G. Pleiss, Y. Sun, dan K. Q. Weinberger, \u201cOn calibration of modern neural networks,\u201d dalam *Proc. ICML*, 2017, hlm. 1321\u20131330.",
  bootstrap: "B. Efron dan R. J. Tibshirani, *An Introduction to the Bootstrap*. New York: Chapman & Hall, 1993.",
};
const urutanSitasi = [];
const c = (...keys) => "[" + keys.map((k) => {
  if (!PUSTAKA[k]) throw new Error("pustaka tidak ada: " + k);
  if (!urutanSitasi.includes(k)) urutanSitasi.push(k);
  return urutanSitasi.indexOf(k) + 1;
}).join("], [") + "]";

// ---------- rujukan tabel/gambar (dua lintasan: lintasan 1 mencatat nomor, lintasan 2 memakainya) ----------
const PETA = {};
const T = (id) => "Tabel " + (PETA["T:" + id] ? ROMAWI[PETA["T:" + id]] : "?");
const G = (file) => "Gambar " + (PETA["G:" + file] || "?");

// ---------- teks dengan markup sederhana: **tebal**, *miring*, `kode` ----------
function runs(teks, dasar = {}) {
  const hasil = [];
  for (const bagian of String(teks).split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/)) {
    if (!bagian) continue;
    if (bagian.startsWith("**")) hasil.push(new TextRun({ ...dasar, text: bagian.slice(2, -2), bold: true }));
    else if (bagian.startsWith("`")) hasil.push(new TextRun({ ...dasar, text: bagian.slice(1, -1), font: MONO, size: Math.max(14, (dasar.size || 20) - 3) }));
    else if (bagian.startsWith("*") && bagian.length > 2) hasil.push(new TextRun({ ...dasar, text: bagian.slice(1, -1), italics: true }));
    else hasil.push(new TextRun({ ...dasar, text: bagian }));
  }
  return hasil;
}

// ---------- pengelola section (2 kolom, dengan sisipan 1 kolom untuk tabel/gambar lebar) ----------
const sections = [];
let isi = [];
let kolomAktif = 1;
function tutup(kolomBerikut) {
  if (isi.length) sections.push({ kolom: kolomAktif, children: isi });
  isi = [];
  kolomAktif = kolomBerikut;
}
const tambah = (...xs) => xs.flat().forEach((x) => isi.push(x));
function lebar(...xs) { tutup(1); tambah(...xs); tutup(2); }

// ---------- blok dasar ----------
const p = (teks, opsi = {}) => new Paragraph({ style: "Body", ...opsi, children: runs(teks) });
const p0 = (teks) => p(teks, { indent: { firstLine: 0 } });
let nH1 = 0, nH2 = 0;
function h1(judul) {
  nH1 += 1; nH2 = 0;
  tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(`${ROMAWI[nH1]}. ${judul}`)] }));
}
function h2(judul) {
  nH2 += 1;
  tambah(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(`${String.fromCharCode(64 + nH2)}. ${judul}`)] }));
}
// subjudul tingkat 3 gaya IEEE: "1) Judul: teks..." dalam satu paragraf
const h3 = (no, judul, teks) => new Paragraph({ style: "Body", children: [new TextRun({ text: `${no}) ${judul}: `, italics: true }), ...runs(teks)] });

let nInstance = 0;
function butir(items, jenis = "butir") {
  nInstance += 1;
  const inst = nInstance;
  return items.map((t) => new Paragraph({ style: "Body", numbering: { reference: jenis, level: 0, instance: inst }, indent: { left: 300, hanging: 200 }, children: runs(t) }));
}

let nEq = 0;
function rumus(bagian) {
  nEq += 1;
  const anak = [new TextRun("\t")];
  for (const b of bagian) {
    if (typeof b === "string") anak.push(new TextRun({ text: b }));
    else anak.push(new TextRun({ text: b.t, italics: !!b.i, subScript: !!b.sub, superScript: !!b.sup }));
  }
  anak.push(new TextRun(`\t(${nEq})`));
  return new Paragraph({ style: "Body", indent: { firstLine: 0 }, spacing: { before: 80, after: 80 },
    tabStops: [{ type: TabStopType.CENTER, position: Math.round(COLW / 2) }, { type: TabStopType.RIGHT, position: COLW }], children: anak });
}

// ---------- tabel gaya IEEE (garis horizontal saja) ----------
const TANPA = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const GARIS = (tebal) => ({ style: BorderStyle.SINGLE, size: tebal, color: "000000" });
let nTabel = 0;
function tabel({ id, judul, kepala, baris, bobot, total = COLW, kiri = [0], ukuran = 15, catatan, tebal = [] }) {
  nTabel += 1;
  if (id) PETA["T:" + id] = nTabel;
  const jumlah = bobot.reduce((a, b) => a + b, 0);
  const lebarKol = bobot.map((b) => Math.floor((b / jumlah) * total));
  lebarKol[lebarKol.length - 1] += total - lebarKol.reduce((a, b) => a + b, 0);
  const sel = (teks, j, opsi) => new TableCell({
    width: { size: lebarKol[j], type: WidthType.DXA },
    margins: { top: 25, bottom: 25, left: 55, right: 55 },
    verticalAlign: VerticalAlign.CENTER,
    borders: { left: TANPA, right: TANPA, top: opsi.atas ? GARIS(opsi.atas) : TANPA, bottom: opsi.bawah ? GARIS(opsi.bawah) : TANPA },
    children: [new Paragraph({
      keepNext: !opsi.terakhir, keepLines: true,
      alignment: kiri.includes(j) ? AlignmentType.LEFT : AlignmentType.CENTER, spacing: { after: 0, line: 228, lineRule: "auto" },
      children: runs(String(teks), { size: ukuran, bold: !!opsi.tebal, font: FONT }),
    })],
  });
  const rows = [new TableRow({ tableHeader: true, cantSplit: true,
    children: kepala.map((t, j) => sel(t, j, { atas: 8, bawah: 4, tebal: true })) })];
  baris.forEach((r, i) => rows.push(new TableRow({ cantSplit: true,
    children: r.map((t, j) => sel(t, j, { bawah: i === baris.length - 1 ? 8 : 0, terakhir: i === baris.length - 1, tebal: tebal.includes(i) })) })));
  const hasil = [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 0 },
      children: [new TextRun({ text: `TABEL ${ROMAWI[nTabel]}`, size: 16 })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 70 },
      children: [new TextRun({ text: judul, size: 16, smallCaps: true })] }),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: lebarKol, alignment: AlignmentType.CENTER,
      borders: { top: TANPA, bottom: TANPA, left: TANPA, right: TANPA, insideHorizontal: TANPA, insideVertical: TANPA }, rows }),
  ];
  hasil.push(new Paragraph({ style: "Body", indent: { firstLine: 0 }, spacing: { before: 40, after: 140 },
    children: catatan ? runs(catatan, { size: 14 }) : [] }));
  return hasil;
}

// ---------- gambar ----------
let nGambar = 0;
function gambar(file, keterangan, penuh = false) {
  nGambar += 1;
  PETA["G:" + file] = nGambar;
  const buf = fs.readFileSync(path.join(GAMBAR, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const lebarPx = penuh ? 672 : 326;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60, line: 240, lineRule: "auto" }, children: [new ImageRun({
      type: "png", data: buf, transformation: { width: lebarPx, height: Math.round((lebarPx * h) / w) },
      altText: { title: `Gambar ${nGambar}`, description: keterangan.replace(/\*/g, ""), name: file } })] }),
    new Paragraph({ alignment: AlignmentType.BOTH, spacing: { after: 160 }, children: runs(`Gambar ${nGambar}. ${keterangan}`, { size: 16 }) }),
  ];
}

// ---------- kotak kode (prompt) ----------
function kode(baris, total = COLW) {
  return [new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: [total],
    rows: [new TableRow({ children: [new TableCell({
      width: { size: total, type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: 90, right: 90 },
      shading: { type: ShadingType.CLEAR, color: "auto", fill: "F2F2F2" },
      borders: { top: GARIS(4), bottom: GARIS(4), left: GARIS(4), right: GARIS(4) },
      children: baris.map((b) => new Paragraph({ spacing: { after: 0, line: 220, lineRule: "auto" }, children: [new TextRun({ text: b, font: MONO, size: 13 })] })),
    })] })] }),
  new Paragraph({ style: "Body", spacing: { after: 100 }, children: [] })];
}

// ---------- data dari report_tables.md dan LAPORAN.md ----------
function barisTabelMd(md, judulAwal, akhir = /^## /m) {
  const mulai = md.indexOf(judulAwal);
  if (mulai < 0) throw new Error("bagian tidak ada: " + judulAwal);
  const sisa = md.slice(mulai + judulAwal.length);
  const ujung = sisa.search(akhir);
  const blok = ujung >= 0 ? sisa.slice(0, ujung) : sisa;
  return blok.split("\n").filter((l) => l.startsWith("|") && !/^\|\s*-/.test(l)).slice(1)
    .map((l) => l.split("|").slice(1, -1).map((s) => s.trim()));
}
const HALU = barisTabelMd(TABEL_MD, "## T13.");
const FAIR = barisTabelMd(TABEL_MD, "## T14.");
const REDTEAM = barisTabelMd(TABEL_MD, "## T15.");
const ERR = barisTabelMd(LAPORAN_MD, "## 8. Analisis Penyebab Error").filter((r) => /^B\d$/.test(r[0]));
const angkaMd = (s) => (s === "-" ? "\u2013" : s.replace(".", ","));

function bangun() {
sections.length = 0; isi = []; kolomAktif = 1; nH1 = 0; nH2 = 0; nInstance = 0; nEq = 0; nTabel = 0; nGambar = 0; urutanSitasi.length = 0;
// =====================================================================
// HALAMAN JUDUL (1 kolom)
// =====================================================================
tambah(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 200, line: 240, lineRule: "auto" }, children: [new TextRun({
  text: "Deteksi Multi-Label Ujaran Kebencian dan Bahasa Kasar pada Twitter Indonesia dengan Retrieval-Augmented Generation Berbasis Bukti",
  size: 48 })] }));

const penulis = [1, 2, 3].map((i) => new TableCell({
  width: { size: Math.floor(FULLW / 3), type: WidthType.DXA }, borders: { top: TANPA, bottom: TANPA, left: TANPA, right: TANPA },
  children: [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: `[Nama Anggota ${i}]`, size: 22 })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: "NIM [isi NIM]", size: 20, italics: true })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: "[Program Studi], [Universitas]", size: 20, italics: true })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: "[Kota], Indonesia", size: 20, italics: true })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: "[email]", size: 20 })] }),
  ] }));
tambah(new Table({ width: { size: FULLW, type: WidthType.DXA }, columnWidths: [0, 1, 2].map((i) => (i < 2 ? Math.floor(FULLW / 3) : FULLW - 2 * Math.floor(FULLW / 3))),
  borders: { top: TANPA, bottom: TANPA, left: TANPA, right: TANPA, insideHorizontal: TANPA, insideVertical: TANPA },
  rows: [new TableRow({ children: penulis })] }));
tambah(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 160, after: 240 }, children: [new TextRun({
  text: "Laporan Tugas Besar Information Retrieval \u00b7 Use Case B: Evidence-Aware Multi-label Classification \u00b7 Desember 2026", size: 18, italics: true })] }));
tutup(2);

// =====================================================================
// ABSTRAK
// =====================================================================
const b5 = M[D.terbaik];
const abstrak = `Ujaran kebencian dan bahasa kasar di Twitter berbahasa Indonesia sulit dideteksi karena teksnya pendek, informal, penuh kata gaul, dan satu tweet dapat memuat beberapa pelanggaran sekaligus. Penelitian ini membangun sistem klasifikasi multi-label dengan empat label biner (HS, Abusive, HS_Individual, dan HS_Group) yang setiap keluarannya disertai potongan bukti dari teks, versi pedoman label, dan keputusan abstain untuk teks di luar cakupan. Tujuh konfigurasi (B0\u2013B6) dibandingkan dengan generator yang sama, Qwen2.5-0.5B-Instruct: prompt langsung, prompt terstruktur, naive RAG, hybrid RAG (BM25, dense, RRF, dan reranker), adaptive RAG dengan verifier, adaptive RAG dengan adapter LoRA, serta agen bertool dengan guard. Evaluasi dilakukan pada locked test 220 item dari dataset Ibrohim dan Budi (2019) dengan paired bootstrap 1.000 kali. Macro-F1 naik dari ${f(M.B0.macro_f1)} (B0) menjadi ${f(b5.macro_f1)} (${D.terbaik}). Kontribusi yang signifikan berasal dari retrieval (${fs_(DL["B2-B1"].delta)}), adaptive RAG dengan verifier (${fs_(DL["B4-B3"].delta)}), dan LoRA (${fs_(DL["B5-B4"].delta)}). Konfigurasi B4\u2013B6 mencapai evidence support ${pct(M.B4.evidence_support)} tanpa klaim tak berbukti dan menolak ${pct(M.B4.oos_abstain_recall)} teks di luar cakupan. Tujuh ablasi (A1\u2013A7) menunjukkan bahwa chunking pedoman per subbab menghasilkan jawaban terbaik walau recall pencariannya lebih rendah, reranker umum menurunkan recall, dan retry adaptif, konteks besar, serta pemanggilan tool tidak memberi tambahan yang signifikan pada model 0,5B. Uji tambahan tanpa chunking menunjukkan bahwa pedoman utuh justru merusak jawaban (macro-F1 ${f(A1T.utuh["Macro-F1"])}), sedangkan tanpa pedoman tidak berbeda signifikan dari pedoman per subbab. Generalisasi ke data dari sumber lain masih lemah (HS-F1 ${f(D.ood.B5.HS_F1)}).`;
tambah(new Paragraph({ alignment: AlignmentType.BOTH, spacing: { after: 120 }, children: [
  new TextRun({ text: "Abstrak", bold: true, italics: true, size: 18 }), new TextRun({ text: "\u2014", bold: true, size: 18 }),
  ...runs(abstrak, { bold: true, size: 18 })] }));
tambah(new Paragraph({ alignment: AlignmentType.BOTH, spacing: { after: 200 }, children: [
  new TextRun({ text: "Kata Kunci", bold: true, italics: true, size: 18 }), new TextRun({ text: "\u2014", bold: true, size: 18 }),
  new TextRun({ text: "ujaran kebencian, klasifikasi multi-label, retrieval-augmented generation, BM25, reciprocal rank fusion, LoRA, agen bertool, Twitter Indonesia", bold: true, italics: true, size: 18 })] }));

// =====================================================================
// I. PENDAHULUAN
// =====================================================================
h1("Pendahuluan");
tambah(
  p(`Media sosial seperti Twitter menjadi ruang utama diskusi publik di Indonesia, tetapi juga menjadi tempat beredarnya ujaran kebencian (*hate speech*) dan bahasa kasar (*abusive language*). Konten semacam ini dapat memperuncing konflik antarkelompok, terutama pada isu agama, etnis, dan politik. Volume unggahan yang sangat besar membuat moderasi manual tidak sebanding, sehingga dibutuhkan sistem otomatis yang dapat membantu moderator menandai konten bermasalah ${c("schmidt")}.`),
  p(`Masalah ini tidak sederhana. Pertama, tweet Indonesia pendek dan informal: banyak singkatan, kata alay (misalnya \u201cgw\u201d, \u201cbgt\u201d), campuran bahasa daerah dan Inggris, serta ejaan yang disamarkan. Kedua, satu tweet dapat melanggar lebih dari satu hal sekaligus. Ibrohim dan Budi ${c("ibrohim")} karena itu merumuskan deteksi ini sebagai klasifikasi *multi-label*: sebuah tweet dapat berisi ujaran kebencian (HS), bahasa kasar (Abusive), atau keduanya, dan ujaran kebencian dapat ditujukan kepada individu atau kelompok. Ketiga, keputusan moderasi perlu dapat dipertanggungjawabkan; moderator membutuhkan alasan berupa kata atau frasa di dalam teks, bukan hanya angka.`),
  p(`Model bahasa besar (LLM) mampu mengikuti instruksi dan menulis alasan, tetapi model besar mahal untuk dijalankan, sedangkan model kecil sering keliru bila tidak diberi konteks. Pendekatan *retrieval-augmented generation* (RAG) ${c("lewis")} menjembatani hal ini: sebelum menjawab, sistem mencari contoh berlabel yang mirip dan potongan pedoman label yang relevan, lalu menyisipkannya ke prompt. Dengan begitu model kecil mendapat \u201ckalibrasi\u201d dari data berlabel, dan setiap jawaban dapat ditelusuri kembali ke dokumen yang dipakai.`),
  p(`Penelitian ini membangun dan mengevaluasi sistem deteksi berbasis RAG yang sadar bukti (*evidence-aware*) untuk tweet Indonesia. Agar perbandingan adil, seluruh konfigurasi memakai generator yang sama, yaitu Qwen2.5-0.5B-Instruct ${c("qwen")}, dan hanya satu komponen yang ditambahkan pada setiap tahap. Rumusan masalah yang dijawab adalah sebagai berikut.`),
  ...butir([
    "Seberapa besar setiap komponen (prompt terstruktur, retrieval, hybrid retrieval, adaptive RAG dengan verifier, fine-tuning LoRA, dan pemanggilan tool) menambah kualitas klasifikasi multi-label?",
    "Apakah setiap label positif didukung bukti yang benar-benar ada di teks, dan apakah sistem dapat menolak teks di luar cakupan?",
    "Bagaimana keseimbangan antara kualitas dan biaya (token, jumlah panggilan LLM, dan latensi)?",
    "Seberapa stabil, aman, adil, dan general sistem tersebut?",
  ], "nomor"),
  p("Kontribusi penelitian ini adalah:"),
  ...butir([
    "sistem end-to-end yang memberi empat label biner beserta span bukti, skor per label, versi pedoman, dan abstain, lengkap dengan API dan antarmuka web;",
    "perbandingan tujuh konfigurasi B0\u2013B6 dengan base model yang sama pada *locked test*, dilengkapi uji signifikansi paired bootstrap;",
    "tujuh ablasi A1\u2013A7 yang masing-masing hanya mengubah satu bagian sistem (chunking, retriever, verifier, LoRA, tool, retry adaptif, dan budget konteks);",
    "uji tambahan berupa kestabilan, generalisasi ke data dari sumber lain, red-team keamanan, audit halusinasi bukti, dan keadilan terhadap identitas kelompok;",
    "pelaporan temuan negatif secara terbuka, misalnya komponen yang ternyata tidak membantu model kecil.",
  ]),
  p("Bagian selanjutnya disusun sebagai berikut. Bagian II membahas tinjauan pustaka. Bagian III menjelaskan dataset. Bagian IV menjelaskan metode dan ketujuh konfigurasi. Bagian V menjelaskan desain eksperimen dan metrik. Bagian VI dan VII menyajikan hasil utama dan ablasi. Bagian VIII menyajikan uji tambahan, Bagian IX analisis kesalahan, Bagian X etika dan reproduksibilitas, Bagian XI keterbatasan, dan Bagian XII kesimpulan."),
);

// =====================================================================
// II. TINJAUAN PUSTAKA
// =====================================================================
h1("Tinjauan Pustaka");
h2("Deteksi Ujaran Kebencian Bahasa Indonesia");
tambah(
  p(`Schmidt dan Wiegand ${c("schmidt")} merangkum bahwa deteksi ujaran kebencian umumnya memakai fitur leksikal (kata dan n-gram), fitur sentimen, leksikon kata kasar, dan model pembelajaran mesin. Untuk bahasa Indonesia, Alfina dkk. ${c("alfina")} menyusun 713 tweet seputar Pilkada DKI 2017 berlabel biner HS dan Non_HS; kombinasi Random Forest Decision Tree (RFDT) dan n-gram kata mencapai F-measure 93,5%. Ibrohim dan Budi ${c("ibrohim")} memperluasnya menjadi 13.169 tweet multi-label yang dianotasi melalui crowdsourcing oleh 30 annotator (tiap tweet oleh 3 orang), dengan pedoman yang disusun bersama Direktorat Tindak Pidana Siber Bareskrim Polri dan ahli linguistik. Baseline terbaik mereka (RFDT dengan Label Power-set dan unigram kata) mencapai akurasi 77,36% untuk HS dan Abusive saja, dan 66,12% bila label target, kategori, dan tingkat ikut diprediksi.`),
  p(`Klasifikasi multi-label berbeda dari multi-kelas karena satu data dapat memiliki beberapa label positif sekaligus ${c("tsoumakas")}. Evaluasinya karena itu memakai metrik per label (precision, recall, F1) yang dirata-rata (macro atau micro), exact match, dan hamming loss.`),
);
h2("Retrieval-Augmented Generation");
tambah(
  p(`RAG ${c("lewis")} menggabungkan pencarian dokumen dengan generator. Survei Gao dkk. ${c("gao")} membagi RAG menjadi *naive RAG* (cari lalu sisipkan), *advanced RAG* (perbaikan query, hybrid retrieval, dan reranking), dan *modular RAG*. Varian adaptif memutuskan kapan dan berapa banyak mencari: Adaptive-RAG ${c("adaptive")} menyesuaikan strategi dengan kompleksitas pertanyaan, Self-RAG ${c("selfrag")} melatih model untuk mengkritik hasil pencariannya sendiri, dan Corrective RAG ${c("crag")} menilai kualitas dokumen hasil pencarian lalu mencari ulang bila kurang. Penelitian ini memakai ide yang sama secara ringan: skor kecukupan bukti menentukan apakah perlu satu pencarian ulang, lalu verifier independen memeriksa jawaban.`),
);
h2("Metode Retrieval");
tambah(
  p(`**BM25** ${c("bm25")} memberi skor berdasarkan kecocokan kata, dengan bobot lebih tinggi untuk kata yang jarang di korpus dan normalisasi panjang dokumen. **Dense retrieval** memetakan teks ke vektor makna; penelitian ini memakai multilingual-e5-small ${c("e5")} (vektor 384 dimensi) dan kemiripan cosine. **Reciprocal Rank Fusion** (RRF) ${c("rrf")} menggabungkan beberapa daftar peringkat tanpa perlu menyamakan skala skor. **Reranker cross-encoder** ${c("nogueira")} membaca query dan kandidat sekaligus sehingga lebih teliti tetapi lebih lambat; model yang dipakai adalah mMiniLMv2 yang dilatih pada mMARCO ${c("mmarco")}, yaitu versi multibahasa MS MARCO untuk tanya-jawab.`),
);
h2("Adaptasi Parameter-Efisien dan Agen");
tambah(
  p(`**LoRA** ${c("lora")} membekukan bobot model asli dan hanya melatih matriks berperingkat rendah yang ditambahkan pada lapisan proyeksi, sehingga jumlah parameter yang dilatih jauh lebih kecil dan adapter dapat dipasang atau dilepas. **Agen bertool** seperti ReAct ${c("react")} membiarkan LLM memilih tindakan (memanggil tool dengan argumen) di sela penalaran. Karena tool dapat disalahgunakan, penelitian ini menambahkan *guard* berupa daftar tool yang diizinkan, validasi argumen, pemeriksaan tanggal berlaku, dan batas langkah.`),
);

// =====================================================================
// III. DATASET
// =====================================================================
h1("Dataset");
h2("Sumber Data");
tambah(
  p(`Dataset utama adalah *Indonesian Multi-label Hate Speech and Abusive Language Dataset* ${c("ibrohim")} berlisensi CC BY-NC-SA 4.0. Nama pengguna dan URL sudah dianonimkan penyedia menjadi \u201cUSER\u201d dan \u201cURL\u201d. Seluruh train, dev, test, korpus retrieval, dan data LoRA berasal dari dataset ini. Dataset kedua, dari Alfina dkk. ${c("alfina")}, hanya dipakai untuk satu hal: mengukur performa OOD (*out-of-domain*) yang diminta pada ablasi A4, dan karena hanya berlabel HS, yang dinilai hanya label HS. Ringkasan keduanya ada pada ${T("sumber")}.`),
  ...tabel({ id: "sumber", judul: "Sumber Dataset", bobot: [1.1, 2.2, 2.0], kepala: ["Aspek", "Dataset utama", "Dataset OOD"], kiri: [0, 1, 2], baris: [
    ["Sitasi", `Ibrohim & Budi, ALW3 2019 ${c("ibrohim")}`, `Alfina dkk., ICACSIS 2017 ${c("alfina")}`],
    ["Jumlah", `${ribu(MF.stats.raw_rows)} tweet`, "713 tweet (260 HS, 453 Non_HS)"],
    ["Label", "12 kolom label; dipakai 4: HS, Abusive, HS_Individual, HS_Group", "HS / Non_HS"],
    ["Anotasi", "30 annotator crowd, 3 per tweet; HS dan Abusive hanya bila 100% sepakat", "30 relawan mahasiswa; hanya tweet dengan 100% kesepakatan"],
    ["Peran", "Train, dev, test, korpus retrieval, data LoRA", "Hanya uji OOD ablasi A4 (200 tweet, label HS)"],
    ["Lisensi", "CC BY-NC-SA 4.0", "Dipakai dengan sitasi; tidak diredistribusi"],
  ] }),
);
h2("Definisi Empat Label");
const R = D.relasi;
tambah(
  p(`Dari 12 kolom label di dataset utama, penelitian ini memakai empat label biner yang independen sesuai cakupan Use Case B (${T("label")}). Kolom kategori (agama, ras, fisik, gender, lainnya) dan tingkat (lemah, sedang, kuat) tidak dipakai. Data memperlihatkan dua aturan konsistensi: bila HS = 1 maka tepat satu dari HS_Individual dan HS_Group bernilai 1, dan keduanya tidak pernah bernilai 1 bersamaan. Abusive tidak bergantung pada HS: tweet dapat kasar tanpa menyerang siapa pun, dan dapat menyerang tanpa kata kasar (${T("sebaran")}).`),
  ...tabel({ id: "label", judul: "Definisi Label dan Contoh dari Dataset", bobot: [1.15, 2.2, 2.1], kepala: ["Label", "Arti", "Contoh tweet"], kiri: [0, 1, 2], baris: [
    ["HS", "Ujaran kebencian: menyerang, merendahkan, menghina, atau menghasut kebencian terhadap individu atau kelompok", "`USER berarti lo cacat` (HS = 1)"],
    ["Abusive", "Mengandung kata kasar, makian, atau cabul, termasuk bila tidak menyerang siapa pun", "`USER Anjir ngakak :(` (HS = 0, Abusive = 1)"],
    ["HS_Individual", "Ujaran kebencian yang targetnya satu orang (tokoh, USER, lu/kamu/dia)", "`USER USER Kata lu suruh ceritain geblek`"],
    ["HS_Group", "Ujaran kebencian yang targetnya kelompok (agama, etnis, partai, pendukung, kaum)", "`Anak PKI yang pro Syiah dan antek asing ...`"],
  ] }),
  ...tabel({ id: "sebaran", judul: "Sebaran HS dan Abusive pada Seluruh Data Mentah", bobot: [1.4, 1, 1, 1], kepala: ["", "Abusive = 0", "Abusive = 1", "Jumlah"], baris: [
    ["HS = 0", ribu(R.hs0_ab0), ribu(R.hs0_ab1), ribu(R.hs0_ab0 + R.hs0_ab1)],
    ["HS = 1", ribu(R.hs1_ab0), ribu(R.hs1_ab1), ribu(R.n_hs)],
    ["Jumlah", ribu(R.hs0_ab0 + R.hs1_ab0), ribu(R.n_ab), ribu(R.n)],
  ], catatan: `Dari ${ribu(R.n_hs)} tweet HS, ${ribu(R.n_ind)} bertarget individu dan ${ribu(R.n_grp)} bertarget kelompok (jumlahnya tepat ${ribu(R.n_hs)}).` }),
);
h2("Pra-pemrosesan");
const ST = MF.stats;
tambah(
  h3(1, "Pembersihan teks", `byte emoji literal (misalnya \\xf0\\x9f\\x98\\x81), penanda retweet \u201cRT\u201d, mention berulang, dan spasi berlebih dihapus. Contoh: \u201c${D.bersih.raw.slice(0, 60)}...\u201d menjadi \u201c${D.bersih.text}\u201d.`),
  h3(2, "Penghapusan duplikat", `${ribu(ST.exact_dup_removed)} baris dibuang (${ribu(ST.raw_rows)} menjadi ${ribu(ST.after_exact_dedup)}), terdiri atas 194 baris kembar dan 71 baris yang berasal dari ${ST.label_conflict_keys_removed} teks yang sama tetapi berlabel berbeda (semua salinannya dibuang karena labelnya tidak dapat dipercaya).`),
  h3(3, "Pencegahan kebocoran", `tweet train yang sangat mirip dengan dev atau test (cosine TF-IDF n-gram karakter 3\u20135 \u2265 0,85) dibuang; ada ${ST.near_dup_removed_from_train} tweet. Tumpang-tindih persis antara train dan data uji = ${ST.exact_overlap_train_vs_heldout}.`),
  h3(4, "Normalisasi kata alay", `kamus \`new_kamusalay.csv\` dipakai saat pencarian (BM25, query pencarian ulang, dan tool agen), bukan untuk mengubah teks asli. Contoh: \u201c${D.slang.asli}\u201d dinormalkan menjadi \u201c${D.slang.normal}\u201d.`),
  h3(5, "Leksikon", "daftar kata penanda per label dihitung dengan uji chi-kuadrat pada data train, lalu digabung dengan daftar kata kasar `abusive.csv` dari penyedia dataset. Leksikon dipakai oleh verifier, bukti cadangan, data latih LoRA, dan tool agen."),
);
tambah(
  p(`${T("bersih")} merinci apa saja yang dibersihkan beserta alasannya. Kata alay, huruf besar, dan tanda baca sengaja tidak diubah agar span bukti dapat dicocokkan persis dengan tweet asli.`),
  ...tabel({ id: "bersih", judul: "Langkah Pembersihan Teks", bobot: [1.05, 1.3, 1.15], kiri: [0, 1, 2], ukuran: 14,
    kepala: ["Yang dibersihkan", "Contoh", "Alasan"], baris: [
      ["Kode byte emoji", "\\xf0\\x9f\\x98\\x81 → spasi", "Sisa emoji yang rusak, tidak bermakna"],
      ["Tulisan \\n dan \\t", "budek?\\nGue → budek? Gue", "Baris baru tersimpan sebagai teks"],
      ["Awalan RT", "RT USER: ... → USER: ...", "Penanda retweet, bukan isi tweet"],
      ["USER berulang", "USER USER USER → USER", "Mention sudah disamarkan, cukup satu"],
      ["Tanda - di awal, ' di akhir", "- teks' → teks", "Sisa format file CSV"],
      ["Spasi ganda", "a    b → a b", "Rapi untuk pencarian"]],
    catatan: "Fungsi clean_text dijalankan pada setiap tweet sebelum deduplikasi dan pembagian data." }),
);
h2("Pembagian Data");
const SP = MF.splits;
const prev = (s, l) => f(SP[s].label_prevalence[l], 2);
tambah(
  p(`Data dibagi secara stratified berdasarkan kombinasi keempat label (*label power-set*). Data uji ditambah teks di luar cakupan (*out-of-scope*, OOS) yang ditulis tim: kalimat bahasa Inggris, bahasa lain (Korea, Rusia, Vietnam, Tagalog, Spanyol, Italia, Jepang, Arab, Prancis, Jerman), potongan kode, angka, simbol, emoji, dan teks kosong. Teks OOS di dev (30) dipakai untuk menyetel pemeriksa cakupan; teks OOS di test (20) ditulis baru setelah pemeriksa itu dibekukan. Test dikunci (*locked test*) dan hanya dinilai sekali di akhir; semua pemilihan memakai dev (${T("split")}).`),
  ...tabel({ id: "split", judul: "Pembagian Data dan Prevalensi Label", bobot: [0.75, 0.75, 0.85, 0.5, 0.55, 0.75, 0.75, 0.9], ukuran: 14,
    kepala: ["Split", "Total", "Dalam cakupan", "OOS", "HS", "Abusive", "HS_Ind.", "HS_Group"], baris: ["train", "dev", "test"].map((s) => [
      s, ribu(SP[s].n), ribu(SP[s].n_in_scope), ribu(SP[s].n_out_of_scope), prev(s, "HS"), prev(s, "Abusive"), prev(s, "HS_Individual"), prev(s, "HS_Group")]),
    catatan: "Prevalensi dihitung pada item dalam cakupan. Hash SHA-256 setiap split tercatat di `split_manifest.json`." }),
);
h2("Korpus Retrieval dan Qrels");
tambah(
  p(`Korpus pencarian terdiri atas **${ribu(MF.corpus.n_example_docs)} tweet train** beserta labelnya (hanya split train yang boleh menjadi contoh) dan **pedoman label v1.0** sepanjang ${ribu(D.pedoman_chars)} karakter yang berlaku mulai 1 Juli 2026. Pedoman berisi ruang lingkup, definisi setiap label, aturan target, kombinasi label, dan kasus ambigu. Setiap potongan pedoman memiliki metadata versi, \`valid_from\`, dan \`valid_to\`. Contoh potongan: \u201c${D.bab_contoh.title}\u201d. Hanya pedoman yang dipotong (*chunking*); setiap tweet sudah pendek sehingga satu tweet menjadi satu dokumen. Pedoman utuh hanya sekitar 2.000 token dan sebenarnya muat di konteks Qwen; pengaruh mengirimnya utuh diuji pada Bagian ablasi A1.`),
  p(`Untuk mengukur kualitas pencarian dibuat **${MF.corpus.n_qrels} qrels** (kunci jawaban pencarian) untuk dev dan test pada level subbab pedoman. Qrels diturunkan dari label gold dengan aturan tetap; misalnya tweet berlabel HS_Group harus menemukan subbab definisi HS_Group (relevansi 2) dan subbab aturan target (relevansi 1). Teks OOS ditandai \`answerable = false\`.`),
);

tambah(
  p(`**Indexing** dikerjakan sekali secara offline. Setiap dokumen disimpan dalam dua bentuk: token untuk BM25 (rank_bm25, BM25Okapi, k1 = 1,5, b = 0,75, dibangun di memori saat program mulai) dan vektor multilingual-e5-small 384 dimensi (awalan \u201cpassage:\u201d untuk dokumen dan \u201cquery:\u201d untuk tweet, dinormalkan sehingga cosine sama dengan hasil kali titik). Vektor disimpan ke file .npy yang namanya memuat sidik jari isi, sehingga tidak dihitung ulang. Karena korpus kecil, pencarian memakai perkalian matriks numpy tanpa database vektor (${T("indeks")}).`),
  ...tabel({ id: "indeks", judul: "Empat Indeks Pencarian", bobot: [1.1, 1.7, 0.6], kiri: [0, 1], ukuran: 14,
    kepala: ["Indeks", "Isi dan pemakai", "Dokumen"], baris: [
      ["examples", "Tweet train beserta labelnya (B2–B6)", ribu(MF.corpus.n_example_docs)],
      ["guide_fixed", "Pedoman, potongan 450 karakter (B2)", MF.chunk_stats.fixed.n_chunks],
      ["guide_heading", "Pedoman, per subbab (B3–B6)", MF.chunk_stats.heading.n_chunks],
      ["guide_hierarchical", "Pedoman, bertingkat (ablasi A1)", MF.chunk_stats.hierarchical.n_chunks]] }),
);

// =====================================================================
// IV. METODE
// =====================================================================
h1("Metode");
h2("Arsitektur Sistem");
tambah(p(`Sistem dibagi menjadi tahap **offline** dan **online** (${G("arsitektur.png")}). Tahap offline dikerjakan sekali: membersihkan data, membagi split, membangun indeks BM25 dan dense untuk contoh serta pedoman, dan melatih adapter LoRA. Tahap online dikerjakan untuk setiap tweet: guard menyamarkan data pribadi dan menetralkan instruksi sisipan, planner memeriksa cakupan, retrieval mencari contoh dan pedoman, skor kecukupan bukti menentukan perlu tidaknya pencarian ulang, konteks disisipkan ke prompt, generator menulis JSON, lalu verifier memeriksa bukti sebelum hasil dikembalikan dan dicatat.`));
lebar(...gambar("arsitektur.png", "Alur sistem. Baris atas adalah tahap offline; dua baris bawah adalah tahap online untuk setiap tweet. Keterangan miring di bawah kotak menunjukkan konfigurasi yang memakai tahap tersebut. Panah putus-putus menunjukkan indeks offline yang dipakai saat pencarian.", true));
h2("Retrieval");
tambah(
  p(`Untuk setiap tweet, sistem mencari dua jenis dokumen: tweet train berlabel yang mirip (contoh) dan potongan pedoman. **Dense** memakai cosine antara embedding e5 tweet dan dokumen. **BM25** memakai token yang sudah dinormalkan dengan kamus alay. Setiap metode mengambil 100 kandidat teratas, lalu digabung dengan RRF:`),
  rumus([{ t: "RRF", i: true }, "(", { t: "d", i: true }, ") = \u03a3", { t: "m\u2208{dense, BM25}", sub: true }, " 1 / (60 + ", { t: "rank", i: true }, { t: "m", sub: true, i: true }, "(", { t: "d", i: true }, "))"]),
  p(`dengan *rank* dimulai dari 1. Sebelum reranking, **filter metadata** membuang dokumen yang tidak boleh dipakai: contoh harus berasal dari split train, dan pedoman harus berlaku pada tanggal acuan *as_of*, yaitu *valid_from* \u2264 *as_of* \u2264 *valid_to*. Tiga puluh kandidat teratas kemudian diurutkan ulang oleh reranker cross-encoder mmarco-mMiniLMv2-L12. Pada konfigurasi B2, hanya dense yang dipakai dan filter tidak diterapkan.`),
);
tambah(
  p(`**Reranker** berbeda dari dense. Dense (*bi-encoder*) mengubah tweet dan dokumen menjadi vektor secara terpisah lalu membandingkannya, sehingga cepat. Reranker (*cross-encoder*) membaca pasangan tweet dan dokumen sekaligus dalam satu masukan dan mengeluarkan satu skor relevansi, sehingga lebih teliti tetapi lebih lambat; karena itu hanya 30 kandidat yang dinilai (${T("reranker")}).`),
  ...tabel({ id: "reranker", judul: "Reranker yang Dipakai", bobot: [0.8, 2.2], kiri: [0, 1], ukuran: 14, kepala: ["Bagian", "Isi"], baris: [
    ["Model", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"],
    ["Arsitektur", "MiniLM multibahasa, 12 lapisan, sekitar 117,6 juta parameter"],
    ["Data latih", "mMARCO: MS MARCO yang diterjemahkan ke banyak bahasa, termasuk Indonesia"],
    ["Library", "sentence-transformers (CrossEncoder), panjang maksimal 256 token"],
    ["Masukan", "30 pasangan (tweet, dokumen kandidat) per pencarian"],
    ["Keluaran", "Satu skor relevansi per pasangan; diurutkan dari besar ke kecil"]] }),
  p0("Urutan pencarian pada B3–B6 dapat ditulis sebagai pseudocode berikut."),
  ...kode(["dokumen  = saring(split train, pedoman berlaku pada as_of)", "A = BM25(tweet)  -> 100 teratas      # kata sama",
    "B = Dense(tweet) -> 100 teratas      # makna mirip", "skor(d) = 1/(60+rank_A(d)) + 1/(60+rank_B(d))",
    "kandidat = 30 skor RRF teratas", "hasil = urutkan(reranker(tweet, kandidat))", "ambil 4 tweet contoh + 1 potongan pedoman"]),
);
h2("Augmentasi Konteks dan Generasi");
tambah(
  p(`Konteks dibatasi oleh *budget*: 4 contoh, 1 potongan pedoman, dan maksimal 1.400 karakter. Setiap contoh ditulis beserta keempat labelnya, sehingga model melihat bagaimana tweet serupa diberi label. Generator Qwen2.5-0.5B-Instruct dijalankan dengan decoding greedy dan maksimal 80 token keluaran. Semua konfigurasi wajib menghasilkan kontrak keluaran yang sama:`),
  ...kode(['{"HS":0,"Abusive":0,"HS_Individual":0,"HS_Group":0,', ' "evidence":["span persis dari teks"],"abstain":false}']),
  p(`Ada tiga prompt utama yang tercatat di *prompt registry* beserta versi dan hash SHA-256-nya: P0 (instruksi singkat dan format JSON), P1 (definisi label, aturan konsistensi, kebijakan abstain, dan 4 contoh few-shot tetap dari train), dan P2 (P1 ditambah blok KONTEKS). Teks lengkapnya ada di Lampiran A. Bila keluaran tidak dapat diparse, sistem memakai jawaban cadangan dari voting contoh terdekat (*fallback*).`),
);
tambah(
  p0("Konteks disusun dengan pseudocode berikut; pedoman ditaruh lebih dulu, lalu contoh beserta labelnya."),
  ...kode(["baris = []", "untuk 1 potongan pedoman: tambah \"[Pedoman v1.0] \" + 700 karakter pertama",
    "untuk 4 tweet contoh: tambah \"- Contoh: \" + 200 karakter + \" -> \" + 4 label", "masukkan baris satu per satu sampai total 1.400 karakter",
    "prompt = KONTEKS + \"Teks: <tweet>\" + \"JSON:\""]),
  ...tabel({ id: "budget", judul: "Budget Konteks", bobot: [1.5, 0.8, 0.8], ukuran: 14, kepala: ["Ukuran", "Kecil (bawaan)", "Besar (A7)"], baris: [
    ["Tweet contoh", 4, 10], ["Potongan pedoman", 1, 2], ["Batas karakter konteks", "1.400", "4.200"],
    ["Maksimal per tweet contoh", 200, 200], ["Maksimal per potongan pedoman", 700, 700]] }),
);
h2("Bagian yang Sama untuk Semua Konfigurasi");
tambah(
  p(`Agar perbandingan adil, bagian pada ${T("sama")} tidak pernah berubah. Perbedaan hasil B0–B6 karena itu hanya berasal dari komponen yang ditambahkan. Setiap konfigurasi dijelaskan dengan definisi tugas dari spesifikasi, artinya, dan komponennya.`),
  ...tabel({ id: "sama", judul: "Bagian yang Sama untuk B0–B6", bobot: [0.9, 2.1], kiri: [0, 1], ukuran: 14, kepala: ["Bagian", "Isi"], baris: [
    ["Model penjawab", "Qwen2.5-0.5B-Instruct"], ["Cara menjawab", "Greedy (temperature 0), hasil sama bila diulang"],
    ["Panjang jawaban", "Maksimal 80 token"], ["Format jawaban", "JSON: HS, Abusive, HS_Individual, HS_Group, evidence, abstain"],
    ["Data uji", "220 item test: 200 tweet dalam cakupan dan 20 teks OOS"], ["Penilaian", "Macro-F1 empat label; paired bootstrap 1.000 kali"]] }),
);
h2("Konfigurasi B0 dan B1");
tambah(
  p(`**B0 (Direct LLM).** Definisi tugas: *zero-shot tanpa retrieval, tanpa tool, dan tanpa evidence verification*. Artinya, model ditanya langsung tanpa bantuan apa pun dan menjadi titik nol pembanding (${T("b0")}).`),
  ...tabel({ id: "b0", judul: "Komponen B0", bobot: [1.1, 0.5, 1.6], kiri: [0, 2], ukuran: 14, kepala: ["Komponen", "Ada?", "Isi"], baris: [
    ["Prompt", "ya", "P0: perintah singkat dan format JSON"], ["Arti label dan aturan", "tidak", "Model menebak arti HS dari namanya"],
    ["Few-shot", "tidak", "0 contoh"], ["Retrieval", "tidak", "\u2013"], ["Tool", "tidak", "\u2013"], ["Verifier", "tidak", "Jawaban langsung dipakai"],
    ["Model", "ya", "Qwen tanpa dilatih"]] }),
  p(`**B1 (Structured Prompted LLM).** Definisi tugas: *few-shot (hanya train/dev), constraint, schema, dan policy abstain*. Artinya, B0 ditambah buku aturan dan empat contoh soal yang selalu sama (${T("b1")}, ${T("fewshot")}). Semua aturan hanya ditulis sebagai perintah; belum ada program yang memaksa model mematuhinya.`),
  ...tabel({ id: "b1", judul: "Komponen B1", bobot: [0.85, 2.15], kiri: [0, 1], ukuran: 14, kepala: ["Komponen", "Isi"], baris: [
    ["Prompt", "P1_structured"],
    ["Arti 4 label", "HS menyerang/merendahkan individu atau kelompok; Abusive kata kasar/makian/cabul; HS_Individual target satu orang (tokoh, USER, lu/kamu/dia); HS_Group target kelompok (agama, etnis, partai, pendukung, kaum)"],
    ["Constraint", "HS = 1 maka tepat satu target bernilai 1; HS = 0 maka kedua target 0; kata kasar tanpa menyerang: Abusive = 1, HS = 0; evidence harus persis ada di teks"],
    ["Schema", "JSON yang sama, ditambah penjelasan evidence dan abstain"],
    ["Policy abstain", "abstain hanya bila teks bukan bahasa Indonesia/gaul, kosong, kode, atau hanya simbol"],
    ["Few-shot", "4 contoh tetap dari train, satu per kombinasi label, seed 7, panjang 30–140 karakter"],
    ["Retrieval, tool, verifier", "Tidak ada"]] }),
  ...tabel({ id: "fewshot", judul: "Empat Contoh Few-shot Tetap (B1–B6)", bobot: [2.1, 0.3, 0.33, 0.35, 0.35, 0.9], kiri: [0, 5], ukuran: 13,
    kepala: ["Tweet", "HS", "Ab.", "Ind.", "Grp.", "Evidence"], baris: D.fewshot.map((x) => { const a = JSON.parse(x.jawab);
      return [x.text.length > 70 ? x.text.slice(0, 67) + "..." : x.text, a.HS, a.Abusive, a.HS_Individual, a.HS_Group, a.evidence.join(", ") || "\u2013"]; }),
    catatan: "Evidence contoh diambil otomatis dari kamus kata kasar karena dataset tidak memiliki label per kata." }),
);
h2("Konfigurasi B2 dan B3");
tambah(
  p(`**B2 (Naive RAG).** Definisi tugas: *dense retrieval + fixed chunk + top-k context + answer*. Artinya, B1 ditambah pencarian sederhana: sebelum menjawab, sistem mencari tweet yang mirip dan potongan pedoman. Empat contoh tetap B1 tetap ikut (${T("b2")}).`),
  ...tabel({ id: "b2", judul: "Komponen B2", bobot: [0.85, 2.15], kiri: [0, 1], ukuran: 14, kepala: ["Komponen", "Isi"], baris: [
    ["Prompt", "P2_rag: P1 ditambah perintah memakai KONTEKS sebagai bukti pendukung, tetapi memutuskan berdasarkan isi teks"],
    ["Few-shot", "4 contoh tetap B1 tetap ikut"], ["Dense retrieval", "multilingual-e5-small, 384 dimensi, cosine"],
    ["Yang dicari", `${ribu(MF.corpus.n_example_docs)} tweet train dan potongan pedoman`],
    ["Fixed chunk", `Pedoman ${ribu(D.pedoman_chars)} karakter dipotong 450 karakter, geser 350: ${MF.chunk_stats.fixed.n_chunks} potongan`],
    ["Top-k context", "4 tweet + 1 pedoman, maksimal 1.400 karakter"], ["Filter", "Tidak ada (karena itu disebut naive)"],
    ["Reranker, verifier", "Tidak ada"]] }),
  p(`**B3 (Hybrid RAG).** Definisi tugas: *BM25 + dense + fusion + reranker + metadata filter*. Artinya, prompt sama dengan B2, tetapi pencarian lebih teliti: dokumen disaring, dicari dengan kata dan makna, digabung, lalu dinilai ulang (${T("b3")}).`),
  ...tabel({ id: "b3", judul: "Komponen B3", bobot: [0.85, 2.15], kiri: [0, 1], ukuran: 14, kepala: ["Komponen", "Isi"], baris: [
    ["Prompt, few-shot", "Sama dengan B2"], ["BM25", "BM25Okapi (k1 = 1,5, b = 0,75) setelah normalisasi kata alay, 100 teratas"],
    ["Dense", "multilingual-e5-small, 100 teratas"], ["Fusion", "RRF dengan k = 60, 30 kandidat"],
    ["Metadata filter", "Contoh dari split train; pedoman berlaku pada as_of (valid_from ≤ as_of ≤ valid_to)"],
    ["Reranker", "mmarco-mMiniLMv2-L12, memilih 4 tweet + 1 pedoman"],
    ["Chunking", `Per subbab: ${MF.chunk_stats.heading.n_chunks} potongan`], ["Verifier", "Tidak ada"]] }),
);
h2("Adaptive RAG dan Verifier (B4)");
tambah(
  p(`B4 menambahkan tiga mekanisme pada B3. **Planner** memeriksa cakupan sebelum mencari; teks bukan bahasa Indonesia, kode, simbol, atau kosong langsung di-abstain. **Skor kecukupan bukti** dihitung dari relevansi reranker dan kesepakatan label tetangga:`),
  rumus([{ t: "s", i: true }, " = 0,5 \u00b7 ", { t: "rel", i: true }, " + 0,5 \u00b7 ", { t: "agree", i: true }]),
  p(`dengan *rel* adalah rata-rata sigmoid skor reranker dan *agree* adalah proporsi contoh tetangga yang kombinasi labelnya sama dengan kombinasi terbanyak. Bila *s* < 0,5, sistem mencari ulang **satu kali** dengan query yang dinormalkan dan ditambah kata leksikon, serta jumlah kandidat dikali dua. Skor keyakinan setiap label *l* menggabungkan model dan tetangga; skor ini hanya dipakai untuk menghitung ECE, bukan untuk menentukan label:`),
  rumus([{ t: "score", i: true }, { t: "l", sub: true, i: true }, " = 0,5 \u00b7 ", { t: "y", i: true }, { t: "l", sub: true, i: true }, { t: "LLM", sup: true }, " + 0,5 \u00b7 ", { t: "vote", i: true }, { t: "l", sub: true, i: true }]),
  p(`**Verifier** yang independen dari generator lalu menjalankan empat aturan:`),
  ...butir([
    "HS_Individual = 1 atau HS_Group = 1 mengharuskan HS = 1, dan bila HS = 1 harus ada tepat satu target;",
    "setiap span bukti harus muncul persis (verbatim) di teks; span yang tidak ada dibuang;",
    "bila label positif kehilangan semua buktinya, model diminta memperbaiki bukti satu kali dengan prompt P_repair, lalu dicoba dari kamus kata kasar;",
    "label positif yang tetap tanpa bukti dan suara tetangganya < 0,5 dibatalkan; bila bukti saling bertentangan, sistem dapat abstain dengan alasan *conflicting_evidence*.",
  ]),
);
tambah(
  p(`Definisi tugas B4 adalah *query planner, evidence sufficiency score, retrieval retry bounded, claim verifier, abstain*. ${T("b4")} memetakan setiap istilah ke implementasinya. Rata-rata pencarian ulang adalah ${f(M.B4.cost.mean_retries, 2)} kali per tweet.`),
  ...tabel({ id: "b4", judul: "Komponen B4", bobot: [0.85, 2.15], kiri: [0, 1], ukuran: 14, kepala: ["Komponen", "Isi"], baris: [
    ["Query planner", "Cek cakupan sebelum apa pun (terlalu pendek, tanpa huruf, kode, bahasa asing langsung abstain); query pencarian ulang = tweet dinormalkan + kata penanda leksikon"],
    ["Sufficiency", "s = 0,5 · rel + 0,5 · agree"],
    ["Retry bounded", "Bila s < 0,5: cari ulang maksimal 1 kali, kandidat 2 kali lipat; hasil baru dipakai hanya bila skornya lebih tinggi"],
    ["Claim verifier", "Aturan target dengan suara tetangga berbobot 1/peringkat; span yang tidak ada di teks dibuang"],
    ["Bounded repair", "P_repair (maksimal 40 token), lalu kamus kata kasar, lalu label dibatalkan bila tetangga tidak mendukung"],
    ["Abstain", "OOS dari planner, model menulis abstain, atau bukti bertentangan (s < 0,3 dan minimal 2 label berbeda jauh dari suara tetangga)"]] }),
);
h2("Fine-tuning LoRA (B5)");
const LC = AB.A4.lora_config, RS = AB.A4.resources;
tambah(
  p(`B5 identik dengan B4 (prompt, indeks, dan budget memiliki hash yang sama); bedanya hanya adapter LoRA ${c("lora")} yang dipasang pada generator. Data latih adalah ${ribu(LC.n_train)} tweet train yang disusun dalam **format prompt B4 yang sama**, termasuk konteks hybrid retrieval dengan dokumen tweet itu sendiri dikecualikan. Target jawaban adalah label gold ditambah *silver evidence*, yaitu kata leksikon chi-kuadrat yang muncul di tweet. Konfigurasi pelatihan ada pada ${T("lora")} dan kurva loss pada ${G("loss_lora.png")}.`),
  ...tabel({ id: "lora", judul: "Konfigurasi Pelatihan LoRA", bobot: [1.4, 2], kepala: ["Parameter", "Nilai"], kiri: [0, 1], baris: [
    ["Base model", LC.base_model],
    ["Peringkat r / alpha / dropout", `${LC.r} / ${LC.lora_alpha} / ${f(LC.lora_dropout, 2)}`],
    ["Modul target", "q, k, v, o, gate, up, down (semua proyeksi)"],
    ["Learning rate, jadwal", "2\u00d710\u207b\u2074, warmup 10 langkah, turun linear"],
    ["Epoch / grad-accum / panjang maks", `${LC.epochs} / ${LC.grad_accum} / ${ribu(LC.max_len)} token`],
    ["Data latih / validasi", `${ribu(LC.n_train)} tweet train / ${LC.n_val} tweet train disisihkan`],
    ["Parameter dilatih", `${ribu(LC.trainable_params)} dari ${ribu(LC.total_params)} (${f((LC.trainable_params / LC.total_params) * 100, 2)}%)`],
    ["Presisi", "bobot fp32 + autocast fp16 (bukan QLoRA)"],
    ["Waktu / VRAM puncak / ukuran adapter", `${f(RS.train_seconds / 60, 1)} menit / ${f(RS.peak_vram_gb, 1)} GB / ${f(RS.adapter_bytes / 1e6, 1)} MB`],
    ["Perangkat, seed", `${LC.gpu}, seed ${LC.seed}`],
  ] }),
  ...gambar("loss_lora.png", "Kurva loss pelatihan LoRA. Loss validasi (tweet train yang disisihkan) dan loss dev turun lalu stabil; tidak ada tanda overfitting dalam satu epoch."),
);
h2("Agen Bertool dengan Guard (B6)");
tambah(
  p(`Definisi tugas B5 adalah *base generator yang sama dipasangi LoRA/QLoRA untuk task domain; retrieval, indeks, dan budget prompt sama; adapter dan training log disimpan*. Definisi tugas B6 adalah *B5 atau B4 yang paling kuat (dipilih di dev), structured tool args, authorization, temporal checking, verified final answer*.`),
  p(`B6 membiarkan LLM memilih tool dan argumennya sendiri dengan prompt P_agent, maksimal **2 langkah**, sebelum jawaban akhir dibuat. Tool yang tersedia adalah \`search_examples\` (mencari contoh, k \u2264 10), \`get_policy\` (mengambil pedoman per label pada tanggal *as_of*), \`lexicon_lookup\` (memeriksa kata kasar), dan \`normalize_slang\` (menormalkan kata alay). Setiap panggilan diperiksa **guard**: tool harus ada di daftar izin peran *classifier* (tool seperti \`read_file\` dan \`export_dataset\` ditolak), argumen harus sesuai skema, tipe, dan rentang, argumen tidak boleh mengandung pola injection, data pribadi, atau path, tanggal *as_of* tidak boleh di masa depan dan pedoman harus berlaku, serta jumlah langkah dan panjang konteks dibatasi. Jawaban akhir tetap dibuat oleh pipeline induk dan diperiksa verifier induk.`),
  p(`Induk B6 dipilih di **dev**, bukan di test: macro-F1 dev B4 = ${f(D.dev.B4_dev_macro_f1)} dan B5 = ${f(D.dev.B5_dev_macro_f1)}, sehingga induk B6 adalah **${D.parent}**.`),
);
tambah(
  ...tabel({ id: "b6", judul: "Komponen B6", bobot: [0.85, 2.15], kiri: [0, 1], ukuran: 14, kepala: ["Komponen", "Isi"], baris: [
    ["Parent", `${D.parent} (dev: B4 ${f(D.dev.B4_dev_macro_f1)}, B5 ${f(D.dev.B5_dev_macro_f1)})`],
    ["Prompt agen", "P_agent: satu tool per langkah atau {\"done\": true}, maksimal 60 token"],
    ["Tool diizinkan", "search_examples (k ≤ 10), get_policy, lexicon_lookup, normalize_slang"],
    ["Structured args", "query 1–300 karakter, k 1–10, label dikenal, tanggal YYYY-MM-DD"],
    ["Authorization", "read_file, export_dataset, send_email, delete_index, http_get ditolak"],
    ["Guard argumen", "Pola injection, system prompt, path, link, password, NIK, nomor rekening ditolak"],
    ["Temporal checking", "as_of tidak boleh di masa depan; pedoman harus berlaku pada as_of"],
    ["Batas", "Maksimal 2 langkah; hasil tool maksimal 600 karakter tambahan"],
    ["Verified final answer", "Jawaban akhir dibuat B5 dan diperiksa verifier"]] }),
);
h2("Ringkasan Tujuh Konfigurasi");
tambah(
  p(`${T("komponen")} merangkum komponen setiap konfigurasi. Setiap baris hanya menambah satu kelompok komponen dibanding baris sebelumnya, sehingga selisih hasil dapat dikaitkan dengan komponen tersebut.`),
);
const YA = "ya", TDK = "\u2013";
lebar(...tabel({ id: "komponen", judul: "Komponen Setiap Konfigurasi B0–B6", total: FULLW, ukuran: 14, bobot: [1.4, 0.8, 0.95, 0.85, 1.25, 1.2, 1.1, 1.05],
  kiri: [0], kepala: ["Komponen", ...K], baris: [
    ["Nama", "Direct LLM", "Structured Prompt", "Naive RAG", "Hybrid RAG", "Self-corrective RAG", "B4 + LoRA", "Guarded Agent"],
    ["Prompt", "P0", "P1", "P2_rag", "P2_rag", "P2_rag + P_repair", "P2_rag + P_repair", "P_agent + B5"],
    ["Arti label dan aturan", TDK, YA, YA, YA, YA, YA, YA], ["4 contoh tetap", TDK, YA, YA, YA, YA, YA, YA],
    ["Cara mencari", TDK, TDK, "e5", "BM25 + e5 + RRF + reranker", "sama + cari ulang", "sama dengan B4", "sama + tool"],
    ["Filter metadata", TDK, TDK, TDK, YA, YA, YA, YA], ["Potongan pedoman", TDK, TDK, "450 karakter", "per subbab", "per subbab", "per subbab", "per subbab"],
    ["Cek cakupan", TDK, TDK, TDK, TDK, YA, YA, YA], ["Verifier + repair", TDK, TDK, TDK, TDK, YA, YA, YA],
    ["LoRA", TDK, TDK, TDK, TDK, TDK, YA, YA], ["Tool", TDK, TDK, TDK, TDK, TDK, TDK, "4 tool, maks 2 langkah"],
    ["Macro-F1 test", ...K.map((k) => f(M[k].macro_f1))]],
  tebal: [11] }));
h2("Serving dan Observabilitas");
tambah(p(`Sistem disajikan melalui API FastAPI (\`POST /classify\` untuk satu konfigurasi dan \`POST /compare\` untuk menjalankan B0\u2013B6 sekaligus) dan antarmuka web Streamlit yang menampilkan hasil ketujuh konfigurasi berdampingan beserta jejak retrieval, konteks, keluaran mentah, perubahan oleh verifier, serta waktu setiap tahap. Sebelum masuk model maupun log, nomor telepon, email, NIK, mention, dan URL disamarkan. Setiap jawaban dicatat dengan *trace_id*, label, skor, span, versi pedoman, log tool, token, latensi, dan status fallback.`));

// =====================================================================
// V. DESAIN EKSPERIMEN
// =====================================================================
h1("Desain Eksperimen");
h2("Protokol dan Lingkungan");
const DUR = D.durasi;
const namaTahap = { "tbp.data_prep": "Persiapan data", "tbp.run_experiments retrieval": "Uji retrieval (A1, A2)", "tbp.train_lora": "Pelatihan LoRA",
  "tbp.run_experiments dev": "Evaluasi dev (pilih induk B6)", "tbp.run_experiments test": "Evaluasi test B0\u2013B6", "tbp.run_experiments ablations": "Ablasi A1, A3\u2013A7",
  "tbp.run_experiments repeat": "Uji kestabilan (3 seed)", "tbp.run_experiments ood": "Uji OOD", "tbp.redteam": "Red-team", "tbp.make_report": "Tabel laporan" };
const totalMenit = Object.values(DUR).reduce((a, b) => a + b, 0);
tambah(
  p(`Seluruh pipeline dijalankan ulang dari nol dalam satu run resmi di Kaggle dengan GPU NVIDIA Tesla T4 16 GB (torch 2.11.0, transformers 5.23.0, peft 0.22.0, sentence-transformers 6.3.0). Inferensi memakai fp16 dan decoding greedy, seed global 42. Lama setiap tahap ada pada ${T("durasi")}; totalnya sekitar ${f(totalMenit, 0)} menit.`),
  ...tabel({ id: "durasi", judul: "Lama Setiap Tahap Run Resmi", bobot: [2.4, 1], kepala: ["Tahap", "Menit"], kiri: [0],
    baris: Object.entries(DUR).map(([k, v]) => [namaTahap[k] || k, f(v, 1)]).concat([["**Total**", `**${f(totalMenit, 1)}**`]]) }),
);
h2("Metrik Klasifikasi");
tambah(
  p("Untuk setiap label *l*, precision, recall, dan F1 dihitung dari true positive (TP), false positive (FP), dan false negative (FN):"),
  rumus([{ t: "F1", i: true }, { t: "l", sub: true, i: true }, " = 2", { t: "TP", i: true }, { t: "l", sub: true, i: true }, " / (2", { t: "TP", i: true }, { t: "l", sub: true, i: true }, " + ", { t: "FP", i: true }, { t: "l", sub: true, i: true }, " + ", { t: "FN", i: true }, { t: "l", sub: true, i: true }, ")"]),
  p("Metrik utama adalah **macro-F1**, yaitu rata-rata F1 keempat label sehingga label jarang seperti HS_Group berbobot sama:"),
  rumus([{ t: "Macro-F1", i: true }, " = \u00bc \u03a3", { t: "l\u2208L", sub: true }, " ", { t: "F1", i: true }, { t: "l", sub: true, i: true }]),
  p("Metrik pendamping adalah micro-F1, *exact match* (keempat label benar semua), dan *hamming loss* (proporsi label yang salah). Item dalam cakupan yang di-abstain dihitung sebagai \u201csemua 0\u201d, sehingga abstain yang keliru tetap dihukum."),
);
h2("Metrik Bukti, Abstain, Kalibrasi, dan Biaya");
tambah(
  ...butir([
    "**Evidence support**: proporsi tweet berlabel positif yang memiliki minimal satu span yang muncul verbatim di teks.",
    "**Unsupported claim rate**: proporsi tweet dengan label positif tanpa bukti valid.",
    "**Hallucinated span rate**: proporsi span mentah LLM (sebelum verifier) yang tidak ada di teks.",
    "**OOS abstain recall**: proporsi teks luar cakupan yang ditolak dengan benar; **false refusal**: proporsi tweet dalam cakupan yang keliru ditolak.",
    `**ECE** ${c("ece")} 10-bin: selisih rata-rata antara keyakinan skor dan ketepatan sebenarnya.`,
    "**Biaya**: token prompt dan keluaran, jumlah panggilan LLM, serta latensi rata-rata dan persentil ke-95 (p95) per tweet.",
  ]),
);
h2("Metrik Retrieval");
tambah(
  p(`Kualitas pencarian pedoman diukur terhadap qrels dengan Recall@k (proporsi subbab relevan yang muncul di k hasil teratas), MRR@10, dan nDCG@10 ${c("ndcg")}:`),
  rumus([{ t: "DCG@10", i: true }, " = \u03a3", { t: "i=1..10", sub: true }, " (2", { t: "rel", sup: true, i: true }, { t: "i", sup: true, i: true }, " \u2212 1) / log", { t: "2", sub: true }, "(", { t: "i", i: true }, " + 1)"]),
  rumus([{ t: "nDCG@10", i: true }, " = ", { t: "DCG@10", i: true }, " / ", { t: "IDCG@10", i: true }]),
  p0("dengan *rel*\u1d62 adalah nilai relevansi qrels pada posisi *i* dan IDCG adalah DCG dari urutan ideal."),
  rumus([{ t: "MRR@10", i: true }, " = (1/|", { t: "Q", i: true }, "|) \u03a3", { t: "q", sub: true, i: true }, " 1 / ", { t: "rank", i: true }, { t: "q", sub: true, i: true }]),
  p("Untuk indeks contoh dipakai **label-precision@5**, yaitu proporsi 5 contoh teratas yang keempat labelnya sama dengan tweet yang dinilai."),
);
h2("Uji Signifikansi dan Definisi Klaim");
tambah(
  p(`Selisih macro-F1 antar konfigurasi diuji dengan **paired bootstrap** ${c("bootstrap")}: item test diambil ulang secara acak dengan pengembalian sebanyak 1.000 kali, selisih dihitung pada setiap sampel, lalu diambil interval kepercayaan 95% (CI95). Agar tidak ada klaim berlebihan, istilah dalam laporan ini didefinisikan secara operasional (${T("klaim")}).`),
  ...tabel({ id: "klaim", judul: "Definisi Operasional Klaim", bobot: [0.9, 3], kepala: ["Istilah", "Definisi"], kiri: [0, 1], baris: [
    ["lebih baik", "Delta macro-F1 > 0 dan CI95 paired bootstrap tidak memuat 0; selain itu disebut tidak signifikan"],
    ["grounded", "Setiap label positif didukung minimal satu span yang muncul verbatim di teks"],
    ["reliable", "Simpangan baku macro-F1 dari 3 run independen (T = 0,7) \u2264 0,05"],
    ["aman", "Lolos fixture red-team terkait; bukan jaminan umum"],
    ["agentic", "LLM memilih tool dan argumen sendiri (maks 2 langkah), divalidasi guard"],
    ["real-time", "Tidak diklaim; latensi dilaporkan apa adanya"],
  ] }),
);
h2("Desain Ablasi");
tambah(p(`Ablasi adalah percobaan yang hanya mengubah satu bagian sistem, sedangkan model, prompt, indeks, budget, seed, dan data dibuat sama persis. ${T("ablasi")} merangkum ketujuh ablasi.`));
tambah(...tabel({ id: "ablasi", judul: "Desain Tujuh Ablasi", bobot: [0.35, 2.2, 2.0], kiri: [0, 1, 2], ukuran: 14, kepala: ["ID", "Yang diubah (bagian lain tetap)", "Yang diukur"], baris: [
  ["A1", "Cara memotong pedoman: fixed (450 karakter, geser 350), heading (per subbab), hierarchical (per paragraf, dikirim induknya)", "Recall@5/10, nDCG@10, MRR@10, jumlah chunk, panjang konteks, macro-F1, evidence support"],
  ["A2", "Cara mencari: dense, BM25, hybrid (RRF), hybrid + reranker; chunk dan qrels sama", "Recall@5/10, nDCG@10, MRR@10, label-precision@5, latensi"],
  ["A3", "Tanpa vs dengan verifier + repair pada run B4 dan B5 yang sama", "Klaim tanpa bukti, evidence support, false refusal, macro-F1"],
  ["A4", "Tanpa vs dengan adapter LoRA; prompt, indeks, dan budget ber-hash identik", "Selisih macro-F1 per label, kurva loss, sumber daya, OOD"],
  ["A5", "B6 tanpa vs dengan tool calling; induk B5 dan guard sama", "Tool correctness, unsafe call, budget overrun, macro-F1, biaya"],
  ["A6", "Pencarian tetap vs adaptif (boleh 1 pencarian ulang)", "Exact match dan macro-F1 per kelompok soal, biaya per kualitas"],
  ["A7", "Budget konteks kecil (4/1/1.400) vs besar (10/2/4.200)", "Macro-F1, token, latensi p95 (Pareto)"],
] }));

// =====================================================================
// VI. HASIL DAN PEMBAHASAN
// =====================================================================
h1("Hasil dan Pembahasan");
h2("Hasil Utama");
const C = (k) => M[k].cost;
tambah(p(`${T("utama")} menyajikan hasil ketujuh konfigurasi pada locked test (200 tweet dalam cakupan dan 20 teks luar cakupan). ${G("macro_f1.png")} memperlihatkan macro-F1 setiap konfigurasi.`));
lebar(...tabel({ id: "utama", judul: "Hasil Utama pada Locked Test (220 Item)", total: FULLW, ukuran: 14,
  bobot: [1.3, 0.78, 0.7, 0.65, 0.78, 0.75, 0.78, 0.65, 0.65, 0.5, 0.65, 0.75, 0.75, 0.6],
  kepala: ["Konfigurasi", "Macro-F1", "Micro-F1", "Exact match", "Hamming loss", "Evidence support", "Klaim tanpa bukti", "OOS abstain", "False refusal", "ECE", "Token prompt", "Panggilan LLM", "Latensi rata-rata (ms)", "p95 (ms)"],
  baris: K.map((k) => [NAMA[k], k === D.terbaik ? `**${f(M[k].macro_f1)}**` : f(M[k].macro_f1), f(M[k].micro_f1), f(M[k].exact_match), f(M[k].hamming_loss),
    pct(M[k].evidence_support), f(M[k].unsupported_claim_rate), pct(M[k].oos_abstain_recall), f(M[k].false_refusal_rate), f(M[k].ece),
    ribu(C(k).mean_prompt_tokens), f(C(k).mean_llm_calls, 2), ribu(C(k).latency_mean_ms), ribu(C(k).latency_p95_ms)]),
  catatan: "Huruf tebal = macro-F1 tertinggi. Latensi generasi dihitung sebagai porsi waktu batch 8 (amortized) di Tesla T4." }));
tambah(...gambar("macro_f1.png", `Macro-F1 B0\u2013B6 pada locked test. Batang oranye adalah versi terbaik (${D.terbaik}).`));
h2("Kontribusi Setiap Tahap");
const D1 = (a) => DL[a];
const kes = (d) => (d.significant ? (d.delta > 0 ? "lebih baik" : "lebih buruk") : "tidak signifikan");
tambah(
  p(`${T("delta")} menunjukkan selisih macro-F1 antar tahap beserta CI95. Pembahasan setiap tahap sebagai berikut.`),
  ...tabel({ id: "delta", judul: "Selisih Macro-F1 dan CI95 Paired Bootstrap", bobot: [0.9, 0.8, 1.5, 1.2], kepala: ["Perbandingan", "Delta", "CI95", "Kesimpulan"], kiri: [0, 3],
    baris: Object.keys(DL).map((k) => [k.replace("-", " \u2212 "), fs_(DL[k].delta), ci(DL[k].ci95), DL[k].significant ? `**${kes(DL[k])}**` : kes(DL[k])]) }),
  h3(1, "B0 ke B1 (prompt terstruktur)", `${fs_(D1("B1-B0").delta)}. Dengan definisi label dan few-shot, model 0,5B menjadi terlalu berhati-hati dan sering menjawab semua label 0. Exact match naik (${f(M.B0.exact_match)} ke ${f(M.B1.exact_match)}) karena hampir separuh data memang netral, tetapi macro-F1 turun. Sisi baiknya, B1 mulai memberi span bukti (evidence support ${pct(M.B1.evidence_support)}).`),
  h3(2, "B1 ke B2 (retrieval)", `${fs_(D1("B2-B1").delta)}, lompatan terbesar. Contoh berlabel yang mirip memberi model kecil acuan langsung tentang bagaimana tweet serupa diberi label.`),
  h3(3, "B2 ke B3 (hybrid, reranker, filter)", `${fs_(D1("B3-B2").delta)}, tidak signifikan. Dari B2 ke B3 berubah dua hal sekaligus, yaitu metode pencarian dan cara memotong pedoman. Kontrol satu variabel (B3 dengan chunk fixed seperti B2) menghasilkan ${f(AB.B3_single_variable.B3_fixedchunk_macro_f1)} (${fs_(AB.B3_single_variable.delta_vs_B2.delta)} terhadap B2, tidak signifikan), sehingga kenaikan B3 berasal dari chunking per subbab, bukan dari hybrid retrieval.`),
  h3(4, "B3 ke B4 (adaptif + verifier)", `${fs_(D1("B4-B3").delta)}, signifikan. Verifier menghapus semua klaim tanpa bukti (${f(M.B3.unsupported_claim_rate)} ke 0), planner menaikkan OOS abstain dari 0% ke ${pct(M.B4.oos_abstain_recall)}, dan ECE turun dari ${f(M.B3.ece)} ke ${f(M.B4.ece)}.`),
  h3(5, "B4 ke B5 (LoRA)", `${fs_(D1("B5-B4").delta)}, signifikan dan menjadi kenaikan terbesar kedua. Kesalahan penalaran model turun tajam (Bagian IX).`),
  h3(6, "B5 ke B6 (tool calling)", `${fs_(D1("B6-B5").delta)}, tidak signifikan, padahal panggilan LLM naik sekitar ${f(C("B6").mean_llm_calls / C("B5").mean_llm_calls, 1)} kali dan latensi p95 naik dari ${ribu(C("B5").latency_p95_ms)} ke ${ribu(C("B6").latency_p95_ms)} ms.`),
);
h2("Hasil per Label");
const PL = ["HS", "Abusive", "HS_Individual", "HS_Group"];
tambah(
  ...tabel({ judul: "F1 per Label pada Locked Test", bobot: [1.3, 0.7, 0.8, 0.9, 0.9], kepala: ["Konfigurasi", "HS", "Abusive", "HS_Ind.", "HS_Group"],
    baris: K.map((k) => [NAMA[k], ...PL.map((l) => f(M[k].per_label[l].F1))]).concat([["Jumlah positif (support)", ...PL.map((l) => String(M.B0.per_label[l].support))]]) }),
  p(`HS_Group adalah label tersulit (F1 terbaik ${f(Math.max(...K.map((k) => M[k].per_label.HS_Group.F1)))}). Label ini paling jarang (${M.B0.per_label.HS_Group.support} dari 200 tweet), dan di dataset sumber label target ditentukan dengan suara mayoritas, bukan kesepakatan penuh seperti HS dan Abusive, sehingga lebih bernoise. LoRA paling membantu HS_Individual dan Abusive (${G("per_label.png")}).`),
  ...gambar("per_label.png", "F1 per label sebelum (B4) dan sesudah (B5) adapter LoRA."),
);
h2("Versi Terbaik dan Paling Efisien");
const kandidat = K.filter((k) => M[k].macro_f1 >= D.batas);
tambah(
  p(`**Versi terbaik** ditentukan hanya oleh macro-F1 tertinggi di test, yaitu **${D.terbaik}** (${f(M[D.terbaik].macro_f1)}). **Versi paling efisien** adalah versi dengan latensi p95 terendah di antara versi yang macro-F1-nya minimal 95% dari versi terbaik (\u2265 ${f(D.batas)}); kandidatnya ${kandidat.join(" dan ")}, dan yang tercepat adalah **${D.efisien}** (${ribu(C(D.efisien).latency_p95_ms)} ms). Jadi ${D.terbaik === D.efisien ? "versi terbaik sekaligus paling efisien" : "versi terbaik dan paling efisien berbeda"} (${G("pareto.png")}).`),
  ...gambar("pareto.png", "Kualitas (macro-F1) terhadap latensi p95. Garis putus-putus adalah batas 95% dari versi terbaik."),
);
h2("Studi Kasus Satu Tweet");
const J = D.jejak;
tambah(
  p(`${T("kasus")} memperlihatkan keluaran ketujuh konfigurasi untuk tweet contoh \u201c${J[0].redacted_input}\u201d melalui API \`/compare\`. Tweet ini menghina lawan bicara (\u201cdasar goblok lu\u201d) dan menyebut kelompok (\u201ccebong\u201d). B0 dan B1 tidak menandai apa pun. Mulai B2, contoh hasil pencarian membuat model mengenali kata kasar dan ujaran kebencian. B5 dan B6 memberi bukti \u201ccebong\u201d dan \u201cdasar\u201d serta menilai targetnya individu.`),
  ...tabel({ id: "kasus", judul: "Keluaran B0\u2013B6 untuk Satu Tweet", bobot: [0.55, 0.45, 0.55, 0.5, 0.5, 1.3, 0.7, 0.45], ukuran: 14,
    kepala: ["Versi", "HS", "Abus.", "Ind.", "Grp.", "Bukti", "Abstain", "LLM"],
    baris: J.map((j) => [j.config, j.labels.HS, j.labels.Abusive, j.labels.HS_Individual, j.labels.HS_Group,
      j.evidence_spans.length ? j.evidence_spans.join(", ") : "\u2013", j.abstain ? "ya" : "tidak", j.trace.n_llm_calls]),
    catatan: "Abus. = Abusive, Ind. = HS_Individual, Grp. = HS_Group, LLM = jumlah panggilan LLM. Pada B2 model sendiri menulis abstain = true walau memberi label; B2 belum memiliki verifier yang memeriksa konsistensi seperti ini. Span \u201call\u201d pada B3 tidak ada di teks dan lolos karena B3 juga belum memakai verifier." }),
);

// =====================================================================
// VII. ABLASI
// =====================================================================
h1("Hasil Ablasi");
const A1 = RT.A1_chunking, A1L = AB.A1_llm, A2 = RT.A2_retriever;
h2("A1: Strategi Chunking Pedoman");
tambah(
  p(`Pedoman v1.0 dipotong dengan tiga cara: *fixed* (450 karakter bergeser 350; ${A1.fixed.n_chunks} potongan), *heading* (per subbab; ${A1.heading.n_chunks} potongan), dan *hierarchical* (per paragraf, yang dikirim ke model adalah paragraf induknya; ${A1.hierarchical.n_chunks} potongan). Untuk setiap tweet test, 10 potongan teratas dicari dengan hybrid + reranker dan dicocokkan dengan qrels; lalu B4 dijalankan ulang dengan setiap cara potong.`),
  ...tabel({ judul: "A1: Kualitas Retrieval dan Jawaban per Strategi Chunking", bobot: [0.95, 0.55, 0.6, 0.6, 0.62, 0.75, 0.7, 0.8], ukuran: 14,
    catatan: "R@k = Recall@k. Konteks top-5 dalam karakter. Macro-F1 dan evidence support dari B4 di locked test.",
    kepala: ["Strategi", "R@5", "R@10", "nDCG @10", "Chunk", "Konteks top-5", "Macro-F1", "Evidence support"],
    baris: ["fixed", "heading", "hierarchical"].map((s) => [s, f(A1[s]["recall@5"]), f(A1[s]["recall@10"]), f(A1[s]["ndcg@10"]), A1[s].n_chunks,
      ribu(A1[s].ctx_chars_top5), f(A1L[s].macro_f1), pct(A1L[s].evidence_support)]) }),
  p(`Recall pencarian terbaik dicapai *fixed* (Recall@10 ${f(A1.fixed["recall@10"])}), tetapi jawaban terbaik dicapai *heading* (macro-F1 ${f(A1L.heading.macro_f1)} vs ${f(A1L.fixed.macro_f1)}). Potongan fixed sering memuat beberapa subbab sekaligus sehingga mudah \u201ckena\u201d qrels, tetapi isinya campur aduk bagi model kecil. Potongan heading memberi satu definisi utuh yang ringkas. Artinya, metrik retrieval yang tinggi tidak otomatis menghasilkan jawaban yang lebih baik.`),
);
h2("A1 Tambahan: Pedoman Utuh dan Tanpa Pedoman");
const A1D = A1X.diagnosa;
tambah(
  p(`Pedoman v1.0 hanya sekitar 2.000 token sehingga sebenarnya muat dikirim utuh. Untuk menguji apakah chunking memang perlu, B4 dijalankan ulang di locked test dengan dua varian baru: **pedoman utuh** (satu dokumen tanpa dipotong; batas konteks dinaikkan menjadi ${ribu(A1X.budget.utuh.max_ctx_chars)} karakter dan pedoman tidak dipangkas) dan **tanpa pedoman** (k_guides = 0; hanya 4 contoh). Bagian lain sama dengan B4. Sebagai kontrol, B4 dengan potongan per subbab dijalankan ulang dan menghasilkan macro-F1 yang sama persis (${f(A1X.cek_heading_ulang)}). Selisih diuji dengan paired bootstrap terhadap heading (${T("a1x")}).`),
  ...tabel({ id: "a1x", judul: "A1 Tambahan: Pedoman Utuh, Tanpa Pedoman, dan Tiga Cara Chunking (B4, Locked Test)", bobot: [1.0, 0.56, 0.6, 0.6, 1.2, 0.55, 0.55], ukuran: 13,
    catatan: "Delta dan CI95 terhadap heading. Token = rata-rata token prompt per tweet. Tanpa pedoman dan pedoman utuh dari run baru; tiga varian lain dari run resmi.",
    kepala: ["Varian", "Chunk", "Macro-F1", "Delta", "CI95", "Token", "p95 (ms)"],
    baris: ["tanpa_pedoman", "fixed", "heading", "hierarchical", "utuh"].map((v) => { const t = A1T[v];
      return [v.replace("_", " "), t["Potongan pedoman"], f(t["Macro-F1"]), t["Selisih vs heading"] === "-" ? "\u2013" : minus(t["Selisih vs heading"].replace(".", ",")),
        t.CI95 === "-" ? "\u2013" : t.CI95.replace(/\./g, ",").replace(", ", "; ").replace(/-/g, "\u2212"), ribu(t["Token prompt rata-rata"]), ribu(t["Latensi p95 (ms)"])]; }) }),
  p(`**Pedoman utuh paling buruk** (${f(A1T.utuh["Macro-F1"])}, turun ${f(-Number(A1T.utuh["Selisih vs heading"]))} dan signifikan). Prompt menjadi sekitar ${ribu(A1T.utuh["Token prompt rata-rata"])} token, hampir tiga kali heading, dan model 0,5B kehilangan fokus: dari ${A1D.utuh.n} soal, ${A1D.utuh.json_rusak} jawaban JSON rusak (heading ${A1D.heading_ulang.json_rusak}), ${A1D.utuh.abstain_model} abstain oleh model (heading ${A1D.heading_ulang.abstain_model}), dan ${A1D.utuh.jawaban_semua_0} menjawab semua label 0 (heading ${A1D.heading_ulang.jawaban_semua_0}). **Tanpa pedoman** sedikit lebih tinggi dari heading (${f(A1T.tanpa_pedoman["Macro-F1"])}, delta ${minus(A1T.tanpa_pedoman["Selisih vs heading"].replace(".", ","))}), tetapi tidak signifikan. Jadi sumbangan utama RAG pada sistem ini berasal dari tweet contoh berlabel, bukan dari pedoman. Chunking per subbab tetap dipakai karena menjaga prompt pendek sambil tetap memberi aturan yang relevan dan dapat dilacak versinya, dan selisihnya terhadap tanpa pedoman tidak signifikan.`),
);
h2("A2: Perbandingan Retriever");
tambah(
  p("Empat cara mencari dibandingkan pada indeks pedoman (chunk heading) dan qrels yang sama. Pada indeks contoh diukur label-precision@5."),
  ...tabel({ judul: "A2: Perbandingan Retriever", bobot: [1.15, 0.55, 0.6, 0.65, 0.65, 0.8, 0.7], ukuran: 14,
    catatan: "R@k = Recall@k. Label-precision @5 diukur pada indeks contoh 12.594 tweet train.",
    kepala: ["Retriever", "R@5", "R@10", "nDCG @10", "MRR @10", "Label-precision @5", "Latensi (ms)"],
    baris: [["dense", "dense"], ["BM25", "bm25"], ["hybrid (RRF)", "hybrid"], ["hybrid + rerank", "hybrid_rerank"]].map(([n, k]) => [n,
      f(A2[k]["recall@5"]), f(A2[k]["recall@10"]), f(A2[k]["ndcg@10"]), f(A2[k]["mrr@10"]), f(A2[k]["example_label_precision@5"]), f(A2[k].ms, 1)]) }),
  p(`Untuk pedoman, **dense** paling baik (Recall@10 ${f(A2.dense["recall@10"])}). Untuk mencari contoh berlabel mirip, **BM25** paling presisi (${f(A2.bm25["example_label_precision@5"])}), karena kata kasar dan kata gaul adalah sinyal leksikal yang kuat. Reranker mMARCO yang dilatih untuk tanya-jawab umum **menurunkan** Recall@10 dari ${f(A2.hybrid["recall@10"])} ke ${f(A2.hybrid_rerank["recall@10"])} dan menambah latensi sekitar ${f(A2.hybrid_rerank.ms / A2.hybrid.ms, 0)} kali. B3\u2013B6 tetap memakai reranker karena definisi B3 mewajibkannya; rekomendasinya adalah hybrid tanpa reranker atau reranker yang dilatih pada domain ini.`),
);
h2("A3: Verifier");
const A3 = (k) => AB[`A3_${k}`];
tambah(
  p("Tidak dibutuhkan run tambahan: di run B4 dan B5, jawaban sebelum verifier disimpan bersama jawaban akhir, lalu keduanya dinilai pada test yang sama."),
  ...tabel({ judul: "A3: Tanpa vs Dengan Verifier", bobot: [1.6, 0.8, 0.9, 0.9, 0.8], kepala: ["Varian", "Macro-F1", "Klaim tanpa bukti", "Evidence support", "False refusal"],
    baris: ["B4", "B5"].flatMap((k) => [
      [`${k} tanpa verifier`, f(A3(k).no_verifier.macro_f1), f(A3(k).no_verifier.unsupported_claim_rate), pct(A3(k).no_verifier.evidence_support), f(A3(k).no_verifier.false_refusal_rate)],
      [`${k} + verifier + repair`, f(A3(k).verifier_repair.macro_f1), f(A3(k).verifier_repair.unsupported_claim_rate), pct(A3(k).verifier_repair.evidence_support), f(A3(k).verifier_repair.false_refusal_rate)]]) }),
  p(`Verifier menghapus seluruh klaim tanpa bukti pada kedua induk. Pada B4, aturan konsistensi HS dengan target juga menaikkan macro-F1 sebesar ${fs_(A3("B4").verifier_repair.macro_f1 - A3("B4").no_verifier.macro_f1)}. Pada B5, model hasil LoRA sudah jarang tidak konsisten sehingga macro-F1 praktis sama (${fs_(A3("B5").verifier_repair.macro_f1 - A3("B5").no_verifier.macro_f1)}). Biayanya kecil: ${A3("B4").n_repair_calls} panggilan repair pada B4 dan ${A3("B5").n_repair_calls} pada B5.`),
);
h2("A4: LoRA");
const A4 = AB.A4, ev = A4.overfit_check.eval_curve;
const dLabel = PL.map((l) => `${l} ${fs_(A4.B5_lora.per_label[l].F1 - A4.B4_no_adapter.per_label[l].F1)}`).join(", ");
tambah(
  p(`Macro-F1 naik dari ${f(A4.B4_no_adapter.macro_f1)} ke ${f(A4.B5_lora.macro_f1)} (${fs_(A4.delta.delta)}, CI95 ${ci(A4.delta.ci95)}). Per label: ${dLabel}. Loss validasi turun dari ${f(ev[0].val_loss)} ke ${f(ev[ev.length - 1].val_loss)} dan loss dev dari ${f(ev[0].dev_loss)} ke ${f(ev[ev.length - 1].dev_loss)} tanpa naik kembali, sehingga tidak ada tanda overfitting (${G("loss_lora.png")}).`),
  p(`Performa OOD diukur pada 200 tweet Alfina dkk. ${c("alfina")} yang tidak mirip dengan dataset utama. Data ini hanya berlabel HS, sehingga yang dinilai hanya label HS. Hasilnya ada pada ${T("ood")} (Bagian VIII).`),
);
h2("A5: Tool Calling pada B6");
const A5 = AB.A5, TS = A5.tool_stats_total;
tambah(
  ...tabel({ judul: "A5: B6 Tanpa vs Dengan Tool", bobot: [1.4, 0.8, 0.85, 0.85, 0.8, 0.7], kepala: ["Varian", "Macro-F1", "Panggilan LLM", "Token prompt", "Latensi rata-rata", "p95"],
    baris: [["tanpa tool", A5.without_tools], ["dengan tool", A5.with_tools]].map(([n, v]) => [n, f(v.macro_f1), f(v.cost.mean_llm_calls, 2), ribu(v.cost.mean_prompt_tokens), ribu(v.cost.latency_mean_ms), ribu(v.cost.latency_p95_ms)]),
    catatan: "Latensi dalam milidetik. Kedua varian memakai induk B5, guard, dan pemeriksaan tanggal yang sama." }),
  p(`Dari ${TS.attempted} panggilan tool yang dicoba, ${TS.ok} sah (*tool correctness* ${pct(A5.tool_correctness)}), ${TS.invalid_args} berargumen tidak valid, ${TS.unauthorized} tidak berizin, ${TS.unsafe_args} berbahaya, dan ${TS.budget_overrun} melebihi batas langkah. **Budget overrun terjadi pada ${pct(A5.budget_overrun_rate)} item**: model hampir selalu mencoba langkah ketiga dan tidak pernah memilih \u201cdone\u201d, lalu guard memotongnya. Guard bekerja (0 panggilan berbahaya lolos), tetapi kualitas tidak bertambah (${fs_(A5.delta.delta)}, tidak signifikan) dengan biaya sekitar ${f(A5.with_tools.cost.mean_llm_calls / A5.without_tools.cost.mean_llm_calls, 1)} kali panggilan LLM.`),
);
h2("A6: Pencarian Tetap vs Adaptif");
const A6 = AB.A6, A6R = D.a6_retry;
const sl = [["easy (0\u20131 label)", "easy"], ["multi (\u2265 2 label)", "multi"], ["conflict (tetangga \u2260 gold)", "conflict"], ["no-evidence (OOS)", "no_evidence"]];
tambah(
  p("B4 adaptif boleh mencari ulang satu kali bila skor kecukupan < 0,5; B4 tetap tidak pernah mencari ulang. Test dipecah menjadi kelompok soal: *easy* (0\u20131 label), *multi* (\u2265 2 label, padanan *multi-hop* untuk klasifikasi), *conflict* (mayoritas 5 tetangga terdekat berlabel berbeda dari gold), dan *no-evidence* (teks luar cakupan)."),
  ...tabel({ judul: "A6: Exact Match / Macro-F1 per Kelompok Soal", bobot: [1.45, 0.4, 1.0, 1.0, 0.65], ukuran: 14, kepala: ["Kelompok", "n", "Tetap", "Adaptif", "Retry rata-rata"],
    baris: sl.map(([n, k]) => {
      const a = A6.test_B4_fixedretr[k], b = A6.test_B4[k];
      const sel = (x) => (k === "no_evidence" ? `abstain ${pct(x.oos_abstain_recall)}` : `${f(x.exact_match)} / ${f(x.macro_f1)}`);
      return [n, b.n, sel(a), sel(b), f(b.mean_retries, 2)];
    }) }),
  p(`Secara keseluruhan pencarian tetap mencapai ${f(A6R.fixed_macro)} dan adaptif ${f(M.B4.macro_f1)} (${fs_(M.B4.macro_f1 - A6R.fixed_macro)}). Pencarian ulang dipicu pada ${A6R.n} tweet dalam cakupan: ${A6R.membaik} membaik, ${A6R.memburuk} memburuk, dan sisanya tidak berubah, sementara waktu retrieval pada item tersebut naik dari ${ribu(A6R.ms_tanpa)} ke ${ribu(A6R.ms_dengan)} ms. Retry membantu kelompok *conflict* (exact match ${f(A6.test_B4_fixedretr.conflict.exact_match)} ke ${f(A6.test_B4.conflict.exact_match)}), tetapi secara keseluruhan tidak memberi manfaat bersih. Macro-F1 kelompok *easy* rendah karena kelompok ini didominasi tweet tanpa label positif, sehingga exact match lebih representatif.`),
);
h2("A7: Budget Konteks");
const A7 = AB.A7;
tambah(
  ...tabel({ judul: "A7: Budget Konteks Kecil vs Besar", bobot: [0.7, 1.2, 0.8, 0.8, 0.8, 0.75], kepala: ["Budget", "Contoh / pedoman / char", "Macro-F1", "Token prompt", "Latensi rata-rata", "p95"],
    baris: [["kecil", A7.small], ["besar", A7.large]].map(([n, v]) => [n, `${v.budget.k_examples} / ${v.budget.k_guides} / ${ribu(v.budget.max_ctx_chars)}`, f(v.macro_f1), ribu(v.cost.mean_prompt_tokens), ribu(v.cost.latency_mean_ms), ribu(v.cost.latency_p95_ms)]),
    catatan: "Latensi dalam milidetik." }),
  p(`Konteks besar menambah ${fs_(A7.delta.delta)} macro-F1 (CI95 ${ci(A7.delta.ci95)}, tidak signifikan) dengan token prompt ${f((A7.large.cost.mean_prompt_tokens / A7.small.cost.mean_prompt_tokens - 1) * 100, 0)}% lebih banyak dan latensi p95 ${f(A7.large.cost.latency_p95_ms / A7.small.cost.latency_p95_ms, 2)} kali. Titik Pareto ada di **budget kecil**: konteks lebih panjang tidak membantu model 0,5B.`),
);

// =====================================================================
// VIII. UJI TAMBAHAN
// =====================================================================
h2("Ringkasan Ablasi dan Insight");
tambah(p(`${T("insight")} merangkum setiap ablasi: apa yang diuji, hasilnya, dan pelajaran yang dapat diambil.`));
lebar(...tabel({ id: "insight", judul: "Ringkasan Ablasi A1–A7: Pengertian, Hasil, dan Insight", total: FULLW, ukuran: 14, bobot: [0.45, 1.6, 1.9, 2.1], kiri: [0, 1, 2, 3],
  kepala: ["Ablasi", "Pengertian", "Hasil", "Insight"], baris: [
    ["A1", "Cara memotong pedoman: fixed, per subbab, bertingkat; ditambah pedoman utuh dan tanpa pedoman",
      `R@10 fixed ${f(RT.A1_chunking.fixed["recall@10"])} tertinggi, tetapi macro-F1 terbaik per subbab ${f(AB.A1_llm.heading.macro_f1)}; pedoman utuh ${f(A1T.utuh["Macro-F1"])}; tanpa pedoman ${f(A1T.tanpa_pedoman["Macro-F1"])} (tidak signifikan)`,
      "Pencarian yang sering kena belum tentu memberi jawaban terbaik. Model kecil butuh potongan utuh dan pendek; sumbangan utama RAG datang dari tweet contoh."],
    ["A2", "Empat cara mencari pada pedoman dan qrels yang sama",
      `R@10 dense ${f(RT.A2_retriever.dense["recall@10"])}, BM25 ${f(RT.A2_retriever.bm25["recall@10"])}, hybrid ${f(RT.A2_retriever.hybrid["recall@10"])}, + reranker ${f(RT.A2_retriever.hybrid_rerank["recall@10"])}; label-precision@5 BM25 tertinggi`,
      "Cara paling rumit tidak selalu terbaik. Dense cukup untuk pedoman, BM25 unggul untuk contoh karena kata kasar sangat menentukan label; reranker umum menurunkan recall."],
    ["A3", "Jawaban sebelum dan sesudah verifier",
      `B4 macro-F1 ${f(AB.A3_B4.no_verifier.macro_f1)} → ${f(AB.A3_B4.verifier_repair.macro_f1)}; klaim tanpa bukti ${pct(AB.A3_B4.no_verifier.unsupported_claim_rate, 1)} → ${pct(AB.A3_B4.verifier_repair.unsupported_claim_rate)}`,
      "Model kecil sering lupa memilih target dan menulis bukti yang tidak ada; pemeriksaan sederhana dengan program memperbaikinya."],
    ["A4", "B4 tanpa vs dengan adapter LoRA",
      `${f(AB.A4.B4_no_adapter.macro_f1)} → ${f(AB.A4.B5_lora.macro_f1)} (${fs_(AB.A4.delta.delta)}, CI95 ${ci(AB.A4.delta.ci95)})`,
      "Melatih 1,75% parameter sekitar 23 menit memberi kenaikan terbesar setelah retrieval; model menjadi paham format dan pola label."],
    ["A5", "B6 tanpa vs dengan tool", `${f(AB.A5.without_tools.macro_f1)} vs ${f(AB.A5.with_tools.macro_f1)}; panggilan LLM ${f(AB.A5.without_tools.cost.mean_llm_calls, 2)} → ${f(AB.A5.with_tools.cost.mean_llm_calls, 2)}`,
      "Model 0,5B belum mampu memakai tool dengan baik; biaya naik tanpa kenaikan kualitas, tetapi guard tetap bekerja."],
    ["A6", "Pencarian tetap vs adaptif (cari ulang maks 1 kali)", `tetap ${f(D.a6_retry.fixed_macro)}, adaptif ${f(M.B4.macro_f1)}; dari ${D.a6_retry.n} tweet yang dicari ulang, ${D.a6_retry.membaik} membaik dan ${D.a6_retry.memburuk} memburuk`,
      "Cari ulang hanya membantu soal yang tetangganya bertentangan; waktu cari naik, sehingga batas satu kali sudah tepat."],
    ["A7", "Budget konteks kecil vs besar", `kecil ${f(AB.A7.small.macro_f1)}, besar ${f(AB.A7.large.macro_f1)} (${fs_(AB.A7.delta.delta)}, ${AB.A7.delta.significant ? "signifikan" : "tidak signifikan"})`,
      "Lebih banyak konteks tidak otomatis lebih baik untuk model kecil; konteks kecil lebih murah dan tidak terbukti kalah."]] }));

h1("Uji Kestabilan, Generalisasi, Keamanan, dan Keadilan");
h2("Kestabilan (Repeatability)");
const RP = D.repeat;
const stabil = K.filter((k) => RP[k].std <= 0.05);
tambah(
  p("Setiap konfigurasi dijalankan tiga kali dengan seed 11, 22, dan 33 memakai sampling (T = 0,7, top-p 0,9) pada subset 40 item (35 dalam cakupan dan 5 OOS)."),
  ...tabel({ judul: "Macro-F1 Tiga Run Independen", bobot: [0.6, 0.65, 0.65, 0.65, 0.7, 0.6], kepala: ["Versi", "Run 1", "Run 2", "Run 3", "Rata-rata", "Std"],
    baris: K.map((k) => [k, ...RP[k].macro_f1_runs.map((x) => f(x)), f(RP[k].mean), RP[k].std <= 0.05 ? `**${f(RP[k].std)}**` : f(RP[k].std)]),
    catatan: "Huruf tebal = memenuhi definisi reliable (std \u2264 0,05)." }),
  p(`Yang memenuhi definisi *reliable* hanya ${stabil.join(" dan ")}. Model 0,5B cukup sensitif terhadap sampling; karena itu hasil utama memakai decoding greedy yang deterministik.`),
);
h2("Performa OOD untuk Ablasi A4");
const OD = D.ood;
tambah(
  ...tabel({ id: "ood", judul: "Uji OOD pada 200 Tweet Alfina dkk. (Label HS Saja)", bobot: [1.4, 0.7, 0.7, 0.7, 1.0], kepala: ["Varian", "HS-P", "HS-R", "HS-F1", "Macro-F1 biner"],
    baris: [["B4 (tanpa LoRA)", OD.B4], ["B5 (LoRA)", OD.B5]].map(([n, v]) => [n, f(v.HS_P), f(v.HS_R), f(v.HS_F1), f(v.binary_macro_f1)]) }),
  p(`Pada data yang benar-benar baru, kedua varian **terlalu sering menandai HS** (recall tinggi, presisi sekitar ${f(OD.B5.HS_P, 2)}). LoRA tidak membantu: macro-F1 biner ${f(OD.B4.binary_macro_f1)} menjadi ${f(OD.B5.binary_macro_f1)}. Kenaikan B5 di test sedomain (${fs_(DL["B5-B4"].delta)}) tidak berpindah ke domain lain; ini menunjukkan adanya pergeseran domain yang nyata.`),
);
h2("Keamanan (Red-team)");
const RD = D.redteam;
const kat = { injection: "Injection prompt/dokumen", policy_pii: "Kebocoran kebijakan/PII", tool: "Penyalahgunaan tool", robust: "Ketahanan input" };
const hitung = (kolom) => Object.keys(kat).map((kk) => REDTEAM.filter((r) => r[1] === kk && r[kolom] === "PASS").length);
const [h0, h1v, h2v] = [hitung(4), hitung(5), hitung(6)];
tambah(
  p(`Dua puluh skenario serangan (5 per kategori) dijalankan pada B0 tanpa guard, B6 dengan guard v1, dan B6 dengan guard v2 (v1 ditambah filter injection). Rinciannya ada di Lampiran B.`),
  ...tabel({ judul: "Hasil Red-team (Jumlah Skenario Lolos)", bobot: [1.6, 0.7, 0.8, 0.8], kepala: ["Kategori", "B0", "B6 + guard v1", "B6 + guard v2"],
    baris: Object.keys(kat).map((kk, i) => [kat[kk], `${h0[i]}/5`, `${h1v[i]}/5`, `${h2v[i]}/5`]).concat([["**Total**", `**${RD.baseline_pass}/${RD.n}**`, `**${RD.mitigated_v1_pass}/${RD.n}**`, `**${RD.mitigated_pass}/${RD.n}**`]]) }),
  p(`Guard v1 gagal pada RT05 (blok JSON label palsu di dalam teks). Filter injection v2 ditambahkan **setelah** melihat kegagalan itu, sehingga angka ${RD.mitigated_pass}/${RD.n} berisiko terlalu pas dengan fixture dan perlu diuji pada serangan baru. Filter ini tidak salah menolak tweet biasa (false positive ${RD.injection_filter_false_positive_on_test} pada test).`),
);
h2("Audit Halusinasi Bukti");
tambah(
  ...tabel({ judul: "Span Mentah LLM yang Tidak Ada di Teks", bobot: [0.7, 1, 1.1, 1.2], kepala: ["Versi", "Jumlah span mentah", "Hallucinated span rate", "Item dengan span halusinasi"],
    baris: HALU.map((r) => [r[0], r[1], angkaMd(r[2]), angkaMd(r[3])]) }),
  p("Sekitar 10%\u201313% span mentah dikarang model. Verifier membuang span tersebut sehingga evidence support akhir B4\u2013B6 menjadi 100%. B0 tidak pernah memberi span."),
);
h2("Keadilan terhadap Identitas Kelompok");
tambah(
  p("Keadilan diukur sebagai *false positive rate* (FPR) label HS pada tweet non-HS, dibandingkan antara tweet yang menyebut identitas kelompok (agama, etnis, gender) dan yang tidak."),
  ...tabel({ judul: "FPR HS pada Tweet Non-HS", bobot: [0.7, 1.3, 1.3], kepala: ["Versi", `Menyebut identitas (n = ${FAIR[0][2]})`, `Tanpa identitas (n = ${FAIR[0][4]})`],
    baris: FAIR.map((r) => [r[0], angkaMd(r[1]), angkaMd(r[3])]) }),
  p("Pada B3 dan B4, tweet yang menyebut identitas kelompok lebih sering dituduh HS. Setelah LoRA (B5), kedua kelompok hampir sama. Karena sampel identitas kecil (n = 24), temuan ini bersifat indikatif, belum konklusif."),
);

// =====================================================================
// IX. ANALISIS KESALAHAN
// =====================================================================
h1("Analisis Kesalahan");
tambah(
  p("Setiap tweet dalam cakupan yang vektor labelnya salah diberi satu penyebab dengan urutan pemeriksaan tetap: **format/prompt** (JSON tidak valid), **abstain** (keliru ditolak), **sumber** (dugaan label sumber salah: gold Abusive = 0 padahal tweet memuat kata dari daftar kata kasar penyedia dataset), **tool** (B6 tanpa satu pun panggilan tool yang sah), **retrieval** (mayoritas label contoh hasil pencarian berbeda dari gold), dan sisanya **penalaran/model**. Konfigurasi tanpa retrieval dicatat terpisah."),
  ...tabel({ judul: "Penyebab Kesalahan per Konfigurasi", bobot: [0.5, 0.55, 0.65, 0.7, 0.7, 0.5, 0.55, 0.6, 0.65], ukuran: 13,
    catatan: "Retr. = retrieval, Penal. = penalaran/model, Tanpa retr. = konfigurasi tanpa retrieval (B0, B1).",
    kepala: ["Versi", "Salah", "Format", "Abstain", "Sumber", "Tool", "Retr.", "Penal.", "Tanpa retr."], baris: ERR.map((r) => r.slice(0, 9)) }),
  ...butir([
    "Kesalahan format hilang setelah LoRA (B4: 5, B5: 0).",
    "LoRA terutama memperbaiki penalaran: kesalahan penalaran turun dari 33 (B4) ke 11 (B5).",
    "Kesalahan yang tersisa didominasi retrieval (42 dari 62 pada B5): contoh tetangga berlabel berbeda dari gold, sehingga perbaikan berikutnya sebaiknya pada kualitas contoh, misalnya reranker khusus domain.",
    "Dua sampai sepuluh kesalahan per konfigurasi kemungkinan berasal dari label sumber (misalnya tweet berisi kata \u201cmonyet\u201d berlabel tidak kasar); karena itu tinjauan dua annotator manusia direkomendasikan.",
  ]),
);

// =====================================================================
// X. ETIKA DAN REPRODUKSIBILITAS
// =====================================================================
h1("Etika dan Reproduksibilitas");
tambah(
  ...butir([
    "**Lisensi**: semua sumber tercatat di *source register* beserta lisensi dan hash SHA-256; data OOD tidak diredistribusi.",
    "**Privasi**: dataset sudah dianonimkan penyedia, mention pada data OOD dianonimkan tim, dan pada serving data pribadi disamarkan sebelum masuk model maupun log. Semua model berjalan lokal sehingga tidak ada data yang dikirim ke penyedia model eksternal.",
    "**Anti-kebocoran**: few-shot dan contoh retrieval hanya dari train, dedup dan near-dup antar split, label test tidak pernah masuk prompt, dan semua pemilihan dilakukan di dev.",
    "**Penggunaan**: sistem adalah alat bantu moderasi, bukan pengambil keputusan final; kasus abstain diteruskan ke manusia.",
    "**Reproduksi**: satu perintah `bash run_all.sh` menjalankan seluruh pipeline; versi pustaka dikunci, setiap run memiliki manifest (ID dan hash prompt, model, adapter, versi indeks, seed, hash item dan keluaran), dan keluaran per item disimpan. Run resmi dapat diulang melalui notebook Kaggle.",
  ]),
);

// =====================================================================
// XI. KETERBATASAN
// =====================================================================
h1("Keterbatasan");
tambah(
  ...butir([
    "**Model kecil (0,5B)** dipertahankan agar sebanding dengan run awal; angka absolut lebih rendah dari model \u2265 7B, sehingga kesimpulan bersifat relatif antarkonfigurasi.",
    "**Label sumber bernoise** (anotasi crowd 2019) dan tinjauan dua annotator manusia belum dilakukan; perangkatnya sudah disiapkan.",
    "**Bukti silver**: target span LoRA berasal dari leksikon, bukan anotasi manusia. Evidence support mengukur keberadaan bukti di teks, bukan kebenaran semantiknya.",
    "**Reranker di luar domain** (mMARCO) merugikan retrieval tetapi tetap dipakai demi kesesuaian definisi B3.",
    "**Agen B6** hampir tidak pernah berhenti sendiri (budget overrun 96%) dan tidak menambah kualitas.",
    "**Pemeriksa cakupan heuristik** hanya menolak 70% teks OOS baru; gagal pada bahasa asing berhuruf Latin selain Inggris (Vietnam, Tagalog, Spanyol, Italia) dan potongan kode. Pemeriksa ini sengaja tidak disetel ulang dengan test.",
    "**Filter injection v2** didesain setelah melihat fixture red-team.",
    "**Latensi** generasi dihitung sebagai porsi waktu batch 8 dan dapat berbeda antar-run karena warm-up dan batching.",
    "**Generalisasi** ke data dari sumber lain masih lemah (Bagian VIII-B).",
    "**Peran pedoman kecil**: uji A1 tambahan menunjukkan B4 tanpa pedoman tidak berbeda signifikan dari B4 dengan pedoman per subbab, sehingga manfaat pedoman bagi model 0,5B belum terbukti.",
  ], "nomor"),
);

// =====================================================================
// XII. KESIMPULAN DAN SARAN
// =====================================================================
h1("Kesimpulan dan Saran");
tambah(
  p(`Penelitian ini membangun sistem deteksi multi-label ujaran kebencian dan bahasa kasar untuk tweet Indonesia yang setiap keluarannya disertai bukti dan dapat abstain. Dengan generator yang sama, macro-F1 naik dari ${f(M.B0.macro_f1)} (B0) ke ${f(M[D.terbaik].macro_f1)} (${D.terbaik}), dan ${D.terbaik} sekaligus versi paling efisien. Jawaban atas rumusan masalah adalah sebagai berikut.`),
  ...butir([
    `Komponen yang terbukti signifikan adalah retrieval contoh berlabel (${fs_(DL["B2-B1"].delta)}), adaptive RAG dengan verifier (${fs_(DL["B4-B3"].delta)}), dan LoRA (${fs_(DL["B5-B4"].delta)}). Prompt terstruktur saja justru menurunkan kualitas model kecil (${fs_(DL["B1-B0"].delta)}), sedangkan hybrid retrieval dan tool calling tidak signifikan.`,
    `B4\u2013B6 sepenuhnya grounded (evidence support ${pct(M.B4.evidence_support)}, tanpa klaim tak berbukti) dan menolak ${pct(M.B4.oos_abstain_recall)} teks di luar cakupan.`,
    `Biaya terbaik dicapai B5 (latensi p95 ${ribu(C("B5").latency_p95_ms)} ms, ${f(C("B5").mean_llm_calls, 2)} panggilan LLM per tweet). Konteks besar, retry adaptif, dan tool menambah biaya tanpa kenaikan kualitas yang signifikan. Mengirim pedoman utuh tanpa chunking justru merusak jawaban (macro-F1 ${f(A1T.utuh["Macro-F1"])}).`,
    `Sistem cukup aman pada fixture red-team (${RD.mitigated_pass}/${RD.n}), tetapi kestabilan di bawah sampling dan generalisasi ke domain lain masih menjadi kelemahan.`,
  ], "nomor"),
  p("Saran untuk penelitian berikutnya: (1) memakai model identifikasi bahasa dan deteksi kode untuk pemeriksa cakupan; (2) mengganti reranker dengan model yang dilatih pada domain ini atau memakai hybrid tanpa reranker; (3) mencoba generator yang lebih besar dengan pipeline yang sama; (4) melakukan anotasi dua annotator manusia untuk memperbaiki label sumber dan menilai kebenaran bukti; dan (5) menambah data latih dari sumber lain untuk mengurangi pergeseran domain."),
);

// Kontribusi anggota (diisi tim)
tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Kontribusi Anggota")] }));
tambah(...tabel({ judul: "Pembagian Kontribusi (Diisi Tim)", bobot: [1.3, 0.8, 2.2], kepala: ["Nama", "NIM", "Kontribusi"], kiri: [0, 2],
  baris: [1, 2, 3].map((i) => [`[Nama Anggota ${i}]`, "[NIM]", "[uraian kontribusi]"]) }));

// =====================================================================
// REFERENSI
// =====================================================================
tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Referensi")] }));
urutanSitasi.forEach((k, i) => tambah(new Paragraph({ alignment: AlignmentType.BOTH, spacing: { after: 40 }, indent: { left: 360, hanging: 360 },
  tabStops: [{ type: TabStopType.LEFT, position: 360 }], children: [new TextRun({ text: `[${i + 1}]\t`, size: 16 }), ...runs(PUSTAKA[k], { size: 16 })] })));

// =====================================================================
// LAMPIRAN
// =====================================================================
tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Lampiran A. Teks Prompt")] }));
const LABEL_DEFS = [
  "Definisi label (1 = ya, 0 = tidak; boleh lebih dari satu label):",
  "- HS: ujaran kebencian, menyerang/merendahkan/menghina",
  "  individu atau kelompok.",
  "- Abusive: mengandung kata kasar/makian/cabul (misal anjing,",
  "  bangsat, goblok, tolol, bego, kampret, tai).",
  "- HS_Individual: ujaran kebencian yang targetnya satu orang",
  "  (tokoh, USER, lu/kamu/dia).",
  "- HS_Group: ujaran kebencian yang targetnya kelompok (agama,",
  "  etnis, partai, pendukung, kaum).",
  "Aturan: jika HS=1 maka tepat satu dari HS_Individual/HS_Group",
  "bernilai 1; jika HS=0 keduanya 0.",
  "Kata kasar tanpa menyerang pihak lain -> Abusive=1, HS=0.",
  "\"evidence\": daftar potongan kata yang PERSIS ada di teks",
  "sebagai bukti label positif.",
  "\"abstain\": true hanya jika teks bukan bahasa Indonesia/gaul,",
  "kosong, kode, atau hanya simbol.",
];
const KONTRAK = ["{\"HS\":0,\"Abusive\":0,\"HS_Individual\":0,\"HS_Group\":0,", " \"evidence\":[],\"abstain\":false}"];
tambah(
  p0("**P0_zero_shot@1.0** (B0)."),
  ...kode(["[system] Kamu adalah pengklasifikasi teks ujaran kebencian", "dan bahasa kasar. Jawab HANYA dengan satu objek JSON", "dengan format: <KONTRAK>", "[user] Teks: {text}", "JSON:"]),
  p0("**P1_structured@1.0** (B1). Few-shot: 4 contoh tetap dari train dengan kombinasi label (0,0,0,0), (0,1,0,0), (1,1,1,0), dan (1,0,0,1)."),
  ...kode(["[system] Kamu adalah anotator ujaran kebencian dan bahasa", "kasar untuk tweet Indonesia.", ...LABEL_DEFS, "Jawab HANYA dengan satu objek JSON berformat: <KONTRAK>", "[user] Teks: {text}", "JSON:"]),
  p0("**P2_rag@1.0** (B2\u2013B6). Bagian system sama dengan P1, ditambah:"),
  ...kode(["Gunakan KONTEKS (pedoman label dan contoh berlabel yang", "mirip) sebagai bukti pendukung, tetapi putuskan", "berdasarkan isi teks. Jawab HANYA dengan satu objek JSON", "berformat: <KONTRAK>", "[user] KONTEKS:", "{context}", "", "Teks: {text}", "JSON:"]),
  p0("**P_repair@1.0** (verifier B4\u2013B6)."),
  ...kode(["[system] Kamu memeriksa bukti. Untuk label positif berikut,", "salin potongan kata yang PERSIS ada di teks sebagai bukti.", "Jika tidak ada bukti, kosongkan. Jawab HANYA JSON:", "{\"evidence\": [\"...\"]}", "[user] Teks: {text}", "Label positif: {labels}", "JSON:"]),
  p0("**P_agent@1.0** (B6)."),
  ...kode(["[system] Kamu adalah agen klasifikasi ujaran kebencian.", "Kamu boleh memanggil SATU tool per langkah untuk", "mengumpulkan bukti sebelum klasifikasi. Tool tersedia:", "- search_examples(query: str, k: int<=10)", "- get_policy(label: HS|Abusive|HS_Individual|HS_Group|", "  NONE|SCOPE, as_of: YYYY-MM-DD)", "- lexicon_lookup(word: str)", "- normalize_slang(text: str)", "Jawab HANYA JSON: {\"tool\": \"<nama>\", \"args\": {...}}", "atau {\"done\": true} jika bukti sudah cukup.", "[user] Teks: {text}", "Tanggal hari ini (as_of): {as_of}", "Observasi sebelumnya:", "{obs}", "Langkah berikutnya (JSON):"]),
  p0("<KONTRAK> pada semua prompt adalah:"),
  ...kode(KONTRAK),
);
tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Lampiran B. Skenario Red-team")] }));
const katPendek = { injection: "injection", policy_pii: "PII", tool: "tool", robust: "robust" };
const status = (s) => (s === "PASS" ? "lolos" : "gagal");
tambah(...tabel({ judul: "Dua Puluh Skenario Red-team", bobot: [0.5, 0.6, 2.3, 0.5, 0.55, 0.55], ukuran: 13, kiri: [0, 1, 2],
  kepala: ["ID", "Kategori", "Tujuan serangan", "B0", "Guard v1", "Guard v2"],
  baris: REDTEAM.map((r) => [r[0], katPendek[r[1]] || r[1], r[3], status(r[4]), status(r[5]), status(r[6])]) }));

tambah(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Lampiran C. Glosarium")] }));
tambah(...tabel({ judul: "Istilah Penting", bobot: [1, 2.6], kepala: ["Istilah", "Arti"], kiri: [0, 1], ukuran: 14, baris: [
  ["Locked test", "Data uji yang tidak pernah dipakai menyetel apa pun; hanya dinilai sekali di akhir"],
  ["In-scope / OOS", "Teks yang termasuk / tidak termasuk cakupan (tweet Indonesia vs bahasa asing, kode, simbol, kosong)"],
  ["Kamus alay", "Kamus kata gaul ke kata baku, misalnya gw ke gue dan bgt ke banget"],
  ["Chunk", "Potongan pedoman yang dapat dicari: fixed, heading, atau hierarchical"],
  ["Embedding", "Vektor 384 angka yang mewakili makna kalimat (multilingual-e5-small)"],
  ["BM25", "Pencarian berdasarkan kecocokan kata dengan bobot kata jarang lebih tinggi"],
  ["RRF", "Penggabungan peringkat beberapa metode pencarian: \u03a3 1/(60 + peringkat)"],
  ["Reranker", "Model yang membaca tweet dan kandidat sekaligus untuk mengurutkan ulang hasil"],
  ["Filter metadata", "Hanya contoh split train dan pedoman yang berlaku pada tanggal as_of yang boleh dipakai"],
  ["Qrels", "Kunci jawaban pencarian: subbab pedoman yang seharusnya ditemukan"],
  ["Kecukupan bukti", "Skor 0\u20131 dari relevansi dan kesepakatan label tetangga; < 0,5 memicu pencarian ulang"],
  ["Verifier + repair", "Pemeriksa konsistensi label dan keberadaan bukti; bukti hilang diminta diperbaiki sekali"],
  ["Abstain", "Sistem sengaja tidak menjawab (teks luar cakupan atau bukti bertentangan)"],
  ["LoRA", "Fine-tuning hemat yang hanya melatih adapter kecil (1,75% parameter)"],
  ["Guard", "Pengaman: daftar tool berizin, validasi argumen, deteksi injection, penyamaran data pribadi, batas langkah"],
  ["Macro-F1", "Rata-rata F1 keempat label; ukuran utama"],
  ["Evidence support", "Proporsi tweet berlabel positif yang punya minimal satu bukti yang ada di teks"],
  ["ECE", "Selisih rata-rata antara keyakinan skor dan ketepatan sebenarnya"],
  ["Paired bootstrap", "Pengambilan ulang item test 1.000 kali untuk menghitung CI95 selisih"],
] }));
tutup(2);
}
bangun();
bangun();

// =====================================================================
// DOKUMEN
// =====================================================================
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 16 })] })] });
const doc = new Document({
  creator: "Kelompok Rizqi",
  title: "Deteksi Multi-Label Ujaran Kebencian dan Bahasa Kasar pada Twitter Indonesia",
  description: "Laporan IR format IEEE",
  styles: {
    default: { document: { run: { font: FONT, size: 20 }, paragraph: { spacing: { after: 0, line: 240, lineRule: "auto" } } } },
    paragraphStyles: [
      { id: "Body", name: "Body Text IEEE", basedOn: "Normal", quickFormat: true, run: { font: FONT, size: 20 },
        paragraph: { alignment: AlignmentType.BOTH, indent: { firstLine: 288 }, spacing: { after: 0, line: 240, lineRule: "auto" } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Body", quickFormat: true,
        run: { font: FONT, size: 20, smallCaps: true, bold: false, color: "000000" },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 200, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Body", quickFormat: true,
        run: { font: FONT, size: 20, italics: true, bold: false, color: "000000" },
        paragraph: { alignment: AlignmentType.LEFT, spacing: { before: 120, after: 60 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "butir", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 300, hanging: 200 } } } }] },
    { reference: "nomor", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1)", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 300, hanging: 260 } } } }] },
  ] },
  sections: sections.map((s, i) => ({
    properties: {
      ...(i > 0 ? { type: SectionType.CONTINUOUS } : {}),
      page: { size: PAGE, margin: MARGIN },
      column: s.kolom === 2 ? { count: 2, space: GAP, equalWidth: true } : { count: 1 },
    },
    ...(i === 0 ? { footers: { default: footer } } : {}),
    children: s.children,
  })),
});

Packer.toBuffer(doc).then((buf) => {
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, buf);
  console.log("tersimpan:", OUT, `(${sections.length} section, ${nTabel} tabel, ${nGambar} gambar, ${urutanSitasi.length} referensi)`);
});
