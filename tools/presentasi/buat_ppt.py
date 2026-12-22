"""Satu perintah untuk membuat presentasi PowerPoint dari hasil eksperimen terbaru.

    python tools/presentasi/buat_ppt.py

Langkah: (1) kumpulkan angka ke deck_data.json, (2) node build_ppt.js membuat .pptx,
(3) rapikan zip (hapus entri folder kosong agar aman dibuka lewat OneDrive/Google Drive).
Butuh Node.js dan `npm install` sekali di folder tools/presentasi.
"""
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
OUT = Path(os.environ.get("PPT_OUT") or ROOT / "docs" / "Presentasi_Deteksi_Ujaran_Kebencian.pptx")  # PPT_OUT: simpan ke lokasi lain

subprocess.run([sys.executable, str(DIR / "data_ppt.py")], check=True)
subprocess.run(["node", str(DIR / "build_ppt.js")], check=True)
tmp = OUT.with_suffix(".tmp")
with zipfile.ZipFile(OUT) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if not item.filename.endswith("/"):
            zout.writestr(item, zin.read(item.filename))
shutil.move(tmp, OUT)
print("Selesai:", OUT)
