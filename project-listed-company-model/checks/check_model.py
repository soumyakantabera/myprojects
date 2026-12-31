"""Works out the main results of the Excel model a second time, from the typed numbers only.

Save the workbook in Excel first, then:  python checks/check_model.py excel/Interpump_Model.xlsx
The results go to checks/python_results.csv, which the Checks sheet reads with Data > Refresh All, and to checks/python_report.md.
The exit code is 0 if every number agrees and 1 if one is different.
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import median
import numpy as np
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
LAY = json.load(open(HERE / "cell_addresses.json"))


def blank(x):
    return x is None or (isinstance(x, str) and x.strip() == "")


def isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def num(x):
    return float(x) if isnum(x) else 0.0


def quartile(vals, q):
    return float(np.percentile(vals, q * 25, method="linear"))


def run(path):
    wb = load_workbook(path, data_only=True)
    D, C, FC, CO = wb["Data"], wb["Control"], wb["Forecast"], wb["Conclusions"]
    ctl = {k: C[a].value for k, a in LAY["control"].items()}
    thr = {k: num(CO[a].value) for k, a in LAY["thresholds"].items()}
    R, YC, MR, PC = LAY["data"]["ROW"], LAY["data"]["YCOLS"], LAY["data"]["MROW"], LAY["data"]["PCOL"]
    f = {k: [num(D[f"{c}{R[k]}"].value) for c in YC] for k in LAY["ITEMS"]}
    mk = {k: D[f"E{MR[k]}"].value for k in LAY["MKT"]}
    tax_rate = num(ctl["Tax_Rate"])
    debt_like = num(ctl["Debt_Like"])
    has = f["rev"][2] != 0
    out = {}

    # reclassified statements, 3 years
    ebit = [f["ebitda"][i] - f["da"][i] for i in range(3)]
    twc = [f["rec"][i] + f["inv"][i] - f["pay"][i] for i in range(3)]
    oth = [f["oca"][i] - f["ocl"][i] for i in range(3)]
    fa = [f["ppe"][i] + f["intang"][i] + f["onca"][i] for i in range(3)]
    prov = [f["prov"][i] + f["oncl"][i] for i in range(3)]
    cin = [twc[i] + oth[i] + fa[i] - prov[i] for i in range(3)]
    nfp = [f["std"][i] + f["ltd"][i] - f["cash"][i] for i in range(3)]
    eqt = [f["eq"][i] + f["mino"][i] for i in range(3)]
    out["nfp_fy0"], out["cin_fy0"] = nfp[2], cin[2]

    # ratios
    rev0, ebitda0, int0 = f["rev"][2], f["ebitda"][2], f["int_net"][2]
    out["ebitda_margin_fy0"] = ebitda0 / rev0 if rev0 != 0 else None
    avg_cin = (cin[1] + cin[2]) / 2
    roic = ebit[2] * (1 - tax_rate) / avg_cin if avg_cin != 0 else None
    out["roic_fy0"] = roic
    out["nfp_ebitda_fy0"] = nfp[2] / ebitda0 if ebitda0 > 0 else None
    out["int_cover_fy0"] = ebit[2] / int0 if int0 > 0 else None

    def ccc(i):
        r, c = f["rev"][i], f["cogs"][i]
        if r == 0 or c <= 0:
            return None
        return f["rec"][i] / r * 365 + f["inv"][i] / c * 365 - f["pay"][i] / c * 365

    out["ccc_fy0"] = ccc(2)
    cagr = (rev0 / f["rev"][0]) ** 0.5 - 1 if f["rev"][0] > 0 and rev0 > 0 else None
    out["rev_cagr"] = cagr
    den = f["pay"][2] + f["ocl"][2] + f["std"][2]
    current = (f["cash"][2] + f["rec"][2] + f["inv"][2] + f["oca"][2]) / den if den != 0 else None
    revg = rev0 / f["rev"][1] - 1 if f["rev"][1] > 0 else None
    invg = f["inv"][2] / f["inv"][1] - 1 if f["inv"][1] > 0 else None
    inv_minus = invg - revg if revg is not None and invg is not None else None

    # peers
    peers = []
    for i in range(LAY["data"]["NPEERS"]):
        r = LAY["data"]["PR0"] + i

        def g(k):
            return D[f"{PC[k]}{r}"].value

        mcap = num(g("price")) * num(g("shares")) if num(g("price")) > 0 and num(g("shares")) > 0 else None
        ev = mcap + num(g("nfp")) + num(g("mino")) if mcap is not None and not blank(g("nfp")) else None
        peers.append(
            {
                "ev_ebitda": ev / num(g("ebitda0")) if ev is not None and num(g("ebitda0")) > 0 else None,
                "cagr": (
                    (num(g("rev0")) / num(g("rev_m2"))) ** 0.5 - 1
                    if num(g("rev0")) > 0 and num(g("rev_m2")) > 0
                    else None
                ),
            }
        )
    evm = [p["ev_ebitda"] for p in peers if p["ev_ebitda"] is not None]
    pcg = [p["cagr"] for p in peers if p["cagr"] is not None]
    med_evm = median(evm) if evm else None
    med_cagr = median(pcg) if pcg else None
    out["peer_median_ev_ebitda"] = med_evm

    # beta: industry average, adjusted to the debt of the company
    price, shares = num(mk["price"]), num(mk["shares"])
    mcap_c = price * shares if price > 0 and shares > 0 else None
    bu = wb["Beta"][LAY["beta_unlevered"]].value
    beta_ind = bu * (1 + (1 - tax_rate) * max(nfp[2], 0) / mcap_c) if isnum(bu) and mcap_c else None
    out["beta_ind"] = beta_ind

    # WACC
    meth = ctl["Beta_Method"]
    if meth == "Industry":
        braw = beta_ind
    else:
        braw = num(ctl["Beta_Manual"]) if num(ctl["Beta_Manual"]) != 0 else None
    bused = None if braw is None else (0.67 * braw + 0.33 if ctl["Beta_Adjust"] == "Yes" else braw)
    ke = (
        None
        if blank(ctl["Rf"]) or blank(ctl["ERP"]) or bused is None
        else num(ctl["Rf"]) + bused * num(ctl["ERP"]) + num(ctl["Size_Premium"])
    )
    kd_at = None if blank(ctl["Kd"]) else num(ctl["Kd"]) * (1 - tax_rate)
    wd_mkt = max(nfp[2], 0) / (max(nfp[2], 0) + mcap_c) if mcap_c is not None else None
    wd = wd_mkt if blank(ctl["Target_Wd"]) else num(ctl["Target_Wd"])
    wacc = None if ke is None or kd_at is None or wd is None else (1 - wd) * ke + wd * kd_at
    out["wacc"] = wacc

    # forecast, 5 years
    scen = ctl["Scenario"]
    dr = {}
    for k, rows in LAY["drivers"].items():
        row = rows.get(scen) if scen in ("Base", "Upside", "Downside") else None
        dr[k] = [num(FC[f"{c}{row}"].value) if row else 0.0 for c in LAY["fc_cols"]]
    oth_pct = oth[2] / rev0 if rev0 != 0 else 0.0
    den = f["ni"][2] + f["ni_min"][2]
    min_share = f["ni_min"][2] / den if den != 0 else 0.0
    s = {
        "rev": rev0,
        "nwc": twc[2] + oth[2],
        "fa": fa[2],
        "prov": prov[2],
        "nfp": nfp[2],
        "eq": eqt[2],
        "nig": (f["pbt"][2] - f["tax"][2]) - f["ni_min"][2],
    }
    fcff = []
    ebitda_t = []
    for t in range(5):
        rev = s["rev"] * (1 + dr["g"][t])
        eb = rev * dr["m"][t]
        da = rev * dr["da"][t]
        e = eb - da
        it = s["nfp"] * (dr["ir"][t] if s["nfp"] > 0 else num(ctl["Cash_Rate"]))
        pbt = e - it
        tx = pbt * dr["tax"][t]
        nit = pbt - tx
        nig = nit - nit * min_share
        nwc = rev * dr["dso"][t] / 365 + rev * dr["dio"][t] / 365 - rev * dr["dpo"][t] / 365 + rev * oth_pct
        capex = rev * dr["capex"][t]
        dnwc = nwc - s["nwc"]
        div = max(0.0, s["nig"]) * dr["pay"][t]
        netcf = eb - tx - dnwc - capex - it - div
        fcff.append(e * (1 - tax_rate) + da - capex - dnwc)
        ebitda_t.append(eb)
        if t == 0:
            nfp_fy1, min_fy1, div_fy1 = s["nfp"] - netcf, nit * min_share, div
        s = {
            "rev": rev,
            "nwc": nwc,
            "fa": s["fa"] + capex - da,
            "prov": s["prov"],
            "nfp": s["nfp"] - netcf,
            "eq": s["eq"] + nit - div,
            "nig": nig,
        }
    out.update(
        {
            "rev_fy5": s["rev"],
            "ebitda_fy5": ebitda_t[-1],
            "nfp_fy5": s["nfp"],
            "equity_fy5": s["eq"],
            "fcff_fy5": fcff[-1],
        }
    )

    # DCF
    tg = None if blank(ctl["TG"]) else num(ctl["TG"])
    pv_fcff = pv_tv = ev = vps = upside = None
    if wacc is not None:
        disc = [t + 1 - (0.5 if ctl["Mid_Year"] == "Yes" else 0) for t in range(5)]
        pv_fcff = sum(c / (1 + wacc) ** d for c, d in zip(fcff, disc))
        if tg is not None and wacc > tg:
            # same timing as the last cash flow
            pv_tv = fcff[-1] * (1 + tg) / (wacc - tg) / (1 + wacc) ** disc[-1]
            ev = pv_fcff + pv_tv
            # roll the equity value from FY0 year end to the valuation date
            vd, fy = (
                ctl["Valuation_Date"],
                ctl["Last_FY"],
            )
            roll = 0.0 if blank(vd) or blank(fy) else max(0.0, (vd - datetime(int(fy), 12, 31)).days / 365)
            vps = (ev - nfp[2] - f["mino"][2] - debt_like) * (1 + ke) ** roll / shares if shares > 0 else None
            upside = vps / price - 1 if vps is not None and price > 0 else None
            # second way: start from the end of the first forecast year, with the net debt forecast for that date
            if shares > 0:
                ev_1 = sum(c / (1 + wacc) ** d for c, d in zip(fcff[1:], disc)) + fcff[-1] * (1 + tg) / (
                    wacc - tg
                ) / (1 + wacc) ** disc[-2]
                vps_1 = (ev_1 - nfp_fy1 - f["mino"][2] - min_fy1 - debt_like) / shares * (1 + ke) ** (roll - 1)
                out["second_way"] = (vps_1, vps - div_fy1 / shares)
    out.update({"pv_fcff": pv_fcff, "pv_tv": pv_tv, "ev_dcf": ev, "vps_dcf": vps})
    out["vps_ev_ebitda"] = (
        (med_evm * ebitda0 - nfp[2] - f["mino"][2] - debt_like) / shares
        if med_evm is not None and ebitda0 > 0 and shares > 0
        else None
    )

    # conclusions, with the same rules as the Conclusions sheet
    def band3(x, hi, lo, a, b, c, ge=True):
        return a if x >= hi else (b if x >= lo else c)

    v = {}
    v["liquidity"] = (
        "n/a"
        if not has or current is None
        else band3(
            current, thr["Liq_Hi"], thr["Liq_Lo"], "Comfortable", "Adequate", "Tight: check working capital"
        )
    )
    if not has:
        v["leverage"] = "n/a"
    elif ebitda0 <= 0:
        v["leverage"] = "High: EBITDA negative"
    elif nfp[2] <= 0:
        v["leverage"] = "Low: net cash"
    else:
        x = nfp[2] / ebitda0
        v["leverage"] = (
            "Low" if x <= thr["Lev_Lo"] else ("Moderate" if x <= thr["Lev_Hi"] else "High: covenant risk")
        )
    if not has:
        v["debt_service"] = "n/a"
    elif int0 <= 0:
        v["debt_service"] = "Strong: no net interest cost"
    else:
        v["debt_service"] = band3(ebit[2] / int0, thr["Cov_Hi"], thr["Cov_Lo"], "Strong", "Adequate", "Weak")
    if roic is None or wacc is None:
        v["value_creation"] = "n/a"
    else:
        d = roic - wacc
        v["value_creation"] = (
            "Creates value"
            if d > thr["ROIC_Band"]
            else ("Neutral" if d >= -thr["ROIC_Band"] else "Destroys value")
        )
    if cagr is None or med_cagr is None:
        v["growth"] = "n/a"
    else:
        d = cagr - med_cagr
        v["growth"] = (
            "Faster than peers"
            if d > thr["Growth_Band"]
            else ("In line with peers" if d >= -thr["Growth_Band"] else "Slower than peers")
        )
    c0, c2 = ccc(0), ccc(2)
    if c0 is None or c2 is None:
        v["working_capital"] = "n/a (no cost of sales)"
    else:
        d = c2 - c0
        v["working_capital"] = (
            "Cash tied up" if d > thr["CCC_Band"] else ("Stable" if d >= -thr["CCC_Band"] else "Improving")
        )
    v["inventory"] = (
        "n/a"
        if inv_minus is None
        else ("Build-up: watch margins" if inv_minus > thr["Inv_Thr"] else "No build-up")
    )
    if upside is None:
        v["valuation"] = "n/a"
    else:
        v["valuation"] = (
            "DCF above the price"
            if upside > thr["Val_Band"]
            else ("DCF close to the price" if upside >= -thr["Val_Band"] else "DCF below the price")
        )
    ev_c = mcap_c + nfp[2] + f["mino"][2] + debt_like if mcap_c is not None else None
    c_evm = ev_c / ebitda0 if ev_c is not None and ebitda0 > 0 else None
    if c_evm is None or med_evm is None:
        v["relative"] = "n/a"
    else:
        d = c_evm / med_evm - 1
        v["relative"] = (
            "Premium to peers"
            if d > thr["Rel_Band"]
            else ("In line with peers" if d >= -thr["Rel_Band"] else "Discount to peers")
        )
    cons = num(mk["cons_ebitda1"])
    if not has or cons <= 0:
        v["consensus"] = "No consensus data"
    else:
        d = ebitda_fy1(f, dr, rev0) / cons - 1
        v["consensus"] = (
            "Above consensus"
            if d > thr["Cons_Band"]
            else ("In line with consensus" if d >= -thr["Cons_Band"] else "Below consensus")
        )
    if "n/a" in (v["leverage"], v["debt_service"], v["liquidity"]):
        v["credit"] = "n/a"
    else:

        def first(s_):
            return s_.split(":")[0]

        p = (
            {"Low": 2, "Moderate": 1}.get(first(v["leverage"]), 0)
            + {"Strong": 2, "Adequate": 1}.get(first(v["debt_service"]), 0)
            + {"Comfortable": 2, "Adequate": 1}.get(first(v["liquidity"]), 0)
        )
        v["credit"] = "Comfortable" if p >= 5 else ("Watch" if p >= 3 else "Concern")
    for k, val in v.items():
        out[f"verdict_{k}"] = val
    return wb, out


def ebitda_fy1(f, dr, rev0):
    return rev0 * (1 + dr["g"][0]) * dr["m"][0]


def compare(wb, out):
    rows, bad = [], 0
    for k in LAY["pykeys"]:
        sh, ref = LAY["pyrefs"][k].split("!")
        ex = wb[sh][ref].value
        py = out.get(k)
        if isinstance(py, str) or isinstance(ex, str) and not blank(ex):
            ok = (py == ex) or (blank(ex) and py is None)
        elif py is None:
            ok = blank(ex)
        elif not isnum(ex):
            ok = False
        else:
            ok = abs(py - ex) <= 0.001 * max(1.0, abs(ex))
        bad += 0 if ok else 1
        rows.append((k, py, ex, "OK" if ok else "CHECK"))
    return rows, bad


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python checks/check_model.py excel/Interpump_Model.xlsx")
    if not Path(sys.argv[1]).is_file():
        sys.exit(f"The file {sys.argv[1]} was not found.")
    wb, out = run(sys.argv[1])
    with open(HERE / "python_results.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "num_value", "text_value"])
        for k in LAY["pykeys"]:
            val = out.get(k)
            if val is None:
                w.writerow([k, "", "blank"])
            elif isinstance(val, str):
                w.writerow([k, "", val])
            else:
                w.writerow([k, repr(round(float(val), 10)), ""])
    rows, bad = compare(wb, out)

    def fmt(x):
        return "" if x is None else (f"{x:,.4f}" if isnum(x) else str(x))

    rep = [
        "# Python check",
        "",
        f"Workbook: {sys.argv[1]}",
        "",
        f"**{len(rows) - bad} of {len(rows)} agree** (Excel values as last saved).",
        "",
        "| Key | Python | Excel | Status |",
        "|---|---|---|---|",
    ] + [f"| {k} | {fmt(p)} | {fmt(e)} | {s} |" for k, p, e, s in rows]
    (HERE / "python_report.md").write_text("\n".join(rep) + "\n")
    print(
        f"{len(rows) - bad}/{len(rows)} agree | results: checks/python_results.csv | report: checks/python_report.md"
    )
    if out.get("second_way"):
        a, b = out["second_way"]
        print(f"valued from the end of the first forecast year: {a:.2f} a share | model after the dividend of that year: {b:.2f}")
    sys.exit(0 if bad == 0 else 1)
