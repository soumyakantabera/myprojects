"""Builds the project from scratch in temporary folders and checks each result. It does not change any file in this folder.

  python src/check_project.py               two builds
  python src/check_project.py --runs 100    as many builds as you like, four at a time

Every build uses a different folder name, time zone, language setting and Python hash seed. All builds must give the same
result, and the files saved in this folder must match them. Needs LibreOffice. pdftotext (Poppler) is used if it is there.
"""

import argparse
import collections
import concurrent.futures as cf
import hashlib
import html
import importlib.util
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GENERATED_MD = ("key_numbers.md", "kpi_dictionary.md", "requirements.md", "user_stories.md", "uat_results.md")
REPORTS = {
    "reports/Navaro_One_Pager.docx": 1,
    "reports/Navaro_One_Pager_IT.docx": 1,
    "reports/Navaro_Brochure.docx": 5,
    "reports/Navaro_Deck.pptx": 23,
}
SETTINGS = [
    ("UTC", "C.UTF-8"),
    ("Europe/Rome", "C"),
    ("Asia/Kolkata", "en_US.UTF-8"),
    ("America/Los_Angeles", "it_IT.UTF-8"),
    ("Pacific/Auckland", "POSIX"),
]
FOLDERS = ["navaro", "navaro with spaces", "Progetto è qui", "navaro_(copy)", "a" * 60]


def office_text(path):
    """Text of a Word or PowerPoint file: (pages or slides, everything including notes and chart labels)."""
    z = zipfile.ZipFile(path)
    page, everything = [], []
    for n in sorted(z.namelist()):
        if not n.endswith(".xml") or "/theme/" in n or n.startswith("docProps"):
            continue
        x = z.read(n).decode("utf-8")
        parts = [
            html.unescape("".join(re.findall(r"<(?:w|a):t(?: [^>]*)?>([^<]*)</", p)))
            for p in re.split(r"</(?:w|a):p>", x)
        ]
        parts += [html.unescape(v) for v in re.findall(r"<c:v>([^<]*)</c:v>", x)] if "/charts/" in n else []
        everything += parts
        if n == "word/document.xml" or re.match(r"ppt/slides/slide\d+\.xml", n):
            page += parts
    return "\n".join(page).replace("\u00a0", " "), "\n".join(everything).replace("\u00a0", " ")


def spoken(F):
    """Amounts and percentages that the reports may use, written the way the reports write them."""
    c, eb, sm = F["channel"], F["eb"], F["slow_month"]
    money = (
        [v for v in F.values() if isinstance(v, (int, float))]
        + list(F["var"].values())
        + list(F["cash"].values())
    )
    money += [
        *c.revenue,
        *c.budget,
        *c.gap,
        *F["product_gap"].gap,
        *F["slow_items"].stock,
        *eb.difference.cumsum(),
        *eb.difference,
    ]
    money += [
        eb.difference[:6].sum(),
        eb.difference[6:].sum(),
        eb.ebitda[6:].sum(),
        eb.budget_ebitda[6:].sum(),
        F["material_q3"] / 3,
        F["material_q3"] * 4,
        *F["var_month"].sum(axis=1),
        F["discounts"] * 12 / 9,
        1_200_000,
        F["cogs"] - F["cogs_budget"],
        F["gm"] - F["gm_budget"],
        F["opex"] - F["opex_budget"],
        F["stock"] - F["stock_ly"],
    ]
    short = {f"{abs(v) / 1e6:.2f}m" for v in money} | {f"{abs(v) / 1e3:.0f}k" for v in money} | {"0.5m"}
    ratio = [
        F["revenue_gap"] / F["revenue_budget"],
        F["slow_share"],
        F["material_rise"],
        0.24,
        0.20,  # where the axis of the discount chart starts
        F["overdue60"] / 100,
        F["gm_pct"],
        F["gm_pct_budget"],
        F["gm_month"]["2026-06"] / 100,
        F["gm_month"]["2026-07"] / 100,
        *(c.revenue / F["revenue"]),
        *c.growth,
        *c.contribution,
        *c.discount,
        eb.difference[6:].sum() / F["ebitda_gap"],
        sm.sold["2026-09"] / sm.sold["2025-09"],
        F["ebitda_gap"] / F["ebitda_budget"],
        F["cogs"] / F["cogs_budget"] - 1,
        F["gm"] / F["gm_budget"] - 1,
        F["opex"] / F["opex_budget"] - 1,
    ]
    percent = {f"{abs(r) * 100:.0f}" for r in ratio} | {f"{abs(r) * 100:.1f}" for r in ratio}
    whole = (
        {f"{abs(v):,.0f}" for v in money}
        | {f"{int(n):,}" for n in [*F["dq"].rows_affected, F["source_rows"]]}
        | {f"{abs(v) / 1e3:,.0f}" for v in eb.difference.cumsum()}
    )
    return short, percent, whole


def wrong_figures(text, F, italian=False):
    short, percent, whole = spoken(F)
    bad = []
    if italian:
        bad += [
            m for m in re.findall(r"([\d,]+) milioni di euro", text) if m.replace(",", ".") + "m" not in short
        ]
        bad += [m for m in re.findall(r"(\d+) mila euro", text) if m + "k" not in short]
        text = re.sub(r"(\d),(\d+)(%|m\b)", r"\1.\2\3", text)
    bad += [a + b for a, b in re.findall(r"(?:EUR |[+\u2212])(\d[\d.]*)([mk])\b", text) if a + b not in short]
    bad += [m + "%" for m in re.findall(r"(\d+(?:\.\d+)?)%", text) if m not in percent]
    if not italian:
        bad += [m for m in re.findall(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d.])", text) if m not in whole]
    return bad


def check(root):
    """All checks on one folder. Returns (group, name, passed, note) for each."""
    R = []
    t = lambda group, name, ok, note="": R.append((group, name, bool(ok), str(note)[:300]))

    def read(p):
        return (root / p).read_text(encoding="utf-8")

    spec = importlib.util.spec_from_file_location("figures", root / "src" / "figures.py")
    fig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fig)
    F = fig.load(root)
    con = sqlite3.connect(root / "data" / "warehouse" / "navaro.db")
    # results of the run
    uat = read("reports/docs/uat_results.md")
    t("Run", "User acceptance tests: 12 of 12 pass", uat.count("| PASS |") == 12 and "| FAIL |" not in uat)
    t(
        "Run",
        "Sales file agrees with the warehouse plus the rows taken out",
        abs(F["rec"]["difference"]) <= 0.01,
        F["rec"],
    )
    bridge = (
        F["ebitda_budget"]
        + F["discounts"]
        + F["slow_margin"]
        + F["other_sales"]
        - F["production"]
        + F["opex_saving"]
    )
    t(
        "Run",
        "The steps from budget to actual EBITDA add up",
        abs(bridge - F["ebitda"]) < 1,
        bridge - F["ebitda"],
    )
    p = subprocess.run([sys.executable, "src/check_powerbi.py"], cwd=root, capture_output=True, text=True)
    t(
        "Power BI",
        "The formulas give the expected values, and every field used in the report exists",
        p.returncode == 0,
        p.stdout + p.stderr[-200:],
    )
    dax = read("powerbi/DAX_measures.txt")
    tables = set(re.findall(r"\b(dim_\w+|fact_\w+|v_\w+|etl_dq_log|quarantine_sales)\b", dax))
    t(
        "Power BI",
        "Every table named in the formulas is exported",
        all((root / f"data/export/{n}.csv").exists() for n in tables),
    )
    cols = [
        (a, b)
        for a, b in re.findall(r"\b(\w+)\[(\w+)\]", dax)
        if (root / f"data/export/{a}.csv").exists()
        and b not in pd.read_csv(root / f"data/export/{a}.csv", nrows=0).columns
    ]
    t("Power BI", "Every column named in the formulas exists", not cols, cols)
    # Excel
    pack = root / "excel" / "navaro_fpa_pack.xlsx"
    x, xf = openpyxl.load_workbook(pack, data_only=True), openpyxl.load_workbook(pack)
    cells = [
        (w.title, c.coordinate, c.value)
        for w in x.worksheets
        for row in w.iter_rows()
        for c in row
        if isinstance(c.value, str)
    ]
    errors = [c for c in cells if re.match(r"#(REF|DIV|VALUE|NAME|N/A|NUM|NULL)", c[2])]
    t("Excel", "No formula errors", not errors, errors)
    result = [x["Checks"].cell(r, 5).value for r in range(5, 14)]
    t("Excel", "All 9 checks say OK", result == ["OK"] * 9, result)
    formulas = sum(
        isinstance(c.value, str) and c.value.startswith("=")
        for w in xf.worksheets
        for row in w.iter_rows()
        for c in row
    )
    t("Excel", "The calculations are formulas (more than 400)", formulas > 400, formulas)

    def live(sheet, rows, columns):
        return all(str(xf[sheet].cell(r, c).value).startswith("=") for r in rows for c in columns)

    t(
        "Excel",
        "The price, volume, mix and cost variance columns are formulas",
        live("PVM_Bridge", range(5, 10), (10, 11, 12))
        and live("Cost_Variances", range(5, 25), (6, 7, 14, 15, 16)),
    )
    status = [
        str(r[6])
        for r in x["Close_Checklist"].iter_rows(values_only=True)
        if re.fullmatch(r"C\d+", str(r[0]))
    ]
    t(
        "Excel",
        "Close checklist: 10 controls with a status, and not all of them OK",
        len(status) == 10 and "None" not in status and "OK" in status and set(status) != {"OK"},
        status,
    )
    t(
        "Excel",
        "The workbook says that the company is made up",
        "made-up company" in str(x["README"]["A2"].value),
    )
    # documents
    stories, needs = read("reports/docs/user_stories.md"), read("reports/docs/requirements.md")
    traced = re.findall(r"\| (FR-\d+) \|.*?\| (UAT-\d+)(?:, UAT-\d+)* \|", needs)
    t(
        "Documents",
        "11 requirements, each with a test that passed",
        len(traced) == 11 and all(re.search(rf"\| {u} \|.*\| PASS \|", uat) for _, u in traced),
    )
    t(
        "Documents",
        "10 user stories and 12 KPIs",
        len(re.findall(r"\| US-\d+ \| As a", stories)) == 10
        and len(re.findall(r"^\| \d+ \|", read("reports/docs/kpi_dictionary.md"), re.M)) == 12,
    )
    t(
        "Documents",
        "Both process maps are there",
        all(
            (root / "reports" / "docs" / f).stat().st_size > 50_000
            for f in ("o2c_as_is.png", "o2c_to_be.png")
        ),
    )
    text = {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
        for p in [
            *root.rglob("*.md"),
            *root.rglob("*.txt"),
            *root.rglob("*.py"),
            *root.rglob("*.sql"),
            *(root / "powerbi").rglob("*.json"),
            *(root / "powerbi").rglob("*.bim"),
        ]
        if ".venv" not in p.parts
    }
    pdftotext = shutil.which("pdftotext")
    for name, pages in REPORTS.items():
        page, everything = office_text(root / name)
        text[name] = everything
        pdf = (root / name).with_suffix(".pdf")
        bad = wrong_figures(everything, F, italian="_IT" in name)
        t("Documents", f"{name}: the figures match this run", not bad, bad)
        if pdftotext:
            out = subprocess.run([pdftotext, "-layout", str(pdf), "-"], capture_output=True).stdout.decode(
                "utf-8"
            )
            text[pdf.relative_to(root).as_posix()] = out

            def numbers(s):
                return set(re.findall(r"\d[\d.,]*\d(?:[mk%])?", s))

            missing = numbers(page) - numbers(out)
            t(
                "Documents",
                f"{name}: the PDF has {pages} page(s) and the same figures",
                out.count("\f") == pages and not missing,
                (out.count("\f"), missing),
            )
    readme = text["README.md"]
    bad = wrong_figures(re.sub(r"<[^>]+>", " ", readme), F)
    t("Documents", "README.md: the figures match this run", not bad, bad)
    links = re.findall(r"\]\((?!http)([^)#]+)\)", readme) + re.findall(r'href="(?!http|\.\./)([^"?#]+)', readme)
    links = [l for l in links if not (root / l).exists()]
    t("Documents", "README.md: every link works", not links, links)
    # what the documents say
    prose = {k: v for k, v in text.items() if not k.endswith((".py", ".sql", ".json", ".bim"))}
    has_pivot = any("pivot" in n.lower() for n in zipfile.ZipFile(pack).namelist())
    claims = [k for k, v in prose.items() if re.search(r"\bpivot|tabell[ae] pivot", v, re.I)]
    t(
        "Claims",
        "No document mentions pivot tables, because the workbook has none",
        has_pivot or not claims,
        claims,
    )
    phone, email = re.compile(r"\+\d{2}[ .]?\d{3}[\d .]{5,}|\b3\d{2}[ .]?\d{3}[ .]?\d{4}\b"), re.compile(
        r"[\w.]+@[\w-]+\.[a-z]{2,}", re.I
    )
    raw = {
        f"{f.name} {n}": zipfile.ZipFile(f).read(n).decode("utf-8", "ignore")
        for f in [*(root / n for n in REPORTS), *root.rglob("*.xlsx")]
        for n in zipfile.ZipFile(f).namelist()
        if n.endswith((".xml", ".rels"))
    }
    # file properties, links and data: e-mail only, because long numbers are normal there
    raw |= {f.name: f.read_text(encoding="utf-8") for f in root.rglob("*.csv")}
    leaks = [
        k
        for k, v in {**text, "workbook": "\n".join(c[2] for c in cells)}.items()
        if phone.search(v) or email.search(v)
    ] + [k for k, v in raw.items() if email.search(v)]
    t("Claims", "No phone number or email address in any file", not leaks, leaks)
    italian = sorted(p.name for p in root.rglob("*.pdf") if re.search(r"_IT|Scheda", p.name))
    t("Claims", "Only one Italian PDF", italian == ["Navaro_One_Pager_IT.pdf"], italian)
    t(
        "Claims",
        "Every report and the README say that the company is made up",
        all(re.search(r"made-up|made up|inventat", text[k]) for k in [*REPORTS, "README.md"]),
    )
    real = con.execute(
        "SELECT COUNT(*) FROM dim_customer WHERE customer_name NOT LIKE '%(fictional)%'"
    ).fetchone()[0]
    t("Claims", "Every customer is labelled as fictional", real == 0)
    con.close()
    return R


def fingerprint(root):
    """One hash for every table, file and sheet, to compare the builds with each other."""

    def md5(b):
        return hashlib.md5(b).hexdigest()

    con = sqlite3.connect(root / "data" / "warehouse" / "navaro.db")
    fp = {}
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall():
        fp[name] = md5(repr(sorted(map(repr, con.execute(f"SELECT * FROM {name}")))).encode())
    con.close()
    for f in [
        *(root / "data").rglob("*.csv"),
        *(root / "reports" / "docs").glob("*.png"),
        *(root / "reports" / "docs" / n for n in GENERATED_MD if n != "uat_results.md"),
    ]:
        fp[f.relative_to(root).as_posix()] = md5(f.read_bytes())
    for f in [*(root / "data" / "raw").glob("*.xlsx"), root / "excel" / "navaro_fpa_pack.xlsx"]:
        for values in (True, False):
            fp[f"{f.name} {'values' if values else 'formulas'}"] = md5(
                repr(
                    [
                        (w.title, list(w.iter_rows(values_only=True)))
                        for w in openpyxl.load_workbook(f, data_only=values).worksheets
                    ]
                ).encode()
            )
    return fp


def compare_saved(root):
    """The files saved in this folder against a new build. Very small rounding differences between computers are accepted."""
    bad = [
        n
        for n in GENERATED_MD
        if n != "uat_results.md"
        and (ROOT / "reports" / "docs" / n).read_text(encoding="utf-8")
        != (root / "reports" / "docs" / n).read_text(encoding="utf-8")
    ]
    for f in (root / "data").rglob("*.csv"):
        rel = f.relative_to(root)
        sep = ";" if "raw" in rel.parts else ","
        try:
            pd.testing.assert_frame_equal(
                pd.read_csv(ROOT / rel, sep=sep), pd.read_csv(f, sep=sep), rtol=1e-9
            )
        except (AssertionError, FileNotFoundError):
            bad.append(rel.as_posix())
    a, b = (
        openpyxl.load_workbook(r / "excel" / "navaro_fpa_pack.xlsx", data_only=True) for r in (ROOT, root)
    )
    for w in b.worksheets:
        for ra, rb in zip(a[w.title].iter_rows(values_only=True), w.iter_rows(values_only=True), strict=True):
            if any(
                (
                    abs(p - q) > 1e-6 * max(1, abs(q))
                    if isinstance(p, (int, float)) and isinstance(q, (int, float))
                    else p != q
                )
                for p, q in zip(ra, rb)
            ):
                bad.append(f"{w.title}: {rb[0]}")
    return bad


def one_run(i):
    start = time.time()
    zone, language = SETTINGS[i % len(SETTINGS)]
    with tempfile.TemporaryDirectory(prefix="navaro_") as tmp:
        root = Path(tmp) / FOLDERS[(i // len(SETTINGS)) % len(FOLDERS)]
        skip = {
            "data",
            "excel",
            "__pycache__",
            ".venv",
            ".git",
            *GENERATED_MD,
            "o2c_as_is.png",
            "o2c_to_be.png",
        }
        shutil.copytree(ROOT, root, ignore=lambda d, names: skip & set(names))
        env = {
            **os.environ,
            "PYTHONHASHSEED": str(i),
            "TZ": zone,
            "LC_ALL": language,
            "PYTHONDONTWRITEBYTECODE": "1",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
        }
        p = subprocess.run(
            [sys.executable, "run_all.py"],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if p.returncode or not p.stdout.rstrip().endswith("done"):
            return (
                i,
                [("Run", "run_all.py finishes without errors", False, (p.stdout + p.stderr)[-400:])],
                {},
                [],
                time.time() - start,
            )
        return (
            i,
            [("Run", "run_all.py finishes without errors", True, "")] + check(root),
            fingerprint(root),
            compare_saved(root) if i == 0 else [],
            time.time() - start,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--only", type=int, nargs="*", help="repeat only these build numbers")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args()
    passed, total, failed, first = collections.Counter(), collections.Counter(), [], None
    with cf.ProcessPoolExecutor(a.jobs) as pool:
        done = []
        for f in cf.as_completed(
            [pool.submit(one_run, i) for i in ([n - 1 for n in a.only] if a.only else range(a.runs))]
        ):
            done.append(f.result())
            i, R, _, _, sec = done[-1]
            bad = [r for r in R if not r[2]]
            print(
                f"build {i + 1:>3}: {len(R) - len(bad)}/{len(R)} checks passed, {sec:.0f} s",
                *[f"\n    FAILED {r[1]}: {r[3]}" for r in bad],
                flush=True,
            )
    done.sort()
    base = done[0][2]
    for i, R, fp, _, _ in done:
        R = R + [
            (
                "Run",
                "Same tables, files, formulas and values as the first build",
                bool(fp) and fp == base,
                [k for k in base if fp.get(k) != base[k]] if fp else "this build did not finish",
            )
        ]
        for g, n, ok, note in R:
            total[g, n] += 1
            passed[g, n] += ok
            if not ok:
                failed.append((i + 1, n, note))
    saved = done[0][3]
    total["Run", "The files saved in this folder match a new build"] = 1
    passed["Run", "The files saved in this folder match a new build"] = int(not saved and bool(base))
    if saved:
        failed.append((1, "The files saved in this folder match a new build", saved))
    print()
    [print(f"{passed[k]:>4}/{total[k]:<4} {k[0]:<10} {k[1]}") for k in sorted(total, key=lambda k: k[0])]
    print(*[f"\nFAILED in build {f[0]}: {f[1]}\n    {f[2]}" for f in failed])
    print(f"\n{len(done)} builds, {sum(passed.values()):,} of {sum(total.values()):,} checks passed")
    sys.exit(1 if failed else 0)
