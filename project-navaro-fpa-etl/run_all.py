"""Runs the whole project:  python run_all.py

The workbook is recalculated with LibreOffice. Without LibreOffice the script stops after building it. In that case open
excel/navaro_fpa_pack.xlsx in Excel, save it, and run:  python run_all.py --finish
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACK = ROOT / "excel" / "navaro_fpa_pack.xlsx"


def run(script):
    print(">", script, flush=True)
    subprocess.run([sys.executable, script], check=True, cwd=ROOT)


def recalculate():
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        sys.exit(
            "LibreOffice was not found, so the Excel pack has no calculated values yet.\n"
            "Open excel/navaro_fpa_pack.xlsx in Excel, save it, then run:  python run_all.py --finish"
        )
    with tempfile.TemporaryDirectory() as tmp:  # own profile, so it also works while LibreOffice is open
        out = Path(tmp) / "out"
        copy = Path(tmp) / PACK.name
        shutil.copy(PACK, copy)  # LibreOffice may not open a folder with accents in its name
        subprocess.run(
            [
                office,
                f"-env:UserInstallation={(Path(tmp) / 'profile').as_uri()}",
                "--headless",
                "--calc",
                "--convert-to",
                "xlsx",
                "--outdir",
                str(out),
                str(copy),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        shutil.move(str(out / PACK.name), str(PACK))
    print("> Excel pack recalculated", flush=True)


if "--finish" not in sys.argv:
    for script in ("src/generate_data.py", "src/etl.py", "src/build_excel.py"):
        run(script)
    recalculate()
for script in ("src/add_charts.py", "src/diagrams.py", "src/test_uat.py", "src/make_docs.py"):
    run(script)
print("done")
