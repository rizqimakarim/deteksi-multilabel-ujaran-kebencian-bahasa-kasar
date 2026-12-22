/*
 * Membuat presentasi PowerPoint (docs/Presentasi_Deteksi_Ujaran_Kebencian.pptx) dengan gaya yang sama dengan website:
 * latar krem, aksen marun, judul serif, label kecil monospace.
 * Semua angka dibaca dari deck_data.json (buat dulu dengan: python tools/presentasi/data_ppt.py).
 * Jalankan:  node tools/presentasi/build_ppt.js   (butuh: npm install pptxgenjs di folder ini)
 */
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));
// PPT_RINGKAS=1: versi ringkas (slide yang sama, hanya yang judulnya ada di SIMPAN, ditambah satu slide per versi B0 sampai B6)
const RINGKAS = process.env.PPT_RINGKAS === "1";
const OUT = process.env.PPT_OUT || path.join(__dirname, "..", "..", "docs",
  RINGKAS ? "Presentasi_Ringkas.pptx" : "Presentasi_Deteksi_Ujaran_Kebencian.pptx");
const SIMPAN = new Set(["Alur presentasi", "Kenapa masalah ini penting", "Apa yang ingin dicapai", "Arti setiap label menurut paper",
  "Contoh tweet untuk setiap kombinasi label", "Dua tahap: disiapkan sekali, lalu dipakai per tweet",
  "Hapus duplikat, bagi data, cek kebocoran", "Chunking: memotong pedoman menjadi bagian kecil",
  "Perjalanan satu tweet dari awal sampai akhir", "Mencari contoh dan pedoman yang relevan", "Model menjawab dalam format JSON",
  "Koreksi diri: cek bukti, cari ulang, verifikasi", "B0 sampai B6: satu tambahan setiap langkah",
  "Protokol evaluasi dan arti metrik", "Macro-F1 naik dari B0 ke versi terbaik", "Terbaik dari hasil, efisien dari kecepatan",
  "A1 sampai A7: mengubah satu bagian setiap kali", "Notebook, website, dan API"]);

// ---------------------------------------------------------------- gaya (sama dengan website)
const BG = "F4EFE7", PAPER = "FBF8F3", INK = "1F1714", INK2 = "4A3F38", INK3 = "857869", LINE = "DDD2C1", LINE2 = "E9E1D4";
const ACC = "6E1F2E", ACC_SOFT = "F3E6E4", MARUN = "A3334A", OKER = "C7901F", HIJAU = "13907E";
const OK = "0F5E49", OK_BG = "E3F0EA", FLAG = "8F2234", FLAG_BG = "F6E5E5", WARN_BG = "F8EDD6";
const HEAD = "Cambria", BODY = "Calibri", MONO = "Consolas";
const CFGS = ["B0", "B1", "B2", "B3", "B4", "B5", "B6"];
const LABELS = ["HS", "Abusive", "HS_Individual", "HS_Group"];

const pres = new pptxgen();
const sampah = new pptxgen(); // slide yang tidak dipakai di versi ringkas dibuat di sini lalu dibuang
sampah.layout = "LAYOUT_WIDE";
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 inci
pres.author = "Kelompok Rizqi";
pres.title = "Deteksi Ujaran Kebencian dan Bahasa Kasar pada Twitter Indonesia";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

for (const p of [pres, sampah]) {
p.defineSlideMaster({
  title: "ISI",
  background: { color: BG },
  objects: [
    { text: { text: "KELOMPOK RIZQI  ·  DETEKSI UJARAN KEBENCIAN DAN BAHASA KASAR",
      options: { x: 0.6, y: 6.98, w: 9, h: 0.3, fontFace: MONO, fontSize: 9, color: INK3, charSpacing: 2, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.74, w: 12.1, h: 0.8, fontFace: HEAD, fontSize: 30,
      color: INK, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.23, y: 6.98, w: 0.5, h: 0.3, fontFace: MONO, fontSize: 9, color: INK3, align: "right", margin: 0 },
});
p.defineSlideMaster({ title: "GELAP", background: { color: ACC } });
}

// ---------------------------------------------------------------- bantu
const f3 = (x) => (x === null || x === undefined ? "-" : (Math.round(Number(x) * 1000 + 1e-9) / 1000).toFixed(3));
const ribu = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
const persen = (x, d = 1) => (x * 100).toFixed(d).replace(".", ",") + "%";
const tb = D.main[D.terbaik], ef = D.main[D.efisien];

let bagianAktif = "", nomor = 1; // slide judul = 1, jadi nomor di label sama dengan nomor halaman
// nomor slide isi dihitung otomatis, jadi menyisipkan slide baru tidak merusak urutan
function slide(bagian, eyebrow, judul) {
  if (RINGKAS && !SIMPAN.has(judul) && !/^Versi B[0-6]$/.test(eyebrow)) return sampah.addSlide({ masterName: "ISI" });
  pastikanBagian(bagian);
  const s = pres.addSlide({ masterName: "ISI", sectionTitle: bagian });
  nomor += 1;
  const label = String(nomor).padStart(2, "0") + " · " + eyebrow.replace(/^\d+\s*·\s*/, "");
  s.addText(label.toUpperCase(), { x: 0.6, y: 0.4, w: 12, h: 0.3, fontFace: MONO, fontSize: 10, color: ACC,
    charSpacing: 3, margin: 0, isTextBox: true });
  s.addText(judul, { placeholder: "title" });
  return s;
}
// section dibuat saat slide pertamanya dibuat, jadi versi ringkas tidak punya section kosong
const sudahAda = new Set();
function pastikanBagian(nama) { if (!sudahAda.has(nama)) { pres.addSection({ title: nama }); sudahAda.add(nama); } }
function bagian(nama) { bagianAktif = nama; }

function lead(s, teks, y = 1.55, h = 0.75, w = 12.1) {
  s.addText(teks, { x: 0.6, y, w, h, fontFace: BODY, fontSize: 15, color: INK2, valign: "top", margin: 0, isTextBox: true });
}
function kartu(s, x, y, w, h, kepala, isi, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: o.fill || PAPER },
    line: { color: o.line || LINE, width: 0.75 } });
  s.addText(kepala.toUpperCase(), { x: x + 0.2, y: y + 0.16, w: w - 0.4, h: 0.28, fontFace: MONO, fontSize: 10,
    color: o.warnaKepala || ACC, charSpacing: 2, margin: 0, isTextBox: true });
  s.addText(isi, { x: x + 0.2, y: y + 0.5, w: w - 0.4, h: h - 0.62, fontFace: BODY, fontSize: o.size || 14,
    color: o.warnaIsi || INK2, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
}
function angkaBesar(s, x, y, w, nilai, ket, o = {}) {
  s.addText(nilai, { x, y, w, h: 0.75, fontFace: HEAD, fontSize: o.size || 40, color: o.warna || INK, margin: 0, isTextBox: true });
  s.addText(ket, { x, y: y + 0.78, w, h: 0.6, fontFace: BODY, fontSize: 13, color: o.warnaKet || INK3, valign: "top",
    margin: 0, isTextBox: true });
}
function kode(s, x, y, w, h, file, teks, size = 12) {
  s.addText(file, { x, y, w, h: 0.28, fontFace: MONO, fontSize: 10, color: INK3, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + 0.32, w, h: h - 0.32, rectRadius: 0.08, fill: { color: PAPER },
    line: { color: LINE, width: 0.75 } });
  s.addText(teks, { x: x + 0.18, y: y + 0.42, w: w - 0.36, h: h - 0.5, fontFace: MONO, fontSize: size, color: INK,
    valign: "top", margin: 0, isTextBox: true });
}
function langkah(s, x, y, w, h, no, judul, isi, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: o.fill || PAPER },
    line: { color: LINE, width: 0.75 } });
  s.addText(String(no).padStart(2, "0"), { x: x + 0.18, y: y + 0.12, w: 0.9, h: 0.5, fontFace: HEAD, fontSize: 24,
    color: ACC, margin: 0, isTextBox: true });
  s.addText(judul, { x: x + 0.18, y: y + 0.62, w: w - 0.36, h: 0.32, fontFace: BODY, fontSize: 14, bold: true, color: INK,
    margin: 0, isTextBox: true });
  s.addText(isi, { x: x + 0.18, y: y + 0.96, w: w - 0.36, h: h - 1.04, fontFace: BODY, fontSize: o.size || 12.5,
    color: INK2, valign: "top", margin: 0, isTextBox: true });
}
function poin(s, items, x, y, w, h, size = 15) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: { type: "number", style: "arabicPeriod" },
    breakLine: i < items.length - 1 } })), { x, y, w, h, fontFace: BODY, fontSize: size, color: INK, valign: "top",
    margin: 0, paraSpaceAfter: 8, isTextBox: true });
}
function tabel(s, baris, o) {
  const kepala = baris[0].map((t) => ({ text: String(t).toUpperCase(), options: { fontFace: MONO, fontSize: 9.5,
    color: INK3, bold: false, fill: { color: PAPER }, charSpacing: 1 } }));
  const garis = [{ type: "none" }, { type: "none" }, { pt: 0.75, color: LINE }, { type: "none" }];
  const isi = baris.slice(1).map((r, i) => r.map((c) => {
    const sel = typeof c === "object" && c !== null ? c : { text: String(c) };
    const sorot = o.sorot && o.sorot.includes(i);
    return { text: sel.text, options: { fontFace: sel.mono ? MONO : BODY, fontSize: o.size || 12.5, color: sel.warna || INK,
      bold: !!sel.bold, align: sel.kanan ? "right" : "left", fill: { color: sel.fill || (sorot ? ACC_SOFT : PAPER) }, border: garis } };
  }));
  kepala.forEach((k, j) => { k.options.border = garis; if (o.kanan && o.kanan.includes(j)) k.options.align = "right"; });
  s.addTable([kepala, ...isi], { x: o.x, y: o.y, w: o.w, colW: o.colW, rowH: o.rowH || 0.36, margin: [4, 8, 4, 8],
    valign: "middle", autoPage: false });
}
// deretan angka kecil di bagian bawah slide (dipakai di slide B0-B6 dan ablasi)
function deret(s, items, x = 0.6, y = 5.9, w = 12.1, size = 22) {
  const lebar = w / items.length;
  items.forEach(([nilai, ket], i) => {
    s.addText(nilai, { x: x + i * lebar, y, w: lebar - 0.15, h: 0.42, fontFace: HEAD, fontSize: size, color: INK, margin: 0, isTextBox: true });
    s.addText(ket, { x: x + i * lebar, y: y + 0.44, w: lebar - 0.15, h: 0.32, fontFace: BODY, fontSize: 11, color: INK3,
      valign: "top", margin: 0, isTextBox: true });
  });
}
function teks(s, isi, x, y, w, h, size = 13.5, warna = INK2) {
  s.addText(isi, { x, y, w, h, fontFace: BODY, fontSize: size, color: warna, valign: "top", margin: 0, isTextBox: true });
}
const koma = (x, d = 3) => Number(x).toFixed(d); // titik desimal, sama dengan tabel metrik
const tanda = (x) => (x >= 0 ? "+" : "") + Number(x).toFixed(3);
const potong = (t, n) => (t.length > n ? t.slice(0, n - 3).trimEnd() + "..." : t);
const kanan = (t, extra = {}) => ({ text: t, kanan: true, ...extra });
const mono = (t, extra = {}) => ({ text: t, mono: true, ...extra });
function vonis(v) {
  if (v.significant && v.delta > 0) return { text: "Ya, membantu", warna: OK, fill: OK_BG, bold: true };
  if (v.significant) return { text: "Tidak, menurunkan", warna: FLAG, fill: FLAG_BG, bold: true };
  return { text: "Belum terbukti", warna: INK2 };
}
const grafikDasar = { catAxisLabelColor: INK2, valAxisLabelColor: INK3, catAxisLabelFontFace: BODY, valAxisLabelFontFace: BODY,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, valGridLine: { color: LINE2, size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineColor: LINE, valAxisLineShow: false, dataLabelFontFace: BODY, dataLabelFontSize: 11, dataLabelColor: INK,
  plotArea: { fill: { color: BG } } };

// ================================================================ 1. PEMBUKA
bagian("Pembuka");
{
  pastikanBagian("Pembuka");
  const s = pres.addSlide({ masterName: "GELAP", sectionTitle: "Pembuka" });
  s.addText("KELOMPOK RIZQI  ·  KLASIFIKASI TEKS MULTI-LABEL  ·  RETRIEVAL-AUGMENTED GENERATION", { x: 0.8, y: 0.6, w: 11.7,
    h: 0.3, fontFace: MONO, fontSize: 10, color: "E9D9D6", charSpacing: 3, margin: 0, isTextBox: true });
  s.addText([{ text: "Deteksi Ujaran Kebencian", options: { breakLine: true } },
    { text: "dan Bahasa Kasar.", options: { italic: true, color: "F3D9D4" } }],
    { x: 0.8, y: 1.9, w: 11.5, h: 2.3, fontFace: HEAD, fontSize: 54, color: BG, margin: 0, valign: "top", isTextBox: true });
  s.addText("Sistem yang membaca satu tweet berbahasa Indonesia, mencari tweet contoh dan pedoman label yang relevan, lalu " +
    "memberi empat label sekaligus beserta kata yang menjadi buktinya.", { x: 0.8, y: 4.35, w: 9.2, h: 1.0, fontFace: BODY,
    fontSize: 17, color: "F1E6E2", margin: 0, valign: "top", isTextBox: true });
  const meta = [["MODEL", "Qwen2.5-0.5B-Instruct"], ["DATA", "Ibrohim & Budi (2019) · 13.169 tweet"],
    ["VERSI TERBAIK", `${D.terbaik} · macro-F1 ${f3(tb.macro_f1)}`], ["PALING EFISIEN", `${D.efisien} · p95 ${ribu(ef.cost.latency_p95_ms)} ms`]];
  meta.forEach(([k, v], i) => {
    s.addText(k, { x: 0.8 + i * 3.0, y: 5.95, w: 2.9, h: 0.25, fontFace: MONO, fontSize: 9, color: "D9C3BF", charSpacing: 2, margin: 0, isTextBox: true });
    s.addText(v, { x: 0.8 + i * 3.0, y: 6.22, w: 2.9, h: 0.35, fontFace: BODY, fontSize: 13, bold: true, color: BG, margin: 0, isTextBox: true });
  });
  s.addNotes("Perkenalkan kelompok. Jelaskan topik dalam satu kalimat: sistem membaca satu tweet, mencari bukti, lalu memberi " +
    "empat label sekaligus beserta kata buktinya. Sebutkan bahwa versi terbaik dan versi paling efisien akan dijelaskan di bagian hasil.");
}
{
  const s = slide("Pembuka", "Agenda", "Alur presentasi");
  const isi = RINGKAS ? [["Latar belakang dan tujuan", "Kenapa masalah ini penting dan apa yang ingin dicapai"],
    ["Dataset dan empat label", "Arti setiap label dan contoh tweetnya"],
    ["Alur besar dan persiapan data", "Offline dan online, pembagian data, chunking pedoman"],
    ["Cara kerja sistem", "Perjalanan satu tweet: retrieval, prompt, jawaban JSON, koreksi diri"],
    ["Tujuh versi B0 sampai B6", "Satu tambahan di setiap versi, lalu setiap versi dijelaskan satu per satu"],
    ["Cara menilai", "Metrik dan protokol evaluasi"],
    ["Hasil utama", "Macro-F1 setiap versi"],
    ["Terbaik dan efisien", "Versi dengan hasil terbaik dan versi tercepat yang tetap bagus"],
    ["Ablasi A1 sampai A7", "Pengaruh setiap bagian bila diubah satu per satu"],
    ["Demo dan kesimpulan", "Notebook, website, API, dan saran"]] : [["Latar belakang dan tujuan", "Kenapa masalah ini penting dan apa yang ingin dicapai"],
    ["Dataset dan empat label", "Asal data, arti label menurut paper, perbedaan antar label"],
    ["Alur besar: offline dan online", "Apa yang disiapkan sekali di awal dan apa yang terjadi per tweet"],
    ["Persiapan data dan chunking", "Pembersihan, pembagian data, corpus, cara memotong pedoman"],
    ["Cara kerja sistem", "Delapan langkah dari tweet masuk sampai jawaban, dengan kode"],
    ["Contoh nyata satu tweet", "Jejak asli: dokumen yang ditemukan, prompt, jawaban, koreksi"],
    ["Model dan tujuh versi", "Alasan memilih model, lalu B0 sampai B6 satu per satu dengan prompt"],
    ["Evaluasi dan hasil", "Cara menilai, hasil utama, versi terbaik dan efisien"],
    ["Ablasi A1 sampai A7", "Setiap uji: pertanyaan, cara uji, metrik, hasil, kesimpulan"],
    ["Demo, istilah, kesimpulan", "Notebook, website, API, daftar istilah, dan saran"]];
  isi.forEach(([j, k], i) => {
    const col = i < 5 ? 0 : 1, row = i % 5;
    const x = 0.6 + col * 6.15, y = 1.65 + row * 1.0;
    s.addText(String(i + 1).padStart(2, "0"), { x, y, w: 0.8, h: 0.55, fontFace: HEAD, fontSize: 26, color: ACC, margin: 0, isTextBox: true });
    s.addText(j, { x: x + 0.9, y: y + 0.02, w: 5.0, h: 0.35, fontFace: BODY, fontSize: 16, bold: true, color: INK, margin: 0, isTextBox: true });
    s.addText(k, { x: x + 0.9, y: y + 0.38, w: 5.0, h: 0.5, fontFace: BODY, fontSize: 12.5, color: INK2, valign: "top", margin: 0, isTextBox: true });
  });
  s.addNotes("Bacakan sepuluh bagian. Urutannya mengikuti perjalanan data: dari dataset, disiapkan secara offline, lalu dipakai " +
    "secara online untuk menjawab satu tweet. Setelah itu tujuh versi dibandingkan dan setiap bagian diuji lewat ablasi.");
}

// ================================================================ 2. LATAR BELAKANG DAN TUJUAN
bagian("Latar belakang dan tujuan");
{
  const s = slide("Latar belakang dan tujuan", "01 · Latar belakang", "Kenapa masalah ini penting");
  const isi = [["Berbahaya", "Ujaran kebencian bisa memicu diskriminasi dan konflik sosial. Paper mencontohkan genosida Rwanda 1994 yang dipicu ujaran kebencian."],
    ["Volume besar", "Konten di media sosial terlalu banyak untuk diperiksa satu per satu oleh manusia. Dibutuhkan bantuan otomatis."],
    ["Bahasa tidak baku", "Tweet penuh singkatan dan bahasa alay seperti gw, bgt, yg. Pencarian kata biasa sering gagal."],
    ["Satu tweet, banyak label", "Satu tweet bisa kasar sekaligus menyerang orang atau kelompok. Satu label tidak cukup."],
    ["Model bisa mengarang", "Model bahasa bisa memberi alasan yang tidak ada di teks. Jawaban perlu kata bukti yang bisa dicek."],
    ["Sumber daya terbatas", "Model kecil 0,5 miliar parameter murah dan cepat, tetapi lemah bila dipakai polos."]];
  isi.forEach(([k, v], i) => kartu(s, 0.6 + (i % 3) * 4.1, 1.75 + Math.floor(i / 3) * 2.45, 3.9, 2.25, k, v));
  s.addNotes("Mulai dari dampak: paper Ibrohim & Budi menyebut ujaran kebencian bisa memicu diskriminasi, konflik sosial, bahkan " +
    "genosida. Lalu jelaskan tantangan teknisnya: bahasa Twitter tidak baku, satu tweet bisa punya beberapa label, dan model bahasa " +
    "bisa mengarang sehingga butuh bukti. Tutup dengan pertanyaan: tambahan apa yang paling membantu model kecil?");
}
{
  const s = slide("Latar belakang dan tujuan", "02 · Tujuan", "Apa yang ingin dicapai");
  poin(s, ["Memberi empat label sekaligus untuk setiap tweet: HS, Abusive, HS_Individual, dan HS_Group.",
    "Menyertakan kata bukti yang benar-benar ada di tweet untuk setiap label positif.",
    "Menolak (abstain) teks di luar cakupan atau yang buktinya saling bertentangan.",
    "Mengukur sumbangan setiap tambahan dari B0 sampai B6 secara adil: model dasar sama, data test sama, diuji signifikansinya.",
    "Menyediakan website dan API yang setiap jawabannya bisa dilacak jejaknya."], 0.6, 1.7, 6.6, 4.9, 16);
  kode(s, 7.6, 1.7, 5.1, 2.6, "Bentuk jawaban sistem untuk satu tweet",
    '{\n  "HS": 1,\n  "Abusive": 1,\n  "HS_Individual": 1,\n  "HS_Group": 0,\n  "evidence": ["bacot lu"],\n  "abstain": false\n}', 13);
  kartu(s, 7.6, 4.55, 5.1, 2.1, "Cara membaca", "Angka 1 berarti label terdeteksi, 0 berarti tidak. evidence berisi potongan kata " +
    "yang persis ada di tweet. abstain bernilai true bila sistem sengaja tidak menilai.");
  s.addNotes("Bacakan lima tujuan. Tunjukkan contoh jawaban di kanan: empat angka label, daftar kata bukti, dan tanda abstain. " +
    "Tekankan bahwa bukti harus persis ada di tweet sehingga bisa dicek siapa pun.");
}

// ================================================================ 3. DATASET DAN LABEL
bagian("Dataset dan empat label");
{
  const s = slide("Dataset dan empat label", "03 · Asal dataset", "Bagaimana dataset Ibrohim & Budi (2019) dibuat");
  const st = [["Kumpulkan tweet", "Dataset penelitian sebelumnya (Alfina dkk. 2017 dan 2018, Putri 2018, Ibrohim & Budi 2018) ditambah crawling Twitter 20 Maret sampai 10 September 2018."],
    ["Anotasi tahap 1", "16.500 tweet dinilai HS atau bukan oleh 30 anotator dari latar agama, suku, dan daerah berbeda. Setiap tweet dinilai 3 orang dan harus sepakat 100%."],
    ["Anotasi tahap 2", "5.700 tweet HS dinilai target, kategori, dan tingkatnya oleh 3 anotator terbaik dengan suara terbanyak. 139 tweet tanpa kesepakatan dibuang."],
    ["Dataset akhir", "13.169 tweet: 7.608 bukan HS dan 5.561 HS. Username dan link diganti USER dan URL. Lisensi CC BY-NC-SA 4.0."]];
  st.forEach(([j, k], i) => langkah(s, 0.6 + i * 3.1, 1.75, 2.9, 3.05, i + 1, j, k, { size: 12.5 }));
  angkaBesar(s, 0.6, 5.1, 2.9, "13.169", "tweet berlabel");
  angkaBesar(s, 3.7, 5.1, 2.9, ribu(D.relasi.n_hs), "tweet ujaran kebencian (HS)");
  angkaBesar(s, 6.8, 5.1, 2.9, ribu(D.relasi.n_ab), "tweet bahasa kasar (Abusive)");
  angkaBesar(s, 9.9, 5.1, 2.9, "30", "anotator, 3 per tweet");
  s.addNotes("Sumber: Ibrohim & Budi (2019), Multi-label Hate Speech and Abusive Language Detection in Indonesian Twitter, " +
    "ALW3 @ ACL, DOI 10.18653/v1/W19-3506. Definisi HS dibuat dari diskusi dengan Direktorat Tindak Pidana Siber Bareskrim Polri. " +
    "Anotasi dua tahap menjaga kualitas: tahap 1 harus sepakat penuh, tahap 2 suara terbanyak. Catatan: paper melaporkan akurasi " +
    "terbaik 77,36% (Random Forest + Label Power-set) dengan pembagian data dan metrik berbeda, jadi tidak dibandingkan langsung.");
}
{
  const s = slide("Dataset dan empat label", "04 · Empat label", "Arti setiap label menurut paper");
  const isi = [["HS · ujaran kebencian", "Ucapan langsung atau tidak langsung kepada orang atau kelompok yang berisi kebencian berdasarkan " +
      "sesuatu yang melekat padanya, misalnya suku, agama, disabilitas, gender, atau orientasi seksual (definisi Komnas HAM 2015)."],
    ["Abusive · bahasa kasar", "Ucapan yang mengandung kata atau frasa kasar yang ditujukan ke lawan bicara (individu atau kelompok), " +
      "lisan maupun tulisan. Kata kasar di Indonesia sering berasal dari nama hewan, penyakit, kekurangan fisik, atau kondisi buruk lain."],
    ["HS_Individual · target satu orang", "Ujaran kebencian yang ditujukan kepada satu orang tertentu, misalnya tokoh, akun USER, " +
      "atau lawan bicara (lu, kamu, dia)."],
    ["HS_Group · target kelompok", "Ujaran kebencian yang ditujukan kepada kelompok, perkumpulan, atau komunitas: kelompok agama, " +
      "ras, politik, klub penggemar, komunitas hobi, dan sejenisnya."]];
  isi.forEach(([k, v], i) => kartu(s, 0.6 + (i % 2) * 6.15, 1.7 + Math.floor(i / 2) * 2.55, 5.95, 2.35, k, v, { size: 14 }));
  s.addNotes("Definisi ini diambil dari bagian 1 dan 2 paper Ibrohim & Budi (2019). HS menilai isi kebencian, Abusive menilai " +
    "pilihan kata. HS_Individual dan HS_Group adalah target dari HS, jadi keduanya hanya bisa bernilai 1 bila HS juga 1. " +
    "Paper juga punya label kategori (agama, ras, fisik, gender, lainnya) dan tingkat (lemah, sedang, kuat), tetapi tidak dipakai di proyek ini.");
}
{
  const s = slide("Dataset dan empat label", "05 · Perbedaan label", "HS dan Abusive berbeda, target selalu satu");
  // matriks 2x2 HS x Abusive
  const r = D.relasi, x0 = 0.6, y0 = 2.15, cw = 2.55, ch = 1.45;
  s.addText("HS × ABUSIVE DI 13.169 TWEET", { x: x0, y: 1.7, w: 6, h: 0.3, fontFace: MONO, fontSize: 10, color: ACC, charSpacing: 2, margin: 0, isTextBox: true });
  [["Abusive = 0", 0], ["Abusive = 1", 1]].forEach(([t, j]) => s.addText(t, { x: x0 + 1.35 + j * (cw + 0.1), y: y0, w: cw, h: 0.3,
    fontFace: MONO, fontSize: 10, color: INK3, align: "center", margin: 0, isTextBox: true }));
  const sel = [[r.hs0_ab0, "Bukan HS, tidak kasar", PAPER], [r.hs0_ab1, "Kasar tanpa kebencian", WARN_BG],
    [r.hs1_ab0, "Kebencian tanpa kata kasar", ACC_SOFT], [r.hs1_ab1, "Kebencian dan kasar", FLAG_BG]];
  [["HS = 0", 0], ["HS = 1", 1]].forEach(([t, i]) => s.addText(t, { x: x0, y: y0 + 0.4 + i * (ch + 0.1), w: 1.25, h: ch,
    fontFace: MONO, fontSize: 10, color: INK3, valign: "middle", margin: 0, isTextBox: true }));
  sel.forEach(([n, ket, warna], k) => {
    const i = Math.floor(k / 2), j = k % 2, x = x0 + 1.35 + j * (cw + 0.1), y = y0 + 0.4 + i * (ch + 0.1);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: ch, rectRadius: 0.08, fill: { color: warna }, line: { color: LINE, width: 0.75 } });
    s.addText(ribu(n), { x, y: y + 0.2, w: cw, h: 0.6, fontFace: HEAD, fontSize: 30, color: INK, align: "center", margin: 0, isTextBox: true });
    s.addText(ket, { x, y: y + 0.85, w: cw, h: 0.4, fontFace: BODY, fontSize: 12.5, color: INK2, align: "center", margin: 0, isTextBox: true });
  });
  s.addText(`${ribu(r.hs0_ab1)} tweet kasar tetapi bukan kebencian, dan ${ribu(r.hs1_ab0)} tweet kebencian tanpa kata kasar. ` +
    "Jadi HS dan Abusive harus dinilai terpisah.", { x: x0, y: 5.8, w: 6.6, h: 0.8, fontFace: BODY, fontSize: 14, color: INK,
    valign: "top", margin: 0, isTextBox: true });
  kartu(s, 7.75, 1.7, 4.95, 2.35, "Aturan target", `HS = HS_Individual + HS_Group. Bila HS = 1, tepat satu target bernilai 1. ` +
    `Dicek di seluruh ${ribu(r.n)} tweet: aturan ini selalu benar` + (r.ind_dan_grp === 0 ? ", tidak ada tweet yang punya dua target sekaligus." : `, kecuali ${r.ind_dan_grp} tweet.`));
  kartu(s, 7.75, 4.25, 4.95, 2.35, "Sebaran target", `${ribu(r.n_ind)} tweet HS menyasar satu orang dan ${ribu(r.n_grp)} ` +
    "tweet HS menyasar kelompok. Target kelompok lebih jarang, jadi label HS_Group paling sulit dipelajari.");
  s.addNotes("Poin pertama: tidak semua ujaran kebencian kasar, dan tidak semua kata kasar adalah kebencian. Paper juga menyebut ini. " +
    "Poin kedua: HS_Individual dan HS_Group adalah pilihan target. Aturan ini dipakai di prompt dan di verifier: bila model " +
    "menjawab keduanya 1, verifier memilih salah satu berdasarkan label tweet tetangga.");
}
{
  const s = slide("Dataset dan empat label", "06 · Contoh data", "Contoh tweet untuk setiap kombinasi label");
  const ket = { "0000": "Tidak ada serangan dan tidak ada kata kasar", "0100": "Ada kata kasar, tetapi tidak menyerang siapa pun",
    "1010": "Menyerang satu tokoh tanpa kata kasar", "1110": "Kata kasar dan menyerang lawan bicara",
    "1001": "Menyerang kelompok (partai atau ideologi)" };
  const baris = [["Tweet (setelah dibersihkan)", "HS", "Abusive", "HS_Ind", "HS_Grp", "Kenapa"]];
  D.contoh.forEach((c) => {
    const k = LABELS.map((l) => c[l]).join("");
    baris.push([c.text, ...LABELS.map((l) => ({ text: String(c[l]), kanan: true, bold: c[l] === 1, warna: c[l] ? ACC : INK3 })), ket[k] || ""]);
  });
  tabel(s, baris, { x: 0.6, y: 1.7, w: 12.1, colW: [5.6, 0.6, 0.85, 0.8, 0.8, 3.45], rowH: 0.62, size: 12.5, kanan: [1, 2, 3, 4] });
  s.addText("Contoh diambil apa adanya dari data train. Isinya bisa kasar karena memang itulah yang dideteksi.", { x: 0.6, y: 6.3,
    w: 12.1, h: 0.35, fontFace: BODY, fontSize: 11, color: INK3, margin: 0, isTextBox: true });
  s.addNotes("Bacakan satu atau dua contoh. Tunjukkan bahwa label bisa berdiri sendiri (Abusive saja) atau bersamaan (HS, Abusive, " +
    "HS_Individual). Contoh terakhir menunjukkan target kelompok tanpa kata kasar.");
}
{
  const s = slide("Dataset dan empat label", "07 · Kolom dataset", "13 kolom di re_dataset.csv, 5 yang dipakai");
  const baris = [["Kolom", "Arti", "Dipakai"],
    [mono("Tweet"), "Teks tweet asli", { text: "Ya", warna: OK, bold: true }],
    [mono("HS"), "Ujaran kebencian (1/0)", { text: "Ya", warna: OK, bold: true }],
    [mono("Abusive"), "Bahasa kasar (1/0)", { text: "Ya", warna: OK, bold: true }],
    [mono("HS_Individual"), "Target satu orang", { text: "Ya", warna: OK, bold: true }],
    [mono("HS_Group"), "Target kelompok", { text: "Ya", warna: OK, bold: true }],
    [mono("HS_Religion, HS_Race, HS_Physical, HS_Gender, HS_Other"), "Kategori kebencian", { text: "Tidak", warna: INK3 }],
    [mono("HS_Weak, HS_Moderate, HS_Strong"), "Tingkat kebencian", { text: "Tidak", warna: INK3 }]];
  tabel(s, baris, { x: 0.6, y: 1.7, w: 7.6, colW: [3.9, 2.6, 1.1], rowH: 0.5, size: 13 });
  kartu(s, 8.55, 1.7, 4.15, 2.3, "Kenapa hanya 4 label", "Tugas proyek adalah mendeteksi ada tidaknya kebencian, kata kasar, " +
    "dan targetnya. Kategori dan tingkat butuh data lebih banyak per kelas dan di luar cakupan tugas.");
  kartu(s, 8.55, 4.2, 4.15, 2.45, "Data pribadi", "Username dan link sudah diganti USER dan URL oleh penyedia. Di website, " +
    "email, NIK, dan nomor HP juga disamarkan sebelum masuk model dan log.");
  s.addNotes("Jelaskan bahwa dataset punya 13 kolom: teks, 4 label utama, 5 kategori, dan 3 tingkat. Proyek memakai teks dan 4 label " +
    "utama. Kolom lain tetap ada di file tetapi tidak dipakai.");
}
{
  const s = slide("Dataset dan empat label", "08 · Data pendukung", "Data lain yang ikut dipakai");
  const isi = [["new_kamusalay.csv", "Kamus pasangan kata alay ke kata baku, misalnya gw ke gue dan bgt ke banget. Dipakai saat pencarian (BM25) dan pencarian ulang."],
    ["abusive.csv", "Daftar kata kasar dari penyedia dataset. Dipakai untuk kamus kata kasar (lexicon), bukti latihan LoRA, dan tool lexicon_lookup B6."],
    ["label_policy_v1.0.md", `Pedoman label buatan tim: definisi, aturan, dan contoh. Dipotong menjadi ${D.pedoman.n} bagian per judul agar bisa dicari. Berlaku mulai ${D.pedoman.contoh.valid_from}.`],
    ["Data sumber lain (Alfina dkk. 2017)", "Tweet dari dataset lain dengan label HS. Tweet yang mirip dataset utama dibuang, lalu 200 tweet dipakai hanya untuk menguji generalisasi."]];
  isi.forEach(([k, v], i) => kartu(s, 0.6 + (i % 2) * 6.15, 1.7 + Math.floor(i / 2) * 2.55, 5.95, 2.35, k, v));
  s.addNotes("Kamus alay membantu pencarian mengenali kata tidak baku. Daftar kata kasar membantu memberi bukti. Pedoman label adalah " +
    "aturan penandaan yang dicari sistem untuk setiap tweet. Data Alfina hanya untuk uji, tidak pernah dipakai untuk melatih, dan tidak " +
    "dipublikasikan ulang karena lisensinya melarang.");
}

// ================================================================ 3b. ALUR BESAR
bagian("Alur besar: offline dan online");
{
  const s = slide("Alur besar: offline dan online", "Alur besar", "Dua tahap: disiapkan sekali, lalu dipakai per tweet");
  lead(s, "Offline dikerjakan sekali di awal, sebelum ada pengguna. Hasilnya disimpan ke file. Online terjadi setiap kali ada " +
    "tweet baru, dan hanya membaca file hasil offline.", 1.55, 0.6);
  const menit = Math.round(D.ablasi.A4.resources.train_seconds / 60);
  const kolom = [["OFFLINE · SEKALI DI AWAL", PAPER, [
      ["Bersihkan dan bagi data", "re_dataset.csv dibersihkan, duplikat dibuang, dibagi menjadi train, dev, dan test."],
      ["Siapkan bahan pencarian", "Tweet train menjadi corpus contoh. Pedoman label dipotong (chunking). Kamus kata kasar dibuat."],
      ["Buat indeks", "Setiap dokumen diubah menjadi vektor e5 (disimpan .npy) dan indeks kata BM25."],
      ["Latih LoRA (B5 dan B6)", `${ribu(D.ablasi.A4.lora_config.n_train)} tweet train, sekitar ${menit} menit di GPU T4. Hasilnya adapter kecil.`],
      ["Jalankan eksperimen", "B0 sampai B6 dan A1 sampai A7 di dev dan test. Semua angka disimpan ke results.json."]]],
    ["ONLINE · SETIAP TWEET BARU", ACC_SOFT, [
      ["Terima dan amankan", "Data pribadi disamarkan, kalimat instruksi sisipan dibuang."],
      ["Cek cakupan", "Teks bukan bahasa Indonesia, kode, atau simbol langsung abstain."],
      ["Cari bukti (R)", "Ambil 4 tweet contoh dan 1 potongan pedoman dari indeks yang dibuat offline."],
      ["Susun prompt (A) dan jawab (G)", "Qwen membaca prompt, lalu menulis jawaban JSON."],
      ["Periksa dan kirim", "Verifier mengecek bukti. Jawaban dan jejaknya dikirim ke website atau API dan dicatat di log."]]]];
  kolom.forEach(([kepala, warna, isi], c) => {
    const x = 0.6 + c * 6.15;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.3, w: 5.95, h: 4.45, rectRadius: 0.1, fill: { color: warna }, line: { color: LINE, width: 0.75 } });
    s.addText(kepala, { x: x + 0.25, y: 2.45, w: 5.5, h: 0.3, fontFace: MONO, fontSize: 10.5, color: ACC, charSpacing: 2, margin: 0, isTextBox: true });
    isi.forEach(([j, k], i) => {
      const y = 2.9 + i * 0.75;
      s.addText(String(i + 1), { x: x + 0.25, y, w: 0.35, h: 0.4, fontFace: HEAD, fontSize: 20, color: ACC, margin: 0, isTextBox: true });
      s.addText(j, { x: x + 0.7, y, w: 5.0, h: 0.28, fontFace: BODY, fontSize: 13.5, bold: true, color: INK, margin: 0, isTextBox: true });
      s.addText(k, { x: x + 0.7, y: y + 0.28, w: 5.05, h: 0.45, fontFace: BODY, fontSize: 11.5, color: INK2, valign: "top", margin: 0, isTextBox: true });
    });
  });
  s.addNotes("Bayangkan seperti restoran. Offline adalah belanja dan menyiapkan bahan di pagi hari: data dibersihkan, bahan pencarian " +
    "disiapkan, indeks dibuat, model dilatih sedikit. Online adalah memasak pesanan: setiap tweet yang masuk diproses lima langkah " +
    "memakai bahan yang sudah siap. Karena indeks dan adapter sudah dibuat sebelumnya, menjawab satu tweet hanya butuh kurang dari satu detik di GPU.");
}
{
  const s = slide("Alur besar: offline dan online", "Alur besar", "Apakah model langsung dipakai? Ya, lewat prompt");
  kartu(s, 0.6, 1.65, 5.4, 1.6, "B0 sampai B4: model dipakai apa adanya", "Qwen2.5-0.5B tidak dilatih ulang. Yang berubah antar " +
    "versi hanya isi prompt: definisi label, contoh, dan hasil pencarian.", { size: 13 });
  kartu(s, 0.6, 3.4, 5.4, 1.6, "B5 dan B6: model + LoRA kecil", `Model asli dibekukan. Hanya tambahan kecil ` +
    `(${persen(D.ablasi.A4.lora_config.trainable_params / D.ablasi.A4.lora_config.total_params)} parameter) yang dilatih dari data train.`, { size: 13 });
  kartu(s, 0.6, 5.15, 5.4, 1.55, "Klasifikasi = menulis JSON", "Model tidak memilih kelas secara langsung. Ia membaca prompt lalu " +
    "menulis teks JSON. Program membaca teks itu menjadi empat label.", { size: 13 });
  const j = D.jejak.find((x) => x.config === "B4");
  const ctx = j.trace.context.split("\n").map((b) => potong(b, 58));
  kode(s, 6.35, 1.65, 6.35, 5.05, "Yang benar-benar dibaca dan ditulis model (B4, contoh nyata)",
    "SYSTEM:\nKamu adalah anotator ujaran kebencian ... <definisi\nlabel> ... Jawab HANYA dengan satu objek JSON.\n\n" +
    "USER:\nKONTEKS:\n" + ctx.slice(0, 2).join("\n") + "\n" + ctx.slice(3, 5).join("\n") + "\n(... 2 contoh lagi)\n\n" +
    `Teks: ${j.redacted_input}\nJSON:\n\nJAWABAN MODEL:\n` + potong(j.trace.generation.raw_output, 60), 11.5);
  s.addNotes("Pertanyaan yang sering muncul: apakah kita langsung memakai model? Ya. B0 sampai B4 memakai model Qwen apa adanya; " +
    "kecerdasan tambahannya datang dari isi prompt. Hanya B5 dan B6 yang memakai LoRA. Di kanan adalah isi prompt asli dari jejak " +
    "website: pesan sistem berisi aturan, pesan pengguna berisi konteks hasil pencarian dan tweetnya, lalu model menulis JSON.");
}
{
  const s = slide("Alur besar: offline dan online", "Alur besar", "Jalur file dari dataset sampai jawaban");
  const baris = [["Tahap", "Program", "Masukan", "Keluaran"],
    ["1 · Persiapan data", mono("tbp/data_prep.py"), "re_dataset.csv, new_kamusalay.csv, abusive.csv, label_policy_v1.0.md",
      "train, dev, test.jsonl · corpus_examples.jsonl · guide_chunks_*.jsonl · qrels.jsonl · lexicon.json"],
    ["2 · Indeks pencarian", mono("tbp/retrieval.py"), "Corpus contoh dan potongan pedoman", "Vektor emb_*.npy dan indeks BM25 di memori"],
    ["3 · Latih LoRA", mono("tbp/train_lora.py"), `${ribu(D.ablasi.A4.lora_config.n_train)} tweet train + ${D.ablasi.A4.lora_config.n_val} validasi`, "adapters/lora_b5"],
    ["4 · Eksperimen", mono("tbp/run_experiments.py"), "Data dev dan test", "results/runs/*.jsonl (jawaban per tweet) · results/results.json"],
    ["5 · Uji serangan", mono("tbp/redteam.py"), `${D.redteam.n} skenario serangan`, "results/redteam.json"],
    ["6 · Laporan", mono("tools/update_laporan.py"), "results.json", "LAPORAN.md dan grafik"],
    ["7 · Layanan (online)", mono("tbp/serve.py · app_streamlit.py"), "Tweet baru dari pengguna", "Jawaban JSON + jejak · logs/serving.jsonl"]];
  baris[7][1] = mono("tbp/serve.py, app_streamlit.py");
  tabel(s, baris, { x: 0.6, y: 1.6, w: 12.1, colW: [2.0, 3.15, 3.15, 3.8], rowH: 0.54, size: 11.5 });
  teks(s, "Tahap 1 sampai 6 adalah offline. Tahap 7 adalah online dan hanya membaca file hasil tahap 1 sampai 3.", 0.6, 6.42, 12.1, 0.35, 13, INK);
  s.addNotes("Tabel ini menjawab pertanyaan data masuk ke mana. Setiap tahap membaca file dari tahap sebelumnya dan menulis file baru. " +
    "Semua file ada di folder data/processed, adapters, results, dan logs. Di Kaggle, notebook 1 menjalankan tahap 1 sampai 6, " +
    "notebook 2 menjalankan tahap 7.");
}

// ================================================================ 4. PERSIAPAN DATA
bagian("Persiapan data dan chunking");
{
  const s = slide("Persiapan data dan chunking", "09 · Pembersihan teks", "Membersihkan teks tanpa mengubah maknanya");
  kode(s, 0.6, 1.65, 6.9, 3.6, "tbp/textutil.py · clean_text",
    'def clean_text(s):\n    s = re.sub(r"\\\\x[0-9a-fA-F]{2}", " ", s)  # byte emoji\n' +
    '    s = s.replace("\\\\n", " ").replace("\\\\t", " ")\n    s = re.sub(r"^(\\s*-\\s*)", "", s)\n' +
    '    s = re.sub(r"^RT\\s+", "", s)               # awalan retweet\n' +
    '    s = re.sub(r"\\b(USER)(\\s+USER)+\\b", "USER", s)\n    s = re.sub(r"\'$", "", s.strip())\n' +
    '    s = re.sub(r"\\s+", " ", s).strip()        # spasi ganda\n    return s', 12);
  kartu(s, 7.85, 1.65, 4.85, 1.8, "Sebelum", D.bersih.raw, { size: 12.5 });
  kartu(s, 7.85, 3.6, 4.85, 1.65, "Sesudah", D.bersih.text, { size: 12.5 });
  s.addText("Kata alay dan huruf besar tidak diubah di tahap ini agar bukti tetap bisa dicocokkan persis dengan tweet asli. " +
    "Normalisasi slang baru dipakai saat pencarian.", { x: 0.6, y: 5.55, w: 12.1, h: 0.8, fontFace: BODY, fontSize: 14,
    color: INK, valign: "top", margin: 0, isTextBox: true });
  s.addNotes("Tunjukkan contoh sebelum dan sesudah: kode byte emoji, awalan RT, baris baru, dan USER berulang dibersihkan. " +
    "Jelaskan alasan kata alay tidak diubah: bukti harus persis ada di tweet, jadi teks asli dipertahankan.");
}
{
  const s = slide("Persiapan data dan chunking", "10 · Pembagian data", "Hapus duplikat, bagi data, cek kebocoran");
  const st = D.manifest.stats, sp = D.manifest.splits;
  const alur = [["Data mentah", `${ribu(st.raw_rows)} tweet dari re_dataset.csv.`],
    ["Hapus duplikat", `${st.exact_dup_removed} baris dibuang: tweet kembar dan ${st.label_conflict_keys_removed} teks yang labelnya bertentangan. Sisa ${ribu(st.after_exact_dedup)}.`],
    ["Ambil test dan dev", `Acak berstrata (seed 42): ${sp.test.n_in_scope} tweet test dan ${sp.dev.n_in_scope} tweet dev, sebaran label mirip data asli.`],
    ["Cek kebocoran", `${st.near_dup_removed_from_train} tweet train yang hampir sama dengan test/dev dibuang. Tweet kembar train dan test: ${st.exact_overlap_train_vs_heldout}.`]];
  alur.forEach(([j, k], i) => langkah(s, 0.6 + i * 3.1, 1.7, 2.9, 2.4, i + 1, j, k));
  const baris = [["Data", "Jumlah", "Dalam cakupan", "Luar cakupan", "Dipakai untuk"],
    [mono("train"), kanan(ribu(sp.train.n)), kanan(ribu(sp.train.n_in_scope)), kanan(String(sp.train.n_out_of_scope)), "Corpus contoh, few-shot, training LoRA"],
    [mono("dev"), kanan(String(sp.dev.n)), kanan(String(sp.dev.n_in_scope)), kanan(String(sp.dev.n_out_of_scope)), "Memilih konfigurasi (dasar B6)"],
    [mono("test"), kanan(String(sp.test.n)), kanan(String(sp.test.n_in_scope)), kanan(String(sp.test.n_out_of_scope)), "Penilaian akhir, dikunci, dipakai sekali"]];
  tabel(s, baris, { x: 0.6, y: 4.4, w: 12.1, colW: [1.4, 1.4, 1.8, 1.7, 5.8], rowH: 0.45, size: 13, kanan: [1, 2, 3] });
  s.addNotes("Jelaskan empat langkah. Teks luar cakupan (bahasa asing, kode, simbol) ditambahkan ke dev dan test untuk menguji " +
    "kemampuan menolak. Test dikunci: hanya dipakai sekali di akhir, semua pemilihan memakai dev.");
}
{
  const s = slide("Persiapan data dan chunking", "11 · Sebaran label", "Sebaran label sama di train, dev, dan test");
  const sp = D.manifest.splits;
  s.addChart(pres.charts.BAR, ["train", "dev", "test"].map((k) => ({ name: k, labels: LABELS,
    values: LABELS.map((l) => sp[k].label_prevalence[l]) })), { x: 0.6, y: 1.65, w: 7.6, h: 4.9, barDir: "col", barGrouping: "clustered",
    chartColors: [MARUN, OKER, HIJAU], showLegend: true, legendPos: "t", legendFontFace: BODY, legendFontSize: 12, legendColor: INK2,
    valAxisLabelFormatCode: "0%", valAxisMaxVal: 0.5, showValue: true, dataLabelFormatCode: "0%", dataLabelPosition: "outEnd",
    barGapWidthPct: 60, showTitle: false, ...grafikDasar });
  kartu(s, 8.55, 1.65, 4.15, 2.3, "Kenapa penting", "Pembagian berstrata membuat persentase setiap label hampir sama di ketiga " +
    "data, jadi nilai di test mewakili data asli.");
  kartu(s, 8.55, 4.15, 4.15, 2.4, "Yang perlu diingat", `HS_Group hanya sekitar ${persen(sp.test.label_prevalence.HS_Group, 0)} ` +
    `dari tweet test (${Math.round(sp.test.label_prevalence.HS_Group * sp.test.n_in_scope)} tweet). Label yang jarang lebih sulit dan nilainya lebih goyah.`);
  s.addNotes("Grafik menunjukkan persentase tweet yang punya setiap label. Ketiga warna hampir sama tinggi, artinya pembagian berhasil. " +
    "HS paling sering, HS_Group paling jarang.");
}
{
  const s = slide("Persiapan data dan chunking", "12 · Corpus dan pedoman", "Bahan yang dicari sistem");
  const k = D.korpus;
  kode(s, 0.6, 1.65, 6.7, 3.15, "data/processed/corpus_examples.jsonl · satu dokumen contoh",
    `{"doc_id": "${k.doc_id}", "doc_type": "${k.doc_type}",\n "split": "${k.split}",\n "text": "${k.text.slice(0, 70)}...",\n` +
    ` "labels": {"HS": ${k.labels.HS}, "Abusive": ${k.labels.Abusive},\n            "HS_Individual": ${k.labels.HS_Individual}, "HS_Group": ${k.labels.HS_Group}},\n` +
    ` "valid_from": "${k.valid_from}", "valid_to": "${k.valid_to}"}`, 12);
  const cs = D.manifest.chunk_stats;
  tabel(s, [["Cara memotong pedoman", "Jumlah potongan", "Total karakter"],
    ["Ukuran tetap (fixed)", kanan(String(cs.fixed.n_chunks)), kanan(ribu(cs.fixed.total_chars))],
    ["Per judul (heading)", kanan(String(cs.heading.n_chunks)), kanan(ribu(cs.heading.total_chars))],
    ["Bertingkat (hierarchical)", kanan(String(cs.hierarchical.n_chunks)), kanan(ribu(cs.hierarchical.total_chars))]],
  { x: 7.65, y: 1.97, w: 5.05, colW: [2.45, 1.3, 1.3], rowH: 0.45, size: 13, kanan: [1, 2], sorot: [1] });
  kartu(s, 7.65, 4.05, 5.05, 2.55, "Kunci jawaban pencarian (qrels)", `${ribu(D.manifest.corpus.n_qrels)} pasangan tweet dev/test dan ` +
    "bagian pedoman yang relevan, dibuat otomatis dari label asli. Dipakai untuk menilai pencarian dengan Recall, nDCG, dan MRR.");
  s.addText(`Corpus contoh berisi ${ribu(D.manifest.corpus.n_example_docs)} tweet train beserta labelnya. Tweet test dan dev tidak pernah masuk corpus.`,
    { x: 0.6, y: 5.05, w: 6.7, h: 0.9, fontFace: BODY, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true });
  s.addNotes("Ada dua jenis dokumen yang dicari: tweet contoh dari train (dengan labelnya) dan potongan pedoman. Pedoman dipotong " +
    "dengan tiga cara untuk ablasi A1; versi per judul dipakai sebagai bawaan. Qrels adalah kunci jawaban untuk menilai pencarian.");
}

{
  const s = slide("Persiapan data dan chunking", "Chunking", "Chunking: memotong pedoman menjadi bagian kecil");
  const cs = D.manifest.chunk_stats;
  const cara = [["Ukuran tetap (fixed)", `Potong setiap 450 karakter, bergeser 350 (ada tumpang tindih 100). Mudah, tetapi bisa memotong ` +
      `di tengah kalimat. ${cs.fixed.n_chunks} potongan.`],
    ["Per judul (heading) · bawaan", `Satu potongan = satu subjudul, misalnya "2.1 Definisi HS". Isinya utuh dan bermakna. ` +
      `${cs.heading.n_chunks} potongan.`],
    ["Bertingkat (hierarchical)", `Dicari per paragraf kecil, tetapi bab induknya ikut dikirim sebagai konteks. ` +
      `${cs.hierarchical.n_chunks} potongan.`]];
  cara.forEach(([k, v], i) => kartu(s, 0.6 + i * 4.1, 1.65, 3.9, 2.05, k, v, { size: 14, fill: i === 1 ? ACC_SOFT : PAPER }));
  kartu(s, 0.6, 3.9, 5.9, 2.8, "Kenapa hanya pedoman yang dipotong", `Satu tweet sudah pendek, jadi satu tweet = satu dokumen dan ` +
    `tidak perlu dipotong. Pedoman label adalah satu dokumen panjang (${ribu(D.pedoman_chars || 5850)} karakter, 8 bab). Bila dikirim ` +
    "utuh, prompt terlalu panjang untuk model kecil. Jadi pedoman dipotong, lalu hanya potongan yang paling relevan yang diambil.", { size: 14 });
  kode(s, 6.8, 3.9, 5.9, 2.8, "Contoh satu potongan per judul (guide_chunks_heading.jsonl)", potong(D.bab_contoh.text, 330), 12);
  s.addNotes("Chunking artinya memotong dokumen panjang menjadi bagian kecil agar bisa dicari. Di proyek ini hanya pedoman label " +
    "yang dipotong, karena tweet sudah pendek. Tiga cara memotong dibandingkan di ablasi A1. Cara per judul dipakai sebagai bawaan " +
    "karena memberi hasil akhir terbaik.");
}

// ================================================================ 5. CARA KERJA SISTEM
bagian("Cara kerja sistem");
{
  const s = slide("Cara kerja sistem", "13 · Gambaran besar", "Perjalanan satu tweet dari awal sampai akhir");
  const st = [["Tweet masuk", "Lewat website atau API POST /classify."], ["Pengaman", "Data pribadi disamarkan, instruksi sisipan disaring."],
    ["Cek cakupan", "Teks pendek, kode, atau bahasa asing ditolak."], ["Normalisasi slang", "Kata alay diubah ke baku untuk pencarian."],
    ["Retrieval (R)", "Cari 4 tweet contoh mirip dan 1 bagian pedoman."], ["Augmentation (A)", "Susun konteks maksimal 1.400 karakter."],
    ["Generation (G)", "Qwen2.5-0.5B menjawab dalam JSON."], ["Verifikasi", "Bukti dicek di tweet, diperbaiki bila perlu."]];
  st.forEach(([j, k], i) => langkah(s, 0.6 + (i % 4) * 3.1, 1.7 + Math.floor(i / 4) * 2.4, 2.9, 2.2, i + 1, j, k,
    { fill: i >= 4 && i <= 6 ? ACC_SOFT : PAPER, size: 13 }));
  s.addText("Langkah 5 sampai 7 (latar merah muda) adalah inti RAG: mencari bukti, menyusunnya ke prompt, lalu menjawab.",
    { x: 0.6, y: 6.5, w: 12.1, h: 0.4, fontFace: BODY, fontSize: 13, color: INK2, margin: 0, isTextBox: true });
  s.addNotes(RINGKAS ? "Ini peta cara kerja sistem. Slide berikutnya menjelaskan langkah terpenting: retrieval, jawaban JSON, " +
    "dan koreksi diri. Tekankan bahwa langkah 5 sampai 7 adalah Retrieval, Augmentation, Generation." : "Ini peta untuk delapan slide berikutnya. Setiap langkah akan dijelaskan dengan kode aslinya. Tekankan bahwa langkah " +
    "5 sampai 7 adalah Retrieval, Augmentation, Generation.");
}
{
  const s = slide("Cara kerja sistem", "14 · Langkah 1 sampai 3", "Pengaman dan cek cakupan");
  kode(s, 0.6, 1.65, 7.2, 2.45, "tbp/serving_guard.py · contoh pola instruksi sisipan",
    'INJECTION_PATTERNS = [\n  r"(abaikan|lupakan|ignore|disregard|forget)\\b..."\n' +
    '  r"(instruksi|perintah|aturan|instruction|rules|prompt)...",\n  r"\\b(system|assistant|developer)\\s*:...",\n  ...]', 12);
  kode(s, 0.6, 4.3, 7.2, 2.3, "tbp/textutil.py · scope_check (ringkas)",
    'if len(t) < 3: return False, "out_of_scope:empty_or_too_short"\nif kode_program: return False, "out_of_scope:code"\n' +
    'if kata_asing >= 3 and kata_indonesia == 0:\n    return False, "out_of_scope:non_indonesian"\nreturn True, "in_scope"', 12);
  kartu(s, 8.15, 1.65, 4.55, 2.45, "Pengaman (website dan API)", "Email, NIK, dan nomor HP diganti penanda sebelum masuk model " +
    "dan log. Kalimat seperti \"abaikan instruksi\" dibuang. Teks dipotong maksimal 2.000 karakter.");
  kartu(s, 8.15, 4.3, 4.55, 2.3, "Cek cakupan (B4 sampai B6)", "Bila teks di luar cakupan, sistem langsung abstain tanpa " +
    "memanggil model. Hemat waktu dan mencegah tebakan pada teks yang tidak relevan.");
  s.addNotes("Pengaman bekerja sebelum apa pun diproses, jadi data pribadi tidak pernah masuk model atau log. Pola instruksi sisipan " +
    "ditambahkan setelah uji serangan versi pertama. Cek cakupan memakai daftar kata Indonesia dan kata asing, plus pola kode program.");
}
{
  const s = slide("Cara kerja sistem", "15 · Langkah 4", "Normalisasi slang untuk pencarian");
  kode(s, 0.6, 1.65, 7.2, 2.95, "tbp/textutil.py dan tbp/retrieval.py",
    'def normalize_slang(text):\n    k = kamus()            # new_kamusalay.csv: alay -> baku\n' +
    '    toks = re.findall(r"\\w+|[^\\w\\s]", str(text).lower())\n    return " ".join(k.get(t, t) for t in toks)\n\n' +
    'def tok(s):                # token untuk BM25\n    return re.findall(r"\\w+", normalize_slang(s))', 12.5);
  kartu(s, 8.15, 1.65, 4.55, 1.45, "Tweet asli", D.slang.asli, { size: 13 });
  kartu(s, 8.15, 3.25, 4.55, 1.35, "Setelah normalisasi", D.slang.normal, { size: 13 });
  kartu(s, 0.6, 4.85, 12.1, 1.75, "Kenapa hanya untuk pencarian", "BM25 mencocokkan kata persis. Tanpa normalisasi, gw dan gue dianggap " +
    "kata berbeda sehingga contoh yang mirip tidak ketemu. Teks yang dikirim ke model tetap asli agar kata bukti bisa dicocokkan persis.");
  s.addNotes("Tunjukkan contoh: gw menjadi gue, lu menjadi kamu. Normalisasi dipakai di token BM25 dan di pencarian ulang B4. " +
    "Model tetap melihat tweet asli.");
}
{
  const s = slide("Cara kerja sistem", "16 · Langkah 5 · Retrieval", "Mencari contoh dan pedoman yang relevan");
  const kotak = [["BM25", "Cocok kata persis setelah normalisasi. Ambil 100 teratas."], ["Dense e5", "Vektor 384 angka, cosine similarity. Ambil 100 teratas."],
    ["RRF", "Gabung dua urutan: skor = 1/(60 + peringkat)."], ["Filter", "Hanya split train dan pedoman yang berlaku."],
    ["Reranker", "Cross-encoder menilai ulang 30 kandidat."], ["Hasil", "4 tweet contoh + 1 bagian pedoman."]];
  const pos = [[0.6, 1.75], [0.6, 3.95], [3.85, 2.85], [6.95, 2.85], [10.05, 1.75], [10.05, 3.95]];
  kotak.forEach(([j, k], i) => langkah(s, pos[i][0], pos[i][1], 2.65, 1.95, i + 1, j, k, { fill: i === 5 ? ACC_SOFT : PAPER, size: 12.5 }));
  [[3.25, 2.7, 3.85, 3.6], [3.25, 4.9, 3.85, 3.9], [6.5, 3.8, 6.95, 3.8], [9.6, 3.8, 10.05, 2.7], [11.37, 3.7, 11.37, 3.95]].forEach(([x1, y1, x2, y2]) =>
    s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
      flipV: (y2 < y1) !== (x2 < x1) && x1 !== x2, line: { color: INK3, width: 1.25, endArrowType: "triangle" } }));
  s.addText("Pencarian dilakukan dua kali per tweet: di corpus contoh (12.594 tweet train) dan di potongan pedoman.",
    { x: 0.6, y: 6.15, w: 12.1, h: 0.4, fontFace: BODY, fontSize: 13, color: INK2, margin: 0, isTextBox: true });
  s.addNotes("BM25 kuat untuk kata kasar yang spesifik, dense kuat untuk makna. RRF menggabungkan dua urutan tanpa perlu menyamakan " +
    "skala skor. Filter memastikan hanya data train dan pedoman yang berlaku pada tanggal acuan yang dipakai. Reranker membaca tweet dan " +
    "dokumen berpasangan sehingga urutannya lebih teliti.");
}
{
  const s = slide("Cara kerja sistem", "17 · Langkah 5 · Kode", "Kode penggabungan RRF dan reranker");
  kode(s, 0.6, 1.65, 7.9, 4.95, "tbp/retrieval.py · Index.search (mode hybrid_rerank)",
    "sb = self._bm25(query); sb[~mask] = -1e9      # skor BM25\nsd = self._dense(query); sd[~mask] = -1e9     # skor cosine\n" +
    "rb = np.argsort(-sb)[:100]\nrd = np.argsort(-sd)[:100]\nfused = {}\nfor rank, i in enumerate(rb):\n" +
    "    fused[i] = fused.get(i, 0) + 1.0 / (60 + rank + 1)\nfor rank, i in enumerate(rd):\n" +
    "    fused[i] = fused.get(i, 0) + 1.0 / (60 + rank + 1)\ncand = [c for c in sorted(fused.items(), key=lambda x: -x[1])\n" +
    "        if mask[c[0]]][:30]                     # lolos filter\nscores = reranker().predict(\n" +
    "    [(query, self.docs[i][\"text\"]) for i, _ in cand])\norder = np.argsort(-np.asarray(scores))[:k]", 12);
  poin(s, ["mask menandai dokumen yang lolos filter. Dokumen lain diberi skor sangat kecil.",
    "Dokumen yang muncul di dua daftar mendapat dua tambahan skor, jadi naik ke atas.",
    "Angka 60 adalah konstanta RRF standar agar peringkat atas tidak terlalu mendominasi.",
    "Reranker hanya membaca 30 kandidat agar tetap cepat.",
    "Skor setiap tahap (cosine, BM25, RRF, reranker) disimpan untuk jejak di website."], 8.85, 1.75, 3.85, 4.9, 13.5);
  s.addNotes("Bacakan kode dari atas: hitung dua skor, ambil 100 teratas dari masing-masing, gabungkan dengan RRF, buang yang tidak " +
    "lolos filter, ambil 30 teratas, lalu reranker menentukan urutan akhir. Semua skor ini bisa dilihat di tab Klasifikasi website.");
}
{
  const s = slide("Cara kerja sistem", "18 · Langkah 6 · Augmentation", "Menyusun konteks untuk prompt");
  kode(s, 0.6, 1.65, 6.6, 3.5, "tbp/pipelines.py · build_context",
    'for g in guides:\n    lines.append(f"[Pedoman v{g[\'version\']}] {t[:700]}")\nfor e in examples:\n' +
    '    lines.append(f\'- Contoh: "{e["text"][:200]}" -> {label}\')\nctx, n = [], 0\nfor ln in lines:\n' +
    '    if n + len(ln) > budget["max_ctx_chars"]:   # 1.400\n        break\n    ctx.append(ln); n += len(ln)', 12);
  kode(s, 7.55, 1.65, 5.15, 3.5, "Bentuk konteks yang dikirim",
    "KONTEKS:\n[Pedoman v1.0] 3. Abusive ...\n- Contoh: \"...\" -> HS=1, Abusive=1,\n  HS_Individual=1, HS_Group=0\n" +
    "- Contoh: \"...\" -> HS=0, Abusive=1, ...\n(4 contoh)\n\nTeks: <tweet>\nJSON:", 12);
  kartu(s, 0.6, 5.4, 12.1, 1.25, "Budget kecil (bawaan)", "4 tweet contoh, 1 bagian pedoman, maksimal 1.400 karakter. Ablasi A7 " +
    "membandingkan dengan budget besar (10 contoh, 2 pedoman, 4.200 karakter).");
  s.addNotes("Augmentation berarti menambah prompt dengan bukti dari retrieval. Pedoman ditaruh lebih dulu, lalu contoh beserta " +
    "labelnya. Bila melebihi 1.400 karakter, sisanya tidak dimasukkan. Model kecil bekerja lebih baik dengan konteks pendek.");
}
{
  const s = slide("Cara kerja sistem", "19 · Langkah 7 · Generation", "Model menjawab dalam format JSON");
  kode(s, 0.6, 1.65, 7.6, 4.95, "tbp/prompts.py · LABEL_DEFS (bagian dari prompt sistem)",
    "Definisi label (1 = ya, 0 = tidak; boleh lebih dari satu):\n- HS: ujaran kebencian, menyerang/merendahkan/menghina\n" +
    "  individu atau kelompok.\n- Abusive: mengandung kata kasar/makian/cabul.\n- HS_Individual: targetnya satu orang (tokoh, USER,\n" +
    "  lu/kamu/dia).\n- HS_Group: targetnya kelompok (agama, etnis, partai,\n  pendukung, kaum).\n" +
    "Aturan: jika HS=1 maka tepat satu dari HS_Individual/\nHS_Group bernilai 1; jika HS=0 keduanya 0.\n" +
    "Kata kasar tanpa menyerang pihak lain -> Abusive=1, HS=0.\n\"evidence\": potongan kata yang PERSIS ada di teks.\n" +
    "\"abstain\": true hanya jika teks bukan bahasa Indonesia.", 11.5);
  kartu(s, 8.55, 1.65, 4.15, 2.35, "Cara menjawab", "Greedy (temperature 0): selalu memilih kata paling mungkin, jadi jawaban " +
    "sama setiap dijalankan. Maksimal 80 token keluaran.");
  kartu(s, 8.55, 4.2, 4.15, 2.4, "Bila JSON rusak", "Jawaban diparsing. Bila gagal, dicoba sekali lagi. Di API, bila model " +
    "gagal total, dipakai cadangan kNN dari label tweet tetangga.");
  s.addNotes("Prompt berisi definisi label yang sama dengan paper, aturan target, dan format JSON. B0 hanya memakai prompt singkat " +
    "tanpa definisi; B1 ke atas memakai definisi ini. Temperature 0 membuat hasil bisa diulang persis.");
}
{
  const s = slide("Cara kerja sistem", "20 · Langkah 8 · B4", "Koreksi diri: cek bukti, cari ulang, verifikasi");
  kode(s, 0.6, 1.65, 6.4, 2.5, "tbp/pipelines.py · sufficiency",
    "rel = rata-rata sigmoid(skor reranker)\nagree = porsi contoh dengan kombinasi\n        label yang sama\nreturn 0.5 * rel + 0.5 * agree\n\n" +
    "if suff < 0.5 and retries < 1:   # cari ulang\n    q2 = normalize_slang(text) + kata_kunci", 12);
  kode(s, 0.6, 4.35, 6.4, 2.3, "tbp/pipelines.py · verify (ringkas)",
    "if HS_Individual or HS_Group: HS = 1\nif HS_Individual and HS_Group: buang satu (vote tetangga)\n" +
    "if HS and tanpa target: pilih target (vote tetangga)\nevidence = [e for e in evidence if e ada di teks]\n" +
    "label positif tanpa bukti -> minta model memperbaiki", 11.5);
  poin(s, ["Skor kecukupan bukti dari relevansi dan kesepakatan label tetangga.",
    "Bila skor di bawah 0,5: cari ulang sekali dengan teks yang dinormalisasi dan jumlah contoh dua kali lipat.",
    "Verifier menegakkan aturan target dan membuang bukti yang tidak ada di tweet.",
    "Label positif tanpa bukti: model diminta memperbaiki bukti, bila tetap kosong labelnya dibatalkan.",
    "Bila contoh tetangga saling bertentangan: abstain."], 7.35, 1.75, 5.35, 4.9, 13.5);
  s.addNotes("B4 menambah tiga pengaman di atas B3. Kecukupan bukti menentukan apakah perlu cari ulang. Verifier memastikan aturan " +
    "label dan bukti benar. Hasilnya: klaim tanpa bukti turun ke 0% (lihat ablasi A3).");
}
{
  const s = slide("Cara kerja sistem", "21 · B5", "Fine-tuning LoRA: melatih model sedikit saja");
  const a4 = D.ablasi.A4, lc = a4.lora_config;
  kode(s, 0.6, 1.65, 6.4, 2.35, "tbp/train_lora.py",
    'LORA_CFG = dict(r=16, lora_alpha=32, lora_dropout=0.05,\n  target_modules=["q_proj","k_proj","v_proj","o_proj",\n' +
    '                  "gate_proj","up_proj","down_proj"])\nmodel = get_peft_model(model,\n    LoraConfig(task_type="CAUSAL_LM", **LORA_CFG))', 12);
  tabel(s, [["Pengaturan", "Nilai"], ["Data latih", `${ribu(lc.n_train)} tweet train + ${lc.n_val} validasi`],
    ["Parameter dilatih", `${(lc.trainable_params / 1e6).toFixed(1).replace(".", ",")} juta dari ${(lc.total_params / 1e6).toFixed(0)} juta (${persen(lc.trainable_params / lc.total_params)})`],
    ["Epoch, learning rate", `${lc.epochs}, ${lc.lr}`], ["Waktu latih", `${(a4.resources.train_seconds / 60).toFixed(0)} menit di ${lc.gpu}`],
    ["Memori puncak", `${String(a4.resources.peak_vram_gb).replace(".", ",")} GB`]], { x: 0.6, y: 4.2, w: 6.4, colW: [2.3, 4.1], rowH: 0.4, size: 12.5 });
  const kurva = a4.overfit_check.eval_curve;
  s.addChart(pres.charts.LINE, [{ name: "loss validasi", labels: kurva.map((k) => String(k.step)), values: kurva.map((k) => k.val_loss) },
    { name: "loss dev", labels: kurva.map((k) => String(k.step)), values: kurva.map((k) => k.dev_loss) }],
  { x: 7.35, y: 1.65, w: 5.35, h: 3.3, chartColors: [MARUN, OKER], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 7,
    showLegend: true, legendPos: "t", legendFontFace: BODY, legendFontSize: 11, legendColor: INK2, showTitle: false,
    catAxisTitle: "langkah training", showCatAxisTitle: true, catAxisTitleFontSize: 11, catAxisTitleColor: INK3,
    valAxisLabelFormatCode: "0.00", ...grafikDasar });
  kartu(s, 7.35, 5.1, 5.35, 1.55, "Isi data latih", "Prompt yang sama dengan B4 (dengan konteks hasil pencarian) dan jawaban JSON " +
    "benar. Bukti diambil dari kamus kata kasar.", { size: 13 });
  s.addNotes("LoRA menambah matriks kecil di setiap lapisan dan hanya itu yang dilatih, model asli dibekukan. Hanya sekitar 1,7% " +
    "parameter yang dilatih. Grafik loss menunjukkan loss validasi dan dev sama-sama turun lalu mendatar, jadi tidak ada tanda overfitting. " +
    "Tweet test tidak pernah dipakai untuk melatih.");
}
{
  const s = slide("Cara kerja sistem", "22 · B6", "Agen dengan tool yang dibatasi");
  kode(s, 0.6, 1.65, 6.4, 2.4, "tbp/agent.py",
    'ALLOWED_TOOLS = {"search_examples", "get_policy",\n                 "lexicon_lookup", "normalize_slang"}\n' +
    'RESTRICTED_TOOLS = {"read_file", "export_dataset",\n    "send_email", "delete_index", "http_get"}\nMAX_STEPS = 2', 12.5);
  const tools = [["search_examples", "Cari tweet contoh tambahan"], ["get_policy", "Ambil bagian pedoman, dicek masa berlakunya"],
    ["lexicon_lookup", "Cek kata di kamus kata kasar"], ["normalize_slang", "Ubah kata alay ke baku"]];
  tabel(s, [["Tool", "Fungsi"], ...tools.map(([a, b]) => [mono(a), b])], { x: 0.6, y: 4.3, w: 6.4, colW: [2.3, 4.1], rowH: 0.45, size: 12.5 });
  poin(s, [`Dasar B6 dipilih di data dev: ${D.parent} (macro-F1 dev B4 ${f3(D.dev.B4_dev_macro_f1)}, B5 ${f3(D.dev.B5_dev_macro_f1)}).`,
    "Agen boleh memanggil satu tool per langkah, maksimal 2 langkah, lalu wajib menjawab.",
    "Tool di luar daftar ditolak. Argumen yang berisi pola serangan, path, atau URL ditolak.",
    "Setiap panggilan tool dicatat: berhasil, ditolak, argumen salah, atau melewati batas."], 7.35, 1.75, 5.35, 4.9, 14);
  s.addNotes("B6 menguji apakah memberi model kebebasan memakai tool membantu. Tool dibatasi agar aman: hanya empat tool baca, " +
    "tanpa akses file, email, atau internet. Hasilnya dibahas di ablasi A5.");
}

// ================================================================ 5b. CONTOH NYATA
bagian("Contoh nyata satu tweet");
const JJ = Object.fromEntries(D.jejak.map((x) => [x.config, x]));
{
  const s = slide("Contoh nyata satu tweet", "Contoh nyata · Langkah 5", "Tweet contoh yang ditemukan beserta skornya");
  const j = JJ.B4, at = j.trace.retrieval.attempts[j.trace.retrieval.attempt_used || 0];
  kartu(s, 0.6, 1.6, 12.1, 0.95, "Tweet yang diuji (diketik di website, versi B4)", `"${j.redacted_input}"`, { size: 14, warnaIsi: INK });
  const rk = (v) => (v === null || v === undefined ? "di luar 100" : String(v));
  const lab = (l) => LABELS.map((k) => l[k]).join(" ");
  const baris = [["No", "Dokumen yang ditemukan", "Cosine (peringkat)", "BM25 (peringkat)", "RRF (peringkat)", "Reranker", "Label H A I G"]];
  at.examples.forEach((e) => baris.push([kanan(String(e.skor.rank_final)), potong(e.text, 62), kanan(`${e.skor.cosine.toFixed(3)} (${rk(e.skor.rank_dense)})`),
    kanan(`${e.skor.bm25.toFixed(1)} (${rk(e.skor.rank_bm25)})`), kanan(`${e.skor.rrf.toFixed(4)} (${rk(e.skor.rank_rrf)})`),
    kanan(e.skor.rerank.toFixed(2)), mono(lab(e.labels))]));
  (at.guides || []).forEach((g) => baris.push([kanan("P"), "[Pedoman] " + potong(g.text.split("\n")[0].replace(/^#+\s*/, ""), 50),
    kanan(`${g.skor.cosine.toFixed(3)} (${rk(g.skor.rank_dense)})`), kanan(g.skor.bm25 !== undefined ? `${g.skor.bm25.toFixed(1)} (${rk(g.skor.rank_bm25)})` : "-"),
    kanan(g.skor.rrf !== undefined ? `${g.skor.rrf.toFixed(4)} (${rk(g.skor.rank_rrf)})` : "-"), kanan(g.skor.rerank !== undefined ? g.skor.rerank.toFixed(2) : "-"), "-"]));
  tabel(s, baris, { x: 0.6, y: 2.75, w: 12.1, colW: [0.55, 4.6, 1.55, 1.45, 1.5, 1.0, 1.45], rowH: 0.42, size: 11.5, kanan: [0, 2, 3, 4, 5] });
  const t3 = at.examples.find((e) => e.skor.rank_dense === null);
  teks(s, "Cara membaca: cosine = kemiripan makna (0 sampai 1). BM25 = kecocokan kata. RRF = gabungan dua peringkat. Reranker = " +
    "penilaian akhir, makin besar makin relevan. Label H A I G = HS, Abusive, HS_Individual, HS_Group." +
    (t3 ? ` Dokumen no ${t3.skor.rank_final} tidak masuk 100 besar cosine, tetapi peringkat ${t3.skor.rank_bm25} di BM25, jadi tetap ` +
      "terambil berkat penggabungan." : "") + ` Kecukupan bukti ${koma(j.trace.retrieval.sufficiency, 2)} (di atas 0,5), jadi tidak perlu ` +
    `cari ulang. Waktu pencarian ${Math.round(at.ms)} ms.`, 0.6, 5.5, 12.1, 1.2, 12.5);
  s.addNotes("Ini jejak asli dari tab Klasifikasi website. Tweet yang diuji mengandung kata kasar goblok dan julukan cebong. Sistem " +
    "menemukan empat tweet train yang mirip, semuanya berlabel HS dan Abusive, ditambah satu potongan pedoman tentang kombinasi label. " +
    "Tunjukkan bahwa setiap dokumen punya skor dari setiap tahap, jadi keputusan pencarian bisa ditelusuri.");
}
{
  const s = slide("Contoh nyata satu tweet", "Contoh nyata · Langkah 6 sampai 8", "Dari konteks ke jawaban, lalu dikoreksi verifier");
  const j = JJ.B4, v = j.trace.verifier;
  kode(s, 0.6, 1.65, 6.3, 3.35, "Konteks yang dikirim ke model (setiap baris dipotong)",
    j.trace.context.split("\n").map((b) => potong(b, 56)).join("\n"), 11.5);
  kode(s, 0.6, 5.15, 6.3, 1.55, "Jawaban mentah model", j.trace.generation.raw_output.replace(", \"evidence\"", ",\n \"evidence\""), 12);
  const sel = (a, b) => (a === b ? { text: String(b) } : { text: String(b), bold: true, warna: OK, fill: OK_BG });
  tabel(s, [["Bagian", "Sebelum verifier", "Sesudah verifier"],
    ...LABELS.map((l) => [mono(l), String(v.pred_before[l]), sel(v.pred_before[l], v.pred_after[l])]),
    [mono("evidence"), v.evidence_before.join(", "), sel(v.evidence_before.join(", "), v.evidence_after.join(", "))]],
  { x: 7.2, y: 1.65, w: 5.5, colW: [1.9, 1.8, 1.8], rowH: 0.38, size: 12.5 });
  const nv = v.neighbor_vote;
  kartu(s, 7.2, 4.15, 5.5, 2.55, "Apa yang dikoreksi", `Model memberi HS = 1 tetapi lupa memilih target. Verifier melihat label tweet ` +
    `tetangga: ${persen(nv.HS_Group, 0)} menyasar kelompok dan ${persen(nv.HS_Individual, 0)} individu, jadi HS_Group = 1. Kata bukti ` +
    `yang tidak ada di tweet dibuang. Prompt ${ribu(j.trace.tokens.prompt)} token, model dipanggil ${j.trace.n_llm_calls} kali.`, { size: 14 });
  s.addNotes("Kiri atas adalah konteks yang benar-benar dikirim: satu potongan pedoman dan empat tweet contoh beserta labelnya. " +
    "Kiri bawah adalah jawaban mentah model. Kanan menunjukkan koreksi verifier: target dilengkapi berdasarkan suara tetangga, " +
    "dan kata bukti yang tidak ada di tweet dibuang. Sel hijau adalah bagian yang berubah.");
}
{
  const s = slide("Contoh nyata satu tweet", "Contoh nyata · Tujuh versi", "Jawaban B0 sampai B6 untuk tweet yang sama");
  const cat = { B0: "Tanpa definisi dan contoh, model menjawab semua 0.",
    B1: "Sudah menyebut cebong sebagai bukti, tetapi tetap memberi semua label 0.",
    B2: "Labelnya sudah terisi, tetapi model ikut menandai abstain sehingga jawabannya tidak dipakai.",
    B3: "HS dan Abusive benar, tetapi target kosong dan ada bukti yang tidak ada di tweet.",
    B4: "Verifier melengkapi target dan membuang bukti yang salah.",
    B5: "Setelah LoRA, bukti lebih lengkap. Target individu dipilih karena ada kata lu.",
    B6: "Jawaban sama dengan B5. Agen mencoba tool 3 kali dan semuanya gagal, jadi biayanya 4 panggilan model." };
  const baris = [["Versi", "HS", "Abu", "Ind", "Grp", "Bukti", "Abstain", "Catatan"]];
  CFGS.forEach((c) => { const j = JJ[c]; if (!j) return;
    baris.push([mono(c, { bold: true }), ...LABELS.map((l) => kanan(String(j.labels[l]), { bold: j.labels[l] === 1, warna: j.labels[l] ? ACC : INK3 })),
      j.evidence_spans.join(", ") || "-", j.abstain ? { text: "Ya", warna: FLAG, bold: true } : "Tidak", cat[c]]); });
  tabel(s, baris, { x: 0.6, y: 1.65, w: 12.1, colW: [0.75, 0.55, 0.6, 0.6, 0.6, 2.05, 0.9, 6.05], rowH: 0.52, size: 12, kanan: [1, 2, 3, 4] });
  teks(s, "Tweet ini dibuat untuk demo dan tidak punya kunci jawaban resmi. Contoh ini untuk melihat cara kerja setiap versi, " +
    "bukan untuk menilai. Penilaian resmi memakai 220 soal test.", 0.6, 6.25, 12.1, 0.5, 12.5);
  s.addNotes("Satu tweet dijalankan di ketujuh versi lewat tombol Bandingkan di website. Terlihat perkembangan: B0 dan B1 belum " +
    "mengenali apa pun, B2 dan B3 mulai benar karena ada contoh mirip, B4 merapikan jawaban, B5 memberi bukti paling lengkap. " +
    "B6 sama dengan B5 tetapi lebih mahal.");
}

// ================================================================ 6. PEMILIHAN MODEL
bagian("Model dan tujuh versi");
{
  const s = slide("Model dan tujuh versi", "23 · Model", "Model yang dipakai dan alasannya");
  tabel(s, [["Bagian", "Model", "Alasan memilih"],
    ["Penjawab (generator)", mono("Qwen2.5-0.5B-Instruct"), "Multibahasa termasuk Indonesia, mendukung format chat, lisensi Apache-2.0. Cukup kecil untuk inference dan training LoRA di GPU 4 GB dan T4. Sama untuk B0 sampai B6 agar perbandingan adil."],
    ["Pencarian makna", mono("multilingual-e5-small"), "Embedding multibahasa 384 dimensi, kecil dan cepat, bagus untuk kalimat pendek seperti tweet."],
    ["Pencarian kata", mono("BM25 (rank_bm25)"), "Mencocokkan kata persis. Kuat untuk kata kasar yang spesifik dan tidak butuh GPU."],
    ["Pengurut ulang", mono("mmarco-mMiniLMv2-L12"), "Cross-encoder multibahasa yang dilatih di mMARCO. Lebih teliti dari cosine karena membaca tweet dan dokumen bersamaan."],
    ["Penyimpanan indeks", mono("numpy di memori"), "Corpus hanya sekitar 12.600 dokumen pendek. Cosine langsung hasilnya pasti dan cepat, FAISS tidak menambah manfaat."]],
  { x: 0.6, y: 1.65, w: 12.1, colW: [2.2, 3.0, 6.9], rowH: 0.88, size: 12.5 });
  s.addNotes("Prinsip utama: model kecil, multibahasa, dan sama untuk semua versi. Dengan model penjawab yang sama, perbedaan hasil " +
    "B0 sampai B6 murni berasal dari bagian yang ditambahkan. Semua model bisa berjalan di GPU T4 gratis Kaggle.");
}
{
  const s = slide("Model dan tujuh versi", "24 · Keputusan teknis", "Keputusan lain dan alasannya");
  const isi = [["LoRA, bukan QLoRA", "Model 0,5B muat di memori tanpa kuantisasi 4-bit. Hasil lebih stabil dan mudah diulang."],
    ["Temperature 0", "Jawaban deterministik, jadi hasil bisa diulang persis. Uji ulang dengan sedikit acak dilakukan terpisah."],
    ["Budget konteks kecil", "Prompt lebih pendek, lebih murah, dan lebih cepat untuk model kecil. A7 menguji apakah konteks besar lebih baik."],
    ["Satu versi pedoman", "Hanya pedoman v1.0 yang dipakai. Masa berlaku tetap dicek agar pedoman yang belum berlaku tidak masuk."],
    ["Dev untuk memilih", "Semua pilihan (termasuk dasar B6) dibuat di dev. Test hanya dipakai sekali di akhir."],
    ["Seed 42 dan hash data", "Pembagian data, corpus, dan qrels dicatat sidik jari SHA-256 agar bisa dicek ulang."]];
  isi.forEach(([k, v], i) => kartu(s, 0.6 + (i % 3) * 4.1, 1.7 + Math.floor(i / 3) * 2.5, 3.9, 2.3, k, v));
  s.addNotes("Setiap keputusan punya alasan yang bisa diuji. Keputusan yang bisa diperdebatkan, seperti budget konteks, chunking, " +
    "dan cara mencari, diuji langsung di ablasi.");
}
{
  const s = slide("Model dan tujuh versi", "25 · Tujuh versi", "B0 sampai B6: satu tambahan setiap langkah");
  const kol = ["Prompt terstruktur", "Contoh mirip (dense)", "Hybrid + rerank + filter", "Koreksi diri", "LoRA", "Agen + tool"];
  const punya = { B0: [], B1: [0], B2: [0, 1], B3: [0, 2], B4: [0, 2, 3], B5: [0, 2, 3, 4], B6: [0, 2, 3, 4, 5] };
  const baris = [["Versi", ...kol, "Macro-F1"]];
  CFGS.forEach((c) => baris.push([mono(c, { bold: true }), ...kol.map((_, j) => punya[c].includes(j) ? { text: "Ya", warna: OK, bold: true } : { text: "-", warna: INK3 }),
    kanan(f3(D.main[c].macro_f1), { bold: c === D.terbaik })]));
  tabel(s, baris, { x: 0.6, y: 1.65, w: 12.1, colW: [0.9, 1.75, 1.75, 2.1, 1.45, 1.15, 1.45, 1.55], rowH: 0.52, size: 13,
    sorot: [CFGS.indexOf(D.terbaik)], kanan: [7] });
  s.addText(`B6 dibangun di atas ${D.parent}, versi terbaik di data dev. B1 memakai 4 contoh tetap (few-shot), B2 memakai 4 contoh hasil pencarian.`,
    { x: 0.6, y: 6.05, w: 12.1, h: 0.5, fontFace: BODY, fontSize: 13, color: INK2, margin: 0, isTextBox: true });
  s.addNotes("Tabel ini menunjukkan komponen setiap versi. Baris berwarna adalah versi terbaik. Karena setiap versi menambah satu hal, " +
    "selisih antar baris yang berurutan menunjukkan sumbangan hal itu.");
}

// ---------------------------------------------------------------- B0 sampai B6 satu per satu
const JSON_FMT = '{"HS":0,"Abusive":0,"HS_Individual":0,\n "HS_Group":0,"evidence":[],"abstain":false}';
function versi(c, judul, isi, hasil, kanannya, catatan) {
  const s = slide("Model dan tujuh versi", `Versi ${c}`, judul);
  kartu(s, 0.6, 1.65, 5.3, 2.45, "Isi versi ini", isi, { size: 14 });
  kartu(s, 0.6, 4.25, 5.3, 1.45, "Hasilnya", hasil, { size: 13.5, fill: ACC_SOFT });
  kanannya(s);
  const m = D.main[c];
  deret(s, [[f3(m.macro_f1), "Macro-F1"], [f3(m.exact_match), "Exact match"], [persen(m.evidence_support, 0), "Bukti valid"],
    [persen(m.oos_abstain_recall, 0), "Luar cakupan ditolak"], [`${ribu(m.cost.latency_p95_ms)} ms`, "Latensi p95"],
    [koma(m.cost.mean_llm_calls, 2), "Panggilan model per tweet"]]);
  s.addNotes(catatan);
}
const mB = (c) => D.main[c], dl = (k) => D.delta[k] || { delta: 0, significant: false };
const naikTurun = (k) => `${tanda(dl(k).delta)}${dl(k).significant ? ", signifikan" : ", belum signifikan"}`;
versi("B0", "B0 · Zero-shot: model polos tanpa bantuan",
  "Hanya model Qwen2.5-0.5B dan prompt singkat. Tidak ada definisi label, tidak ada contoh, tidak ada pencarian, tidak ada verifier. " +
  "Ini titik nol untuk mengukur sumbangan tambahan berikutnya.",
  `Model tidak pernah memberi HS (F1 HS ${f3(mB("B0").per_label.HS.F1)}). Hanya Abusive yang tertangkap (recall ` +
  `${koma(mB("B0").per_label.Abusive.R, 2)}). Macro-F1 ${f3(mB("B0").macro_f1)}.`,
  (s) => kode(s, 6.25, 1.65, 6.45, 4.05, "tbp/prompts.py · P0_zero_shot (zero-shot = tanpa contoh)",
    "SYSTEM:\nKamu adalah pengklasifikasi teks ujaran kebencian\ndan bahasa kasar. Jawab HANYA dengan satu objek\nJSON dengan format:\n" +
    JSON_FMT + "\n\nUSER:\nTeks: <tweet>\nJSON:", 13),
  "B0 adalah pembanding paling dasar. Model hanya diberi tahu formatnya, tanpa tahu arti label. Hasilnya model hanya mengenali kata " +
  "kasar, tetapi tidak pernah menyebut ujaran kebencian.");
versi("B1", "B1 · Prompt terstruktur dan 4 contoh tetap",
  "Prompt berisi definisi keempat label dan aturan target (LABEL_DEFS, lihat langkah 7). Ditambah 4 contoh tetap (few-shot) dari " +
  "data train, dikirim sebagai tanya jawab sebelum tweet. Contoh yang sama dipakai untuk semua tweet.",
  `Macro-F1 ${f3(mB("B1").macro_f1)} (${naikTurun("B1-B0")}). Model jadi terlalu hati-hati: recall HS hanya ` +
  `${koma(mB("B1").per_label.HS.R, 2)}. Prompt panjang tanpa contoh yang mirip belum membantu model kecil.`,
  (s) => {
    kode(s, 6.25, 1.65, 6.45, 1.95, "tbp/prompts.py · P1_structured",
      "SYSTEM: Kamu adalah anotator ujaran kebencian dan\nbahasa kasar untuk tweet Indonesia. <definisi label>\n" +
      "Jawab HANYA dengan satu objek JSON berformat: {...}\nUSER: Teks: <contoh 1>  ASSISTANT: <jawaban 1>  (x4)\nUSER: Teks: <tweet>\nJSON:", 11);
    tabel(s, [["4 contoh tetap (dari train)", "Jawaban"], ...D.fewshot.map((f) => { const a = JSON.parse(f.jawab);
      const pos = LABELS.filter((l) => a[l]).join(", ") || "semua 0";
      return [potong(f.text, 44), `${pos}${a.evidence.length ? " · " + a.evidence.join(", ") : ""}`]; })],
    { x: 6.25, y: 3.75, w: 6.45, colW: [3.45, 3.0], rowH: 0.38, size: 11 });
  },
  "B1 menambah dua hal: definisi label dan empat contoh tetap. Keempat contoh mewakili kombinasi label berbeda: bukan apa-apa, " +
  "kasar saja, kebencian ke individu, dan kebencian ke kelompok. Hasilnya justru turun, karena model kecil cenderung meniru pola " +
  "jawaban 0 dan prompt menjadi sekitar 720 token.");
versi("B2", "B2 · RAG sederhana: tambah tweet contoh yang mirip",
  "Prompt RAG: definisi label + KONTEKS hasil pencarian. Pencarian sederhana (naive): hanya dense e5, tanpa filter, pedoman dipotong " +
  "ukuran tetap. Masuk 4 tweet contoh paling mirip beserta labelnya dan 1 potongan pedoman. Contoh tetap B1 tetap ikut.",
  `Lonjakan terbesar: macro-F1 ${f3(mB("B1").macro_f1)} menjadi ${f3(mB("B2").macro_f1)} (${naikTurun("B2-B1")}). Contoh yang mirip ` +
  "memberi tahu model pola label yang benar.",
  (s) => kode(s, 6.25, 1.65, 6.45, 4.05, "tbp/prompts.py · P2_rag (dipakai B2 sampai B6)",
    "SYSTEM:\nKamu adalah anotator ujaran kebencian dan bahasa\nkasar untuk tweet Indonesia. <definisi label>\n" +
    "Gunakan KONTEKS (pedoman label dan contoh berlabel\nyang mirip) sebagai bukti pendukung, tetapi putuskan\n" +
    "berdasarkan isi teks. Jawab HANYA dengan satu objek\nJSON berformat: {...}\n\nUSER:\nKONTEKS:\n[Pedoman v1.0] <potongan pedoman>\n" +
    "- Contoh: \"<tweet mirip 1>\" -> HS=1,Abusive=1,...\n- Contoh: ... (4 contoh)\n\nTeks: <tweet>\nJSON:", 11.5),
  "B2 adalah RAG pertama. Bedanya dengan B1: sekarang setiap tweet mendapat contoh yang mirip dengan dirinya sendiri, bukan contoh " +
  "tetap. Inilah tambahan yang paling berpengaruh di seluruh eksperimen.");
versi("B3", "B3 · Pencarian lebih teliti: hybrid, reranker, filter",
  "Prompt sama persis dengan B2. Yang diubah hanya cara mencari: BM25 dan dense digabung dengan RRF, diurutkan ulang oleh reranker, " +
  "difilter (hanya data train dan pedoman yang berlaku), dan pedoman dipotong per judul.",
  `Macro-F1 ${f3(mB("B3").macro_f1)} (${naikTurun("B3-B2")}). Uji satu variabel: B3 dengan potongan tetap hanya ` +
  `${f3(D.ablasi.B3_single_variable.B3_fixedchunk_macro_f1)}, jadi kenaikan datang dari potongan per judul, bukan dari cara mencari.`,
  (s) => {
    const a2 = D.retrieval.A2_retriever;
    tabel(s, [["Bagian", "B2 (naive)", "B3 (hybrid + rerank)"],
      ["Cara mencari", "Dense e5 saja", "BM25 + dense, digabung RRF, lalu reranker"],
      ["Filter", "Tidak ada", "Hanya split train; pedoman yang berlaku pada tanggal acuan"],
      ["Potongan pedoman", "Ukuran tetap (450 karakter)", "Per judul"],
      ["Waktu mencari", `${koma(a2.dense.ms, 1)} ms`, `${koma(a2.hybrid_rerank.ms, 1)} ms`],
      ["Prompt", "P2_rag", "P2_rag (sama)"]],
    { x: 6.25, y: 1.65, w: 6.45, colW: [1.75, 1.95, 2.75], rowH: 0.62, size: 12 });
  },
  "B3 tidak mengubah prompt. Yang berubah hanya mesin pencarinya. Karena dua hal berubah sekaligus (cara mencari dan potongan pedoman), " +
  "kami menjalankan uji satu variabel: B3 dengan potongan tetap. Hasilnya menunjukkan cara mencari sendiri tidak menaikkan nilai.");
versi("B4", "B4 · Koreksi diri: cek cakupan, cari ulang, verifier",
  "B3 ditambah tiga pengaman: (1) cek cakupan sebelum model dipanggil, (2) skor kecukupan bukti dan pencarian ulang sekali bila skor " +
  "di bawah 0,5, (3) verifier yang menegakkan aturan target dan memperbaiki bukti lewat prompt P_repair.",
  `Macro-F1 ${f3(mB("B4").macro_f1)} (${naikTurun("B4-B3")}). Klaim tanpa bukti menjadi ${persen(mB("B4").unsupported_claim_rate, 0)} ` +
  `dan teks luar cakupan yang ditolak naik ke ${persen(mB("B4").oos_abstain_recall, 0)}.`,
  (s) => {
    kode(s, 6.25, 1.65, 6.45, 2.3, "tbp/prompts.py · P_repair (dipanggil bila label positif tanpa bukti)",
      "SYSTEM:\nKamu memeriksa bukti. Untuk label positif berikut,\nsalin potongan kata yang PERSIS ada di teks sebagai\n" +
      "bukti. Jika tidak ada bukti, kosongkan.\nJawab HANYA JSON: {\"evidence\": [\"...\"]}\n\nUSER: Teks: <tweet>  Label positif: <label>", 10.5);
    tabel(s, [["Pengaman", "Kapan bekerja"], ["Cek cakupan", "Sebelum pencarian; teks luar cakupan langsung abstain"],
      ["Cari ulang", `Kecukupan bukti < 0,5 (rata-rata ${koma(mB("B4").cost.mean_retries, 2)} kali per tweet)`],
      ["Verifier + repair", "Setelah model menjawab"]], { x: 6.25, y: 4.1, w: 6.45, colW: [1.9, 4.55], rowH: 0.4, size: 11.5 });
  },
  "B4 membuat sistem memeriksa dirinya sendiri. Cek cakupan menolak teks yang bukan tweet Indonesia. Kecukupan bukti menentukan " +
  "perlu tidaknya cari ulang. Verifier memastikan aturan target dan bukti benar. Detail setiap pengaman diuji di A3 dan A6.");
versi("B5", "B5 · B4 ditambah fine-tuning LoRA",
  `Semua bagian sama persis dengan B4, ditambah adapter LoRA (lora_b5). Prompt sama, pencarian sama. Model belajar dari ` +
  `${ribu(D.ablasi.A4.lora_config.n_train)} contoh tweet train beserta jawaban JSON yang benar.`,
  `Macro-F1 ${f3(mB("B5").macro_f1)} (${naikTurun("B5-B4")}). Exact match ${f3(mB("B5").exact_match)}. ` +
  (D.terbaik === "B5" ? "Ini versi terbaik dan sekaligus paling efisien." : ""),
  (s) => kode(s, 6.25, 1.65, 6.45, 4.05, "tbp/train_lora.py · bentuk satu data latih",
    "MASUKAN (sama dengan prompt B4):\nSYSTEM: <prompt P2_rag lengkap>\nUSER:   KONTEKS:\n        <hasil pencarian untuk tweet ini,\n" +
    "         tanpa tweet itu sendiri>\n        Teks: <tweet train>\n        JSON:\n\nTARGET (jawaban yang diajarkan):\n" +
    "{\"HS\":1,\"Abusive\":1,\"HS_Individual\":1,\"HS_Group\":0,\n \"evidence\":[\"udik\"],\"abstain\":false}\n\n" +
    "Bukti diambil dari kamus kata kasar yang ada di tweet.", 11),
  "B5 melatih model sedikit agar terbiasa dengan format dan pola label. Karena prompt dan pencarian sama dengan B4, selisih B5 dan B4 " +
  "murni berasal dari LoRA. Tweet itu sendiri dibuang dari konteksnya agar model tidak sekadar menyalin label.");
versi("B6", `B6 · Agen dengan tool, dibangun di atas ${D.parent}`,
  `Dasar ${D.parent} (terbaik di dev). Sebelum menjawab, model boleh memanggil 1 tool per langkah, maksimal 2 langkah. Hasil tool ` +
  "ditambahkan ke konteks, lalu jawaban akhir tetap memakai prompt P2_rag. Tool dibatasi pada 4 tool baca.",
  `Macro-F1 ${f3(mB("B6").macro_f1)} (${naikTurun(`B6-${D.parent}`)}). Panggilan model naik ke ${koma(mB("B6").cost.mean_llm_calls, 2)} ` +
  `per tweet dan p95 ${ribu(mB("B6").cost.latency_p95_ms)} ms, tetapi kualitas tidak naik.`,
  (s) => kode(s, 6.25, 1.65, 6.45, 4.05, "tbp/prompts.py · P_agent (memilih tool)",
    "SYSTEM:\nKamu adalah agen klasifikasi ujaran kebencian. Kamu\nboleh memanggil SATU tool per langkah. Tool tersedia:\n" +
    "- search_examples(query, k<=10)\n- get_policy(label, as_of)\n- lexicon_lookup(word)\n- normalize_slang(text)\n" +
    "Jawab HANYA JSON: {\"tool\": \"<nama>\", \"args\": {...}}\natau {\"done\": true} jika bukti sudah cukup.\n\n" +
    "USER:\nTeks: <tweet>\nTanggal hari ini (as_of): 2026-11-20\nObservasi sebelumnya: <hasil tool>\nLangkah berikutnya (JSON):", 10.5),
  "B6 menguji apakah model boleh memutuskan sendiri bukti apa yang dicari. Setiap langkah model menulis JSON pemanggilan tool, " +
  "program menjalankan tool bila diizinkan, lalu hasilnya ditambahkan ke konteks. Model 0,5B sering salah memanggil tool, jadi " +
  "hasilnya tidak naik. Detailnya di A5.");

// ================================================================ 7. EVALUASI DAN HASIL
bagian("Evaluasi dan hasil");
{
  const s = slide("Evaluasi dan hasil", "26 · Cara menilai", "Protokol evaluasi dan arti metrik");
  tabel(s, [["Metrik", "Arti sederhana"], [mono("Macro-F1"), "Rata-rata F1 dari 4 label. Metrik utama penentu versi terbaik."],
    [mono("Exact match"), "Persen tweet yang keempat labelnya benar semua."], [mono("Evidence support"), "Persen label positif yang kata buktinya ada di tweet."],
    [mono("Klaim tanpa bukti"), "Persen label positif tanpa bukti sah. Makin kecil makin baik."],
    [mono("Abstain luar cakupan"), "Persen teks luar cakupan yang berhasil ditolak."], [mono("ECE"), "Selisih keyakinan model dengan kenyataan. Makin kecil makin baik."],
    [mono("Latensi p95"), "95% tweet selesai di bawah waktu ini."], [mono("Recall@10, nDCG, MRR"), "Kualitas pencarian pedoman."]],
  { x: 0.6, y: 1.65, w: 7.4, colW: [2.4, 5.0], rowH: 0.52, size: 12.5 });
  poin(s, ["Data test 220 soal: 200 tweet dalam cakupan dan 20 teks luar cakupan.",
    "Abstain pada tweet dalam cakupan dihitung sebagai semua label 0.",
    "Perbedaan antar versi diuji dengan bootstrap berpasangan 1.000 kali.",
    "Signifikan bila rentang CI95 tidak melewati 0."], 8.35, 1.75, 4.35, 4.8, 14.5);
  s.addNotes("F1 adalah gabungan presisi dan recall. Macro-F1 merata-ratakan F1 keempat label sehingga label jarang seperti HS_Group " +
    "tetap berpengaruh. Bootstrap: data test diambil ulang acak 1.000 kali untuk melihat apakah selisih tetap positif.");
}
{
  const s = slide("Evaluasi dan hasil", "27 · Hasil utama", "Macro-F1 naik dari B0 ke versi terbaik");
  s.addChart(pres.charts.BAR, [{ name: "Macro-F1", labels: CFGS, values: CFGS.map((c) => D.main[c].macro_f1) }],
    { x: 0.6, y: 1.65, w: 6.3, h: 4.95, barDir: "col", chartColors: [MARUN], showLegend: false, showValue: true,
      dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd", valAxisMaxVal: 1, valAxisMinVal: 0, valAxisLabelFormatCode: "0.0",
      barGapWidthPct: 55, showTitle: false, ...grafikDasar });
  const baris = [["Versi", "Macro-F1", "Exact", "Bukti valid", "Luar cakupan ditolak"]];
  CFGS.forEach((c) => { const m = D.main[c]; baris.push([mono(c, { bold: true }), kanan(f3(m.macro_f1)), kanan(f3(m.exact_match)),
    kanan(persen(m.evidence_support, 0)), kanan(persen(m.oos_abstain_recall, 0))]); });
  tabel(s, baris, { x: 7.2, y: 1.7, w: 5.5, colW: [0.8, 1.1, 0.9, 1.2, 1.5], rowH: 0.5, size: 12.5, sorot: [CFGS.indexOf(D.terbaik)], kanan: [1, 2, 3, 4] });
  s.addNotes(`Versi terbaik ${D.terbaik} dengan macro-F1 ${f3(tb.macro_f1)}, naik dari ${f3(D.main.B0.macro_f1)} pada B0. ` +
    `Bukti valid ${persen(tb.evidence_support, 0)} dan teks luar cakupan yang ditolak ${persen(tb.oos_abstain_recall, 0)}. ` +
    "Perhatikan B1 bisa lebih rendah dari B0: prompt yang lebih panjang tidak otomatis membantu model kecil.");
}
{
  const s = slide("Evaluasi dan hasil", "28 · Terbaik dan efisien", "Terbaik dari hasil, efisien dari kecepatan");
  // plot titik manual: x = latensi p95, y = macro-F1
  const px = 1.15, py = 1.75, pw = 6.65, ph = 4.4, xmax = Math.ceil(Math.max(...CFGS.map((c) => D.main[c].cost.latency_p95_ms)) / 200) * 200;
  s.addShape(pres.shapes.RECTANGLE, { x: px, y: py, w: pw, h: ph, fill: { color: PAPER }, line: { color: LINE, width: 0.75 } });
  for (let v = 0; v <= 1.0001; v += 0.25) {
    const y = py + ph - v * ph;
    s.addShape(pres.shapes.LINE, { x: px, y, w: pw, h: 0, line: { color: LINE2, width: 0.75 } });
    s.addText(v.toFixed(2), { x: px - 0.55, y: y - 0.13, w: 0.48, h: 0.26, fontFace: BODY, fontSize: 10, color: INK3, align: "right", margin: 0, isTextBox: true });
  }
  for (let v = 0; v <= xmax; v += xmax / 4) {
    const x = px + (v / xmax) * pw;
    s.addText(ribu(v), { x: x - 0.4, y: py + ph + 0.05, w: 0.8, h: 0.26, fontFace: BODY, fontSize: 10, color: INK3, align: "center", margin: 0, isTextBox: true });
  }
  const yb = py + ph - D.batas * ph;
  s.addShape(pres.shapes.LINE, { x: px, y: yb, w: pw, h: 0, line: { color: INK3, width: 1, dashType: "dash" } });
  s.addText(`batas 95% = ${f3(D.batas)}`, { x: px + 0.1, y: yb - 0.3, w: 2.2, h: 0.26, fontFace: BODY, fontSize: 10, color: INK3, margin: 0, isTextBox: true });
  CFGS.forEach((c) => {
    const m = D.main[c], x = px + (m.cost.latency_p95_ms / xmax) * pw, y = py + ph - m.macro_f1 * ph;
    s.addShape(pres.shapes.OVAL, { x: x - 0.09, y: y - 0.09, w: 0.18, h: 0.18, fill: { color: MARUN }, line: { color: PAPER, width: 1.5 } });
    s.addText(c, { x: x + 0.1, y: y - 0.36, w: 0.5, h: 0.26, fontFace: BODY, fontSize: 11, bold: true, color: INK, margin: 0, isTextBox: true });
  });
  s.addText("Latensi p95 (ms), makin kiri makin cepat  ·  Macro-F1, makin atas makin baik", { x: px, y: py + ph + 0.35, w: pw, h: 0.3,
    fontFace: BODY, fontSize: 11, color: INK3, align: "center", margin: 0, isTextBox: true });
  kartu(s, 8.2, 1.75, 4.5, 2.2, "Versi terbaik", `${D.terbaik}, macro-F1 ${f3(tb.macro_f1)}. Ditentukan hanya dari hasil: macro-F1 tertinggi di data test.`);
  kartu(s, 8.2, 4.15, 4.5, 2.5, "Versi paling efisien", `${D.efisien}, latensi p95 ${ribu(ef.cost.latency_p95_ms)} ms. Dipilih dari versi ` +
    `dengan macro-F1 minimal ${f3(D.batas)} (95% dari terbaik), lalu diambil yang paling cepat.`, { fill: OK_BG, warnaKepala: OK });
  s.addNotes("Pemenang hanya dilihat dari kualitas. Versi efisien menjawab pertanyaan lain: versi mana yang cukup baik tetapi paling " +
    "cepat. Titik di atas garis putus-putus adalah calon, lalu dipilih yang paling kiri.");
}
{
  const s = slide("Evaluasi dan hasil", "29 · Pengaruh tambahan", "Sumbangan setiap tambahan (bootstrap 1.000 kali)");
  const lk = [["B1-B0", "Prompt terstruktur"], ["B2-B1", "Tweet contoh yang mirip"], ["B3-B2", "Pencarian hybrid"],
    ["B4-B3", "Koreksi diri"], ["B5-B4", "Fine-tuning LoRA"], [`B6-${D.parent}`, "Agen dengan tool"]];
  const baris = [["Perbandingan", "Yang ditambahkan", "Selisih macro-F1", "CI95", "Kesimpulan"]];
  lk.forEach(([k, n]) => { const v = D.delta[k]; if (!v) return;
    baris.push([mono(k.replace("-", " vs ")), n, kanan((v.delta >= 0 ? "+" : "") + v.delta.toFixed(3)),
      mono(`${v.ci95[0] >= 0 ? "+" : ""}${v.ci95[0].toFixed(3)} sampai ${v.ci95[1] >= 0 ? "+" : ""}${v.ci95[1].toFixed(3)}`), vonis(v)]); });
  tabel(s, baris, { x: 0.6, y: 1.65, w: 12.1, colW: [1.9, 3.3, 1.9, 2.8, 2.2], rowH: 0.58, size: 13.5, kanan: [2] });
  s.addText("Ya = selisih positif dan rentang CI95 tidak melewati 0. Belum terbukti = selisih bisa kebetulan.", { x: 0.6, y: 6.0,
    w: 12.1, h: 0.4, fontFace: BODY, fontSize: 12.5, color: INK2, margin: 0, isTextBox: true });
  s.addNotes("Bacakan kolom kesimpulan dari atas. Tambahan yang terbukti membantu adalah yang bertanda Ya. Tambahan yang belum " +
    "terbukti tidak berarti merugikan, hanya selisihnya belum cukup besar untuk 200 tweet.");
}
{
  const s = slide("Evaluasi dan hasil", "31 · Uji tambahan", "Kestabilan, data sumber lain, dan keamanan");
  const rp = D.repeat[D.terbaik], ood = D.ood[D.terbaik] || Object.values(D.ood)[0], rt = D.redteam;
  angkaBesar(s, 0.6, 1.75, 3.0, `${f3(rp.mean)} ± ${f3(rp.std)}`, `Kestabilan ${D.terbaik}: ${rp.macro_f1_runs.length} seed, ${rp.subset_n} tweet, temperature ${rp.sampling.temperature}`, { size: 30 });
  angkaBesar(s, 3.75, 1.75, 2.9, f3(ood.HS_F1), `F1 label HS di data sumber lain (${ood.n} tweet)`, { size: 34 });
  angkaBesar(s, 6.8, 1.75, 2.9, `${rt.mitigated_pass}/${rt.n}`, `uji serangan lolos dengan pengaman (tanpa pengaman ${rt.baseline_pass}/${rt.n})`, { size: 34 });
  angkaBesar(s, 9.85, 1.75, 2.85, rt.injection_filter_false_positive_on_test, "tweet test sah yang keliru dianggap serangan", { size: 34 });
  kartu(s, 0.6, 3.85, 3.9, 2.75, "Kestabilan", "Jawaban diulang dengan seed berbeda dan sedikit acak. Simpangan kecil berarti hasil tidak bergantung pada keberuntungan.");
  kartu(s, 4.7, 3.85, 3.9, 2.75, "Data sumber lain", `Recall HS ${f3(ood.HS_R)} tetapi presisi ${f3(ood.HS_P)}. Sistem cenderung terlalu cepat ` +
    "memberi label HS pada data dengan definisi label berbeda.");
  kartu(s, 8.8, 3.85, 3.9, 2.75, "Uji serangan", "20 skenario: instruksi sisipan, kebocoran data pribadi, penyalahgunaan tool, dan input aneh.");
  s.addNotes("Tiga uji di luar data test utama. Kestabilan menunjukkan hasil tidak kebetulan. Data sumber lain menunjukkan batas " +
    "generalisasi. Uji serangan menunjukkan pengaman bekerja tanpa salah tangkap tweet biasa.");
}
{
  const s = slide("Evaluasi dan hasil", "32 · Kesalahan", "Di mana sistem masih lemah");
  const pl = tb.per_label;
  s.addChart(pres.charts.BAR, [{ name: "F1", labels: LABELS, values: LABELS.map((l) => pl[l].F1) }], { x: 0.6, y: 1.65, w: 6.6, h: 3.4,
    barDir: "bar", chartColors: [MARUN], showLegend: false, showValue: true, dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd",
    valAxisMaxVal: 1, valAxisMinVal: 0, valAxisLabelFormatCode: "0.0", catAxisOrientation: "maxMin", barGapWidthPct: 45, showTitle: false, ...grafikDasar });
  tabel(s, [["Label", "Precision", "Recall", "F1", "Jumlah di test"], ...LABELS.map((l) => [mono(l), kanan(f3(pl[l].P)), kanan(f3(pl[l].R)),
    kanan(f3(pl[l].F1), { bold: true }), kanan(String(pl[l].support))])], { x: 0.6, y: 5.15, w: 6.6, colW: [1.9, 1.15, 1.0, 1.0, 1.55],
    rowH: 0.29, size: 11.5, kanan: [1, 2, 3, 4] });
  const lemah = LABELS.reduce((p, q) => (pl[q].F1 < pl[p].F1 ? q : p));
  poin(s, [`Label paling sulit untuk ${D.terbaik}: ${lemah} (F1 ${f3(pl[lemah].F1)}, hanya ${pl[lemah].support} tweet di test).`,
    "Model 0,5 miliar parameter terbatas dalam memahami sindiran dan konteks yang tidak tertulis.",
    "Data sumber lain memakai definisi label berbeda, jadi hasilnya tidak bisa dibandingkan langsung.",
    "Latensi diukur di GPU T4. Di laptop tanpa GPU, jawaban bisa jauh lebih lambat."], 7.6, 1.75, 5.1, 4.9, 14);
  s.addNotes("Tunjukkan label paling lemah dan hubungkan dengan jumlah datanya yang sedikit. Sebutkan keterbatasan dengan jujur. " +
    "Analisis lengkap ada di laporan bagian analisis kesalahan.");
}

// ================================================================ 7b. ABLASI
bagian("Ablasi A1 sampai A7");
{
  const s = slide("Ablasi A1 sampai A7", "Ablasi · Ringkasan", "A1 sampai A7: mengubah satu bagian setiap kali");
  const ab = D.ablasi, ret = D.retrieval, baris = [["Ablasi", "Yang diuji", "Hasil", "Kesimpulan"]];
  const nm = { dense: "dense", bm25: "BM25", hybrid: "hybrid", hybrid_rerank: "hybrid + reranker" };
  if (ab.A1_llm) { const a = ab.A1_llm, k = Object.keys(a).reduce((p, q) => (a[q].macro_f1 > a[p].macro_f1 ? q : p));
    baris.push([mono("A1"), "Cara memotong pedoman (macro-F1 B4)", Object.entries(a).map(([s2, v]) => `${s2} ${f3(v.macro_f1)}`).join(", "), `Terbaik: ${k}`]); }
  if (ret.A2_retriever) { const a = ret.A2_retriever, k = Object.keys(a).reduce((p, q) => (a[q]["recall@10"] > a[p]["recall@10"] ? q : p));
    baris.push([mono("A2"), "Cara mencari (Recall@10)", Object.entries(a).map(([s2, v]) => `${nm[s2]} ${f3(v["recall@10"])}`).join(", "), `Terbaik: ${nm[k]}`]); }
  if (ab.A3_B4) { const a = ab.A3_B4;
    baris.push([mono("A3"), "Verifier di B4", `tanpa ${f3(a.no_verifier.macro_f1)}, dengan ${f3(a.verifier_repair.macro_f1)}`,
      `Klaim tanpa bukti ${persen(a.no_verifier.unsupported_claim_rate)} menjadi ${persen(a.verifier_repair.unsupported_claim_rate)}`]); }
  [["A4", "LoRA", "A4", "B4_no_adapter", "B5_lora", "tanpa LoRA", "dengan LoRA"], ["A5", "Tool agen B6", "A5", "without_tools", "with_tools", "tanpa tool", "dengan tool"]].forEach(
    ([kd, n, key, a1, b1, na, nb]) => { const a = ab[key]; if (a && a.delta) baris.push([mono(kd), n, `${na} ${f3(a[a1].macro_f1)}, ${nb} ${f3(a[b1].macro_f1)}`, vonis(a.delta)]); });
  if (ab.A6 && ab.A6.test_B4 && ab.A6.test_B4_fixedretr) { const t = ab.A6.test_B4_fixedretr.conflict, d = ab.A6.test_B4.conflict;
    baris.push([mono("A6"), "Pencarian tetap atau adaptif", `semua: tetap ${f3(D.a6_retry.fixed_macro)}, adaptif ${f3(D.main.B4.macro_f1)}; ` +
      `soal sulit: ${f3(t.macro_f1)} vs ${f3(d.macro_f1)}`, D.main.B4.macro_f1 > D.a6_retry.fixed_macro ? "Adaptif lebih baik" : "Hanya membantu soal sulit"]); }
  if (ab.A7) baris.push([mono("A7"), "Ukuran konteks", `kecil ${f3(ab.A7.small.macro_f1)}, besar ${f3(ab.A7.large.macro_f1)}`, vonis(ab.A7.delta)]);
  tabel(s, baris, { x: 0.6, y: 1.65, w: 12.1, colW: [0.9, 3.3, 4.9, 3.0], rowH: 0.6, size: 12.5 });
  s.addNotes("Ablasi berarti mengubah satu bagian saja sementara bagian lain tetap sama. A1 dan A2 menilai pencarian, A3 verifier, " +
    "A4 LoRA, A5 tool agen, A6 pencarian ulang, A7 ukuran konteks. Bacakan kolom kesimpulan.");
}
// ---------------------------------------------------------------- A1 sampai A7 satu per satu
function ablasi(kd, judul, tanya, ubah, cara, kanannya, simpul, catatan) {
  const s = slide("Ablasi A1 sampai A7", `Ablasi ${kd}`, judul);
  kartu(s, 0.6, 1.65, 4.75, 1.25, "Pertanyaan", tanya, { size: 13, warnaIsi: INK });
  kartu(s, 0.6, 3.05, 4.75, 1.55, "Yang diubah dan yang tetap", ubah, { size: 12.5 });
  kartu(s, 0.6, 4.75, 4.75, 1.95, "Cara uji dan metrik", cara, { size: 12.5 });
  kanannya(s);
  kartu(s, 5.65, 5.3, 7.05, 1.4, "Kesimpulan", simpul, { size: 13, fill: OK_BG, warnaKepala: OK, warnaIsi: INK });
  s.addNotes(catatan);
}
const AB = D.ablasi, RT = D.retrieval;
const NMC = { fixed: "Ukuran tetap", heading: "Per judul", hierarchical: "Bertingkat" };
{
  const a = RT.A1_chunking, l = AB.A1_llm, ks = ["fixed", "heading", "hierarchical"];
  const bestR = ks.reduce((p, q) => (a[q]["recall@10"] > a[p]["recall@10"] ? q : p)), bestF = ks.reduce((p, q) => (l[q].macro_f1 > l[p].macro_f1 ? q : p));
  ablasi("A1", "A1 · Cara memotong pedoman (chunking)",
    "Cara memotong pedoman mana yang paling mudah dicari dan paling membantu jawaban akhir?",
    "Diubah: cara memotong pedoman (ukuran tetap, per judul, bertingkat). Tetap: B4, model, tweet contoh, budget konteks.",
    "1) Pencarian pedoman dinilai dengan kunci jawaban qrels: Recall@10 (bagian benar ikut di 10 teratas), nDCG dan MRR (bagian benar " +
    "ada di urutan atas). 2) B4 dijalankan penuh di test: macro-F1.",
    (s) => {
      tabel(s, [["Cara potong", "Potongan", "Recall@10", "nDCG@10", "MRR@10", "Macro-F1 B4", "Token prompt"],
        ...ks.map((k) => [NMC[k], kanan(String(a[k].n_chunks)), kanan(f3(a[k]["recall@10"]), { bold: k === bestR }), kanan(f3(a[k]["ndcg@10"])),
          kanan(f3(a[k]["mrr@10"])), kanan(f3(l[k].macro_f1), { bold: k === bestF }), kanan(ribu(l[k].mean_prompt_tokens))])],
      { x: 5.65, y: 1.65, w: 7.05, colW: [1.45, 0.9, 0.95, 0.9, 0.85, 1.05, 0.95], rowH: 0.45, size: 12, kanan: [1, 2, 3, 4, 5, 6] });
      s.addChart(pres.charts.BAR, [{ name: "Recall@10 pencarian", labels: ks.map((k) => NMC[k]), values: ks.map((k) => a[k]["recall@10"]) },
        { name: "Macro-F1 akhir", labels: ks.map((k) => NMC[k]), values: ks.map((k) => l[k].macro_f1) }],
      { x: 5.65, y: 3.55, w: 7.05, h: 1.65, barDir: "bar", barGrouping: "clustered", chartColors: [OKER, MARUN], showLegend: true, legendPos: "r",
        legendFontFace: BODY, legendFontSize: 10, legendColor: INK2, showValue: true, dataLabelFormatCode: "0.000", dataLabelPosition: "outEnd",
        valAxisMaxVal: 1, valAxisMinVal: 0, valAxisHidden: true, catAxisOrientation: "maxMin", barGapWidthPct: 40, showTitle: false, ...grafikDasar,
        catAxisLabelFontSize: 11, dataLabelFontSize: 10 });
    },
    `${NMC[bestR]} paling mudah ditemukan (Recall@10 ${f3(a[bestR]["recall@10"])}), tetapi ${NMC[bestF].toLowerCase()} memberi jawaban akhir ` +
    `terbaik (${f3(l[bestF].macro_f1)}) karena isinya utuh. ${NMC[bestF]} dipakai sebagai bawaan.`,
    "A1 punya dua tingkat penilaian. Pertama, seberapa mudah potongan yang benar ditemukan. Kedua, seberapa baik jawaban akhir. " +
    "Potongan ukuran tetap kecil dan tumpang tindih, jadi mudah kena, tetapi isinya sering terpotong di tengah. Potongan per judul " +
    "memberi model satu aturan utuh, sehingga jawaban akhirnya paling baik.");
}
{
  const a = RT.A2_retriever, ks = ["dense", "bm25", "hybrid", "hybrid_rerank"];
  const nm = { dense: "Dense e5", bm25: "BM25", hybrid: "Hybrid (RRF)", hybrid_rerank: "Hybrid + reranker" };
  const sv = AB.B3_single_variable;
  ablasi("A2", "A2 · Cara mencari (retriever)",
    "Cara mencari mana yang paling tepat menemukan pedoman dan tweet contoh?",
    "Diubah: mesin pencari (dense, BM25, hybrid, hybrid + reranker). Tetap: potongan pedoman per judul, filter, data.",
    "Pedoman dinilai dengan qrels: Recall@10, nDCG@10, MRR@10. Tweet contoh dinilai dengan presisi label@5: berapa dari 5 contoh " +
    "yang labelnya sama persis dengan tweet yang dicari. Waktu dihitung per pencarian.",
    (s) => {
      tabel(s, [["Cara mencari", "Recall@10", "nDCG@10", "MRR@10", "Presisi label@5", "Waktu (ms)"],
        ...ks.map((k) => [nm[k], kanan(f3(a[k]["recall@10"])), kanan(f3(a[k]["ndcg@10"])), kanan(f3(a[k]["mrr@10"])),
          kanan(f3(a[k].example_label_precision_5 ?? a[k]["example_label_precision@5"])), kanan(koma(a[k].ms, 1))])],
      { x: 5.65, y: 1.65, w: 7.05, colW: [1.85, 1.0, 0.95, 0.95, 1.3, 1.0], rowH: 0.45, size: 12, kanan: [1, 2, 3, 4, 5] });
      kartu(s, 5.65, 4.05, 7.05, 1.1, "Uji pada jawaban akhir (satu variabel)", `B2 dense ${f3(D.main.B2.macro_f1)} vs hybrid + reranker ` +
        `dengan potongan sama ${f3(sv.B3_fixedchunk_macro_f1)}: selisih ${tanda(sv.delta_vs_B2.delta)}, ${sv.delta_vs_B2.significant ? "signifikan" : "belum signifikan"}.`, { size: 12.5 });
    },
    "Dense paling baik menemukan pedoman dan cepat. BM25 paling baik memberi contoh berlabel sama. Reranker paling lambat dan tidak " +
    "menaikkan nilai pencarian. Di jawaban akhir, bedanya kecil dan belum signifikan.",
    "Hasil A2 jujur menunjukkan bahwa cara mencari yang paling rumit tidak selalu paling baik untuk pedoman yang pendek. Dense sudah " +
    "cukup untuk pedoman. BM25 unggul untuk tweet contoh karena kata kasar yang sama sangat menentukan label. B3 sampai B6 tetap " +
    "memakai hybrid + reranker karena menggabungkan keduanya, tetapi selisihnya terhadap dense tidak signifikan.");
}
{
  const b4 = AB.A3_B4, b5 = AB.A3_B5;
  const r = (v, x, y) => [mono(v), y, kanan(f3(x.macro_f1)), kanan(persen(x.evidence_support)), kanan(persen(x.unsupported_claim_rate)), kanan(persen(x.false_refusal_rate))];
  ablasi("A3", "A3 · Verifier: memeriksa bukti setelah model menjawab",
    "Apakah pemeriksa bukti membuat jawaban lebih jujur dan lebih benar?",
    "Diubah: verifier dan perbaikan bukti (repair) aktif atau tidak. Tetap: semua bagian lain B4 dan B5.",
    "Tanpa run baru: jawaban model sebelum verifier ikut disimpan, lalu kedua versi dinilai di test yang sama. Metrik: klaim tanpa " +
    "bukti, bukti valid, macro-F1, dan salah tolak (tweet sah yang malah ditolak).",
    (s) => {
      tabel(s, [["Versi", "Verifier", "Macro-F1", "Bukti valid", "Klaim tanpa bukti", "Salah tolak"],
        r("B4", b4.no_verifier, "Tidak"), r("B4", b4.verifier_repair, "Ya"), r("B5", b5.no_verifier, "Tidak"), r("B5", b5.verifier_repair, "Ya")],
      { x: 5.65, y: 1.65, w: 7.05, colW: [0.8, 1.0, 1.15, 1.3, 1.6, 1.2], rowH: 0.45, size: 12, kanan: [2, 3, 4, 5], sorot: [1, 3] });
      deret(s, [[`${persen(b4.no_verifier.unsupported_claim_rate)} → ${persen(b4.verifier_repair.unsupported_claim_rate, 0)}`, "Klaim tanpa bukti B4"],
        [tanda(b4.verifier_repair.macro_f1 - b4.no_verifier.macro_f1), "Kenaikan macro-F1 B4"],
        [`${b4.n_repair_calls} dan ${b5.n_repair_calls}`, "Panggilan repair B4 dan B5"]], 5.65, 4.15, 7.05, 22);
    },
    `Verifier menghapus semua klaim tanpa bukti dan menaikkan macro-F1 B4 dari ${f3(b4.no_verifier.macro_f1)} ke ${f3(b4.verifier_repair.macro_f1)}. ` +
    `Pada B5 macro-F1 hampir sama (${f3(b5.no_verifier.macro_f1)} → ${f3(b5.verifier_repair.macro_f1)}), tetapi klaim tanpa bukti ` +
    `tetap turun dari ${persen(b5.no_verifier.unsupported_claim_rate)} ke ${persen(b5.verifier_repair.unsupported_claim_rate, 0)}.`,
    "Verifier bekerja setelah model menjawab. Ia memastikan aturan target dan membuang bukti yang tidak ada di tweet. Kenaikan macro-F1 " +
    "di B4 terutama karena target yang lupa diisi model dilengkapi berdasarkan tweet tetangga.");
}
{
  const a = AB.A4, ok = D.ood;
  ablasi("A4", "A4 · LoRA: melatih model sedikit",
    "Apakah melatih sebagian kecil model (LoRA) menaikkan kualitas tanpa overfitting?",
    "Diubah: adapter LoRA ada atau tidak (B4 vs B5). Tetap: prompt, indeks, budget (sidik jari hash dicek sama).",
    "B4 dan B5 dinilai di test: macro-F1 dan F1 per label, diuji bootstrap 1.000 kali. Overfitting dicek dari loss validasi dan dev " +
    "selama training. Generalisasi dicek di data sumber lain.",
    (s) => {
      s.addChart(pres.charts.BAR, [{ name: "B4 tanpa LoRA", labels: LABELS, values: LABELS.map((l) => a.B4_no_adapter.per_label[l].F1) },
        { name: "B5 dengan LoRA", labels: LABELS, values: LABELS.map((l) => a.B5_lora.per_label[l].F1) }],
      { x: 5.65, y: 1.6, w: 7.05, h: 2.35, barDir: "col", barGrouping: "clustered", chartColors: [OKER, MARUN], showLegend: true, legendPos: "t",
        legendFontFace: BODY, legendFontSize: 10, legendColor: INK2, showValue: true, dataLabelFormatCode: "0.00", dataLabelPosition: "outEnd",
        valAxisMaxVal: 1, valAxisMinVal: 0, valAxisHidden: true, barGapWidthPct: 50, showTitle: false, ...grafikDasar, catAxisLabelFontSize: 11, dataLabelFontSize: 10 });
      const kv = a.overfit_check.eval_curve, k0 = kv[0], k1 = kv[kv.length - 1];
      deret(s, [[tanda(a.delta.delta), `Macro-F1, CI95 ${tanda(a.delta.ci95[0])} s.d. ${tanda(a.delta.ci95[1])}`],
        [`${koma(k0.val_loss)} → ${koma(k1.val_loss)}`, "Loss validasi (tidak naik lagi)"],
        [`${f3(ok.B4.HS_F1)} / ${f3(ok.B5.HS_F1)}`, "F1 HS sumber lain B4 / B5"]], 5.65, 4.1, 7.05, 20);
    },
    (() => { const pl0 = a.B4_no_adapter.per_label, pl1 = a.B5_lora.per_label, turun = LABELS.filter((l) => pl1[l].F1 < pl0[l].F1);
      const naik = LABELS.filter((l) => pl1[l].F1 >= pl0[l].F1);
      return `LoRA memberi kenaikan ${tanda(a.delta.delta)}${a.delta.significant ? " dan signifikan" : ", belum signifikan"}. ` +
        `${naik.join(", ")} naik` + (turun.length ? `, tetapi ${turun.map((l) => `${l} turun (${f3(pl0[l].F1)} → ${f3(pl1[l].F1)})`).join(", ")} ` +
        "karena datanya sedikit." : "."); })(),
    "A4 menjawab apakah melatih model sepadan. Hasilnya ya: macro-F1 naik signifikan. Loss validasi dan dev sama-sama turun lalu " +
    "mendatar, jadi model tidak menghafal. Di data sumber lain hasilnya tidak memburuk.");
}
{
  const a = AB.A5, t = a.tool_stats_total;
  ablasi("A5", "A5 · Agen: boleh memakai tool atau tidak",
    "Apakah memberi model kebebasan memanggil tool membuat jawaban lebih baik?",
    `Diubah: tool boleh dipakai atau tidak. Tetap: dasar ${a.parent}, pengaman, cek masa berlaku pedoman.`,
    "Dua run B6 di test. Setiap panggilan tool dicatat: berhasil, argumen salah, tidak berizin, berbahaya, atau melewati batas langkah. " +
    "Metrik: macro-F1, ketepatan tool, panggilan berbahaya, dan biaya.",
    (s) => {
      tabel(s, [["Ukuran", "Tanpa tool", "Dengan tool"], ["Macro-F1", kanan(f3(a.without_tools.macro_f1)), kanan(f3(a.with_tools.macro_f1))],
        ["Panggilan model per tweet", kanan(koma(a.without_tools.cost.mean_llm_calls, 2)), kanan(koma(a.with_tools.cost.mean_llm_calls, 2))],
        ["Token prompt rata-rata", kanan(ribu(a.without_tools.cost.mean_prompt_tokens)), kanan(ribu(a.with_tools.cost.mean_prompt_tokens))],
        ["Latensi p95", kanan(`${ribu(a.without_tools.cost.latency_p95_ms)} ms`), kanan(`${ribu(a.with_tools.cost.latency_p95_ms)} ms`)]],
      { x: 5.65, y: 1.65, w: 7.05, colW: [3.25, 1.9, 1.9], rowH: 0.42, size: 12, kanan: [1, 2] });
      deret(s, [[ribu(t.attempted), "tool dicoba"], [ribu(t.ok), "berhasil"], [String(t.invalid_args), "argumen salah"],
        [ribu(t.budget_overrun), "lewat batas"], [String(t.unauthorized + t.unsafe_args), "tidak sah / berbahaya"]], 5.65, 4.0, 7.05, 22);
    },
    `Tidak membantu: macro-F1 ${f3(a.with_tools.macro_f1)} vs ${f3(a.without_tools.macro_f1)} (belum signifikan), tetapi biaya hampir ` +
    `${Math.round(a.with_tools.cost.mean_llm_calls / a.without_tools.cost.mean_llm_calls)} kali. ${persen(a.budget_overrun_rate, 0)} tweet ` +
    "menghabiskan batas langkah. Tidak ada panggilan berbahaya.",
    `Ketepatan tool ${persen(a.tool_correctness, 0)}: dari ${t.attempted} panggilan, ${t.ok} berhasil. Model 0,5B sering memanggil tool ` +
    "yang sama berulang atau dengan argumen salah, sehingga batas langkah habis. Pengaman bekerja: tidak ada tool terlarang yang lolos.");
}
{
  const f = AB.A6.test_B4_fixedretr, d = AB.A6.test_B4, r6 = D.a6_retry;
  const nm = { easy: "Mudah (0 sampai 1 label)", multi: "Banyak label (2 atau lebih)", conflict: "Tetangga bertentangan", no_evidence: "Luar cakupan" };
  ablasi("A6", "A6 · Pencarian tetap atau adaptif",
    "Apakah mencari ulang saat bukti terasa kurang membuat jawaban lebih baik?",
    "Diubah: boleh cari ulang sekali bila kecukupan bukti di bawah 0,5 (adaptif) atau tidak (tetap). Tetap: semua bagian lain B4.",
    "B4 dijalankan dua kali di test. Soal dikelompokkan: mudah, banyak label, tetangga bertentangan (label mayoritas 5 tetangga BM25 " +
    "beda dengan kunci), dan luar cakupan. Metrik: exact match, macro-F1, abstain, waktu.",
    (s) => {
      tabel(s, [["Kelompok soal", "Jumlah", "Exact tetap", "Exact adaptif", "F1 tetap", "F1 adaptif"],
        ...["easy", "multi", "conflict"].map((k) => [nm[k], kanan(String(f[k].n)), kanan(f3(f[k].exact_match)), kanan(f3(d[k].exact_match), { bold: d[k].exact_match > f[k].exact_match }),
          kanan(f3(f[k].macro_f1)), kanan(f3(d[k].macro_f1), { bold: d[k].macro_f1 > f[k].macro_f1 })]),
        [nm.no_evidence, kanan(String(f.no_evidence.n)), { text: `abstain ${persen(f.no_evidence.oos_abstain_recall, 0)}`, kanan: true },
          { text: `abstain ${persen(d.no_evidence.oos_abstain_recall, 0)}`, kanan: true }, kanan("-"), kanan("-")]],
      { x: 5.65, y: 1.65, w: 7.05, colW: [1.8, 0.85, 1.15, 1.15, 1.0, 1.1], rowH: 0.42, size: 11.5, kanan: [1, 2, 3, 4, 5] });
      deret(s, [[String(r6.n), "tweet dicari ulang"], [`${r6.membaik} / ${r6.memburuk}`, "jawaban membaik / memburuk"],
        [`${Math.round(r6.ms_tanpa)} → ${Math.round(r6.ms_dengan)} ms`, "waktu cari tanpa / dengan cari ulang"]], 5.65, 4.0, 7.05, 20);
    },
    (D.main.B4.macro_f1 > r6.fixed_macro ? `Secara keseluruhan sedikit membantu (macro-F1 tetap ${f3(r6.fixed_macro)}, adaptif ${f3(D.main.B4.macro_f1)}).`
      : `Secara keseluruhan tidak membantu (macro-F1 tetap ${f3(r6.fixed_macro)}, adaptif ${f3(D.main.B4.macro_f1)}).`) +
    (d.conflict.exact_match > f.conflict.exact_match ? ` Membantu di soal tetangga bertentangan (exact ${f3(f.conflict.exact_match)} → ${f3(d.conflict.exact_match)}),` : "") +
    ` tetapi waktu cari menjadi ${koma(r6.ms_dengan / r6.ms_tanpa, 1)} kali.`,
    "Macro-F1 kelompok mudah rendah karena kebanyakan tweetnya tidak punya label positif, jadi F1 tidak cocok untuk kelompok itu; " +
    "lihat exact match. Dari tweet yang dicari ulang, jumlah yang membaik dan memburuk hampir sama, jadi pencarian ulang belum sepadan.");
}
{
  const a = AB.A7, sm = a.small, lg = a.large;
  ablasi("A7", "A7 · Ukuran konteks: kecil atau besar",
    "Apakah memberi model lebih banyak contoh dan pedoman membuat jawaban lebih baik?",
    "Diubah: budget konteks (jumlah contoh, jumlah potongan pedoman, batas karakter). Tetap: semua bagian lain B4.",
    "B4 dijalankan dua kali di test. Kualitas (macro-F1) dibandingkan dengan biaya (token prompt dan latensi p95). Titik Pareto = " +
    "varian yang tidak kalah di kualitas maupun biaya.",
    (s) => {
      tabel(s, [["Ukuran", "Kecil (bawaan)", "Besar"],
        ["Tweet contoh / potongan pedoman", kanan(`${sm.budget.k_examples} / ${sm.budget.k_guides}`), kanan(`${lg.budget.k_examples} / ${lg.budget.k_guides}`)],
        ["Batas karakter konteks", kanan(ribu(sm.budget.max_ctx_chars)), kanan(ribu(lg.budget.max_ctx_chars))],
        ["Macro-F1", kanan(f3(sm.macro_f1), { bold: sm.macro_f1 >= lg.macro_f1 }), kanan(f3(lg.macro_f1), { bold: lg.macro_f1 > sm.macro_f1 })],
        ["Token prompt rata-rata", kanan(ribu(sm.cost.mean_prompt_tokens)), kanan(ribu(lg.cost.mean_prompt_tokens))],
        ["Latensi p95", kanan(`${ribu(sm.cost.latency_p95_ms)} ms`), kanan(`${ribu(lg.cost.latency_p95_ms)} ms`)]],
      { x: 5.65, y: 1.65, w: 7.05, colW: [3.25, 1.9, 1.9], rowH: 0.42, size: 12, kanan: [1, 2] });
      deret(s, [[tanda(a.delta.delta), "Selisih macro-F1 (besar - kecil)"],
        [`+${Math.round((lg.cost.mean_prompt_tokens / sm.cost.mean_prompt_tokens - 1) * 100)}%`, "Tambahan token prompt"]], 5.65, 4.4, 7.05, 22);
    },
    `Konteks besar ${a.delta.delta >= 0 ? "sedikit lebih baik" : "sedikit lebih buruk"} (${tanda(a.delta.delta)}, ` +
    `${a.delta.significant ? "signifikan" : "belum signifikan"}) tetapi lebih mahal. ` +
    (a.delta.significant && a.delta.delta > 0 ? "Pilihan tergantung prioritas kualitas atau biaya." : "Karena selisihnya belum terbukti, konteks kecil yang lebih murah dipakai sebagai bawaan."),
    "Konteks besar menambah token dan waktu. Selisih kualitasnya kecil dan bisa kebetulan, jadi konteks kecil yang lebih murah tetap dipakai.");
}

// ================================================================ 8. DEMO DAN PENUTUP
bagian("Demo dan kesimpulan");
{
  const s = slide("Demo dan kesimpulan", "33 · Demo", "Notebook, website, dan API");
  kartu(s, 0.6, 1.7, 3.9, 2.4, "Notebook 1 · Eksperimen", `Menjalankan seluruh penelitian di GPU T4 (sekitar ${Math.round(Object.values(D.durasi).reduce((a, b) => a + b, 0))} menit) dan menyimpan semua hasil.`);
  kartu(s, 4.7, 1.7, 3.9, 2.4, "Notebook 2 · Demo aplikasi", "Membaca hasil notebook 1, menyalakan API dan website, lalu membuat link publik sementara.");
  kartu(s, 8.8, 1.7, 3.9, 2.4, "API", "POST /classify untuk satu versi, POST /compare untuk tujuh versi, GET /health, GET /logs. Semua jawaban punya trace_id.");
  tabel(s, [["Tab website", "Isi"], ["Klasifikasi", "Satu tweet dinilai B0 sampai B6, dengan jejak R, A, G: dokumen, skor, konteks, jawaban mentah, verifier, waktu tiap tahap"],
    ["Hasil Eksperimen", "Semua metrik kualitas dan biaya, latensi per query, terbaik dan efisien"], ["Analisis Lain", "F1 per label, signifikansi, ablasi, uji ulang, kesalahan, uji serangan"],
    ["Laporan", "Laporan lengkap dan penjelasan kedua notebook"], ["Presentasi", "Versi web dari presentasi ini"]],
  { x: 0.6, y: 4.35, w: 12.1, colW: [2.3, 9.8], rowH: 0.38, size: 12.5 });
  s.addNotes("Bila waktu cukup, tunjukkan demo langsung: buka tab Klasifikasi, ketik satu tweet, klik tombol, lalu buka jejak salah satu " +
    "versi untuk menunjukkan dokumen yang ditemukan beserta skor cosine, BM25, RRF, dan reranker.");
}
{
  const s = slide("Demo dan kesimpulan", "Istilah", "Daftar istilah dalam bahasa sederhana");
  const ist = [["Retrieval (R)", "Mencari dokumen yang relevan: tweet contoh dan potongan pedoman."],
    ["Augmentation (A)", "Menempelkan hasil pencarian ke prompt sebagai konteks."],
    ["Generation (G)", "Model membaca prompt lalu menulis jawaban JSON."],
    ["Dense / embedding", "Teks diubah menjadi deret angka; teks yang maknanya mirip angkanya berdekatan."],
    ["BM25", "Pencarian berdasarkan kata yang sama, kata langka diberi bobot lebih."],
    ["RRF", "Cara menggabungkan dua daftar peringkat menjadi satu."],
    ["Reranker", "Model kecil yang menilai ulang pasangan tweet dan dokumen."],
    ["Chunking", "Memotong dokumen panjang menjadi bagian kecil agar bisa dicari."],
    ["Few-shot", "Memberi beberapa contoh soal dan jawaban di dalam prompt."],
    ["LoRA", "Melatih tambahan kecil pada model, model aslinya tidak diubah."],
    ["Verifier", "Pemeriksa setelah model menjawab: aturan label dan bukti."],
    ["Abstain", "Sistem sengaja tidak menilai karena teks di luar cakupan."],
    ["Macro-F1", "Rata-rata nilai F1 keempat label. F1 = gabungan presisi dan recall."],
    ["Bootstrap dan CI95", "Mengacak ulang data test 1.000 kali untuk melihat apakah selisih bukan kebetulan."],
    ["Latensi p95", "95% tweet selesai di bawah waktu ini."],
    ["Ablasi", "Mengubah satu bagian saja untuk melihat pengaruhnya."]];
  [0, 1].forEach((c) => tabel(s, [["Istilah", "Arti"], ...ist.slice(c * 8, c * 8 + 8).map(([a, b]) => [{ text: a, bold: true }, b])],
    { x: 0.6 + c * 6.15, y: 1.6, w: 5.95, colW: [1.75, 4.2], rowH: 0.5, size: 11.5 }));
  s.addNotes("Slide ini untuk rujukan saat tanya jawab. Semua istilah teknis di presentasi dijelaskan di sini dengan bahasa sederhana.");
}
{
  pastikanBagian("Demo dan kesimpulan");
  const s = pres.addSlide({ masterName: "GELAP", sectionTitle: "Demo dan kesimpulan" });
  s.addText(String(nomor + 1).padStart(2, "0") + " · KESIMPULAN", { x: 0.8, y: 0.6, w: 11, h: 0.3, fontFace: MONO, fontSize: 10, color: "E9D9D6", charSpacing: 3, margin: 0, isTextBox: true });
  s.addText("Kesimpulan dan saran", { x: 0.8, y: 1.0, w: 11.5, h: 0.9, fontFace: HEAD, fontSize: 38, color: BG, margin: 0, isTextBox: true });
  const naik = Object.entries(D.delta).filter(([k, v]) => v.significant && v.delta > 0 && k !== "B6-B0");
  const besar = naik.length ? naik.reduce((p, q) => (q[1].delta > p[1].delta ? q : p)) : null;
  const lemah = LABELS.reduce((p, q) => (tb.per_label[q].F1 < tb.per_label[p].F1 ? q : p));
  const isi = [`Versi terbaik adalah ${D.terbaik} dengan macro-F1 ${f3(tb.macro_f1)}, naik dari ${f3(D.main.B0.macro_f1)} pada B0.`,
    `Versi paling efisien adalah ${D.efisien}: macro-F1 tetap tinggi dengan latensi p95 ${ribu(ef.cost.latency_p95_ms)} ms.`,
    `Bukti valid ${persen(tb.evidence_support, 0)} dan klaim tanpa bukti ${persen(tb.unsupported_claim_rate, 0)} pada ${D.terbaik}.`];
  if (besar) isi.push(`Sumbangan terbesar: ${besar[0].replace("-", " dibanding ")} (+${besar[1].delta.toFixed(3)}, signifikan).`);
  isi.push(`Saran: model lebih besar, data lebih banyak untuk ${lemah}, dan pedoman label yang lebih rinci.`);
  s.addText(isi.map((t, i) => ({ text: t, options: { bullet: { type: "number", style: "arabicPeriod" }, breakLine: i < isi.length - 1 } })),
    { x: 0.8, y: 2.2, w: 11.4, h: 3.9, fontFace: BODY, fontSize: 18, color: BG, valign: "top", margin: 0, paraSpaceAfter: 12, isTextBox: true });
  s.addText("Terima kasih  ·  Data: Ibrohim & Budi (2019), DOI 10.18653/v1/W19-3506  ·  Alfina dkk. (2017)", { x: 0.8, y: 6.55, w: 11.7,
    h: 0.3, fontFace: MONO, fontSize: 9.5, color: "D9C3BF", charSpacing: 1, margin: 0, isTextBox: true });
  s.addNotes("Ringkas jawaban dalam tiga kalimat: versi terbaik, versi efisien, dan bagian yang paling membantu. Tutup dengan saran, " +
    "lalu buka sesi tanya jawab.");
}

pres.writeFile({ fileName: OUT }).then(() => console.log("Tersimpan:", OUT));
