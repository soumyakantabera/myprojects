"""Adds the Charts sheet to excel/navaro_fpa_pack.xlsx: the charts of the documents, one after another, each next to its data.
It runs after the workbook has been calculated and leaves the other sheets as they are.
"""

import copy
import sys
import tempfile
import zipfile
from pathlib import Path
import openpyxl
import xlsxwriter
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
INK, GREY, BLUE, RED, GREEN, LINE = "#33384D", "#B9C0CF", "#88B7E5", "#F38B71", "#7FCFAF", "#E4E7EE"
MAIN, REL = (
    "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
)
DRAW = "http://schemas.openxmlformats.org/drawingml/2006/main"
FONT = "IBM Plex Sans Condensed"
PKG, TYPES = (
    "http://schemas.openxmlformats.org/package/2006/relationships",
    "http://schemas.openxmlformats.org/package/2006/content-types",
)

# From a small number to a large one
LOSS, GAIN = ("#F6BBA9", "#EF9F8B", "#E37A61", "#C44E36"), ("#BFDFC8", "#98CBA6", "#6BB182", "#3E8F5E")
SIZE = ("#CFE1F4", "#A3C8EA", "#6FA8DC", "#2F75B5")


def step(share):
    return 3 if share > 0.75 else 2 if share > 0.4 else 1 if share > 0.15 else 0


def by_size(v):
    low, high = min(v), max(v)
    return [min(3, int(4 * (x - low) / (high - low))) if high > low else 2 for x in v]


def shaded_points(rows, colours, points, j, rule):
    """The colour of each bar of series j. Red is bad, green is good and blue is only a size: a darker shade is a larger number."""

    def series(k):
        return [(r[1 + k][1] if isinstance(r[1 + k], tuple) else r[1 + k]) or 0 for r in rows]

    v = series(j)
    if rule == "budget":  # against the series before it
        gap = [a - b for a, b in zip(v, series(j - 1))]
        top = max(abs(g) for g in gap) or 1
        out = [(GAIN if g >= 0 else LOSS)[step(abs(g) / top)] for g in gap]
    elif rule == "minimum":  # against the minimum cash of one million
        top = max(x - 1 for x in v)
        out = [GAIN[step((x - 1) / top)] if x >= 1 else LOSS[step(1 - x)] for x in v]
    elif isinstance(rule, list):  # the distance of each bar from the budget
        top = max(abs(g) for g in rule)
        out = [(GAIN if g >= 0 else LOSS)[step(abs(g) / top)] for g in rule]
    elif rule in ("red", "blue"):
        shown = [x for x in v if x]
        places = iter(by_size(shown))
        out = [(LOSS if rule == "red" else SIZE)[next(places)] if x else colours[j] for x in v]
    else:
        every = [abs(x) for k, c in enumerate(colours) if c in (RED, GREEN) for x in series(k)]
        top = max(every) or 1
        good = [points.get(j, {}).get(i, colours[j]) == GREEN for i in range(len(v))]
        out = [(GAIN if g else LOSS)[step(abs(x) / top)] for g, x in zip(good, v)]
    return [{"fill": {"color": c}, "border": {"none": True}} for c in out]


def draw(path, title, subtitle, charts, dark, light):
    """Writes a workbook with only the Charts sheet. Each chart is a dictionary, see CHARTS below."""
    wb = xlsxwriter.Workbook(path)
    w = wb.add_worksheet("Charts")
    w.set_tab_color(dark)
    made = {}

    def F(**k):
        k = {
            "font_name": FONT,
            "font_size": 11,
            "valign": "vcenter",
            **k,
        }
        key = tuple(sorted(k.items()))
        if key not in made:
            made[key] = wb.add_format(k)
        return made[key]

    w.hide_gridlines(2)
    w.set_zoom(90)
    w.set_default_row(18)
    w.set_column(0, 0, 2)
    w.set_column(1, 8, 12)
    w.set_column(9, 9, 3)
    w.set_column(10, 10, 34)
    w.set_column(11, 14, 15)
    w.set_row(1, 30)
    w.set_row(2, 20)
    for c in range(1, 15):
        w.write_blank(1, c, None, F(bg_color=dark))
        w.write_blank(2, c, None, F(bg_color=light))
    w.write(1, 1, title, F(bold=True, font_size=18, font_color="white", bg_color=dark))
    w.write(2, 1, subtitle, F(bold=True, italic=True, font_color=INK, bg_color=light))
    font = {"name": FONT, "size": 10, "color": INK}
    r, breaks, page = 4, [], 4
    for k, s in enumerate(charts, 1):
        rows, colours, n, fmt = s["rows"], s["colours"], len(s["rows"]), s.get("format", "#,##0;-#,##0;0")
        w.merge_range(
            r,
            1,
            r,
            8,
            f"Chart {k}. {s['title']}",
            F(bold=True, font_size=12, font_color=dark, bg_color=light),
        )
        w.set_row(r, 32)
        for j, h in enumerate(s["heads"]):
            w.write(
                r,
                10 + j,
                h,
                F(
                    bold=True,
                    font_color="white",
                    bg_color=dark,
                    text_wrap=True,
                    **({"align": "right"} if j else {}),
                ),
            )
        extra = 0
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                f = F(
                    bottom=1,
                    bottom_color="#D9D9D9",
                    text_wrap=j == 0,
                    num_format=fmt if j else "@" if isinstance(v, str) else "General",
                    **({"align": "left"} if j == 0 else {}),
                )
                if isinstance(v, tuple):
                    w.write_formula(r + 1 + i, 10 + j, v[0], f, v[1])
                elif v is not None:
                    w.write(r + 1 + i, 10 + j, v, f)
            first = row[0][1] if isinstance(row[0], tuple) else row[0]
            lines = 1 + str(first).count("\n")
            if lines > 1:
                w.set_row(r + 1 + i, 15 * lines)
                extra += 15 * lines - 18
        w.merge_range(
            r + n + 2,
            10,
            r + n + 2,
            14,
            "",
            F(text_wrap=True, italic=True, font_color="#595959", bg_color=light, valign="top"),
        )
        w.write(
            r + n + 2,
            10,
            s["note"],
            F(text_wrap=True, italic=True, font_color="#595959", bg_color=light, valign="top"),
        )
        w.set_row(r + n + 2, 34)
        stacked, line, bar = s.get("stacked"), s.get("type") == "line", s.get("type") == "bar"
        c = wb.add_chart({"type": s.get("type", "column"), **({"subtype": "stacked"} if stacked else {})})
        for j, colour in enumerate(colours):
            q = {
                "name": ["Charts", r, 11 + j],
                "categories": ["Charts", r + 1, 10, r + n, 10],
                "values": ["Charts", r + 1, 11 + j, r + n, 11 + j],
            }
            if line:
                q["line"] = {
                    "color": colour,
                    "width": 2.75,
                    **({"dash_type": "dash"} if j in s.get("dashed", ()) else {}),
                }
            else:
                q.update(
                    gap=s.get("gap", 45),
                    overlap=100 if stacked or s.get("over") else 0,
                    border={"none": True},
                    fill={"color": colour} if colour else {"none": True},
                )
                if j in s.get("points", {}):
                    q["points"] = [
                        {"fill": {"color": s["points"][j].get(i, colour)}, "border": {"none": True}}
                        for i in range(n)
                    ]
                rule = s.get("shade", {}).get(j)
                if rule == "budget":
                    q["fill"] = {"color": GAIN[2]}
                if rule or (colour in (RED, GREEN) and not s.get("legend")):
                    q["points"] = shaded_points(rows, colours, s.get("points", {}), j, rule)
            if j in s.get("labels", {}):
                q["data_labels"] = {
                    "value": True,
                    "num_format": s["labels"][j],
                    "font": {**font, "bold": True},
                    **({"position": "right"} if line else {} if stacked else {"position": "outside_end"}),
                }
            c.add_series(q)
        numbers = [v[1] if isinstance(v, tuple) else v for row in rows for v in row[1:] if v is not None]
        axis = s.get("axis") or ({"min": 0} if min(numbers) >= 0 else {})  # bars start at zero
        grid = bool(s.get("grid"))
        x = {
            "num_font": font,
            "line": {"color": "#8A90A3"},
            "major_tick_mark": "none",
            "label_position": s.get("months", "low"),
        }
        y = {
            "num_font": {**font, "color": "#6B7285"},
            "visible": grid,
            "major_gridlines": {"visible": grid, "line": {"color": LINE}},
            "line": {"none": True},
            "major_tick_mark": "none",
            **axis,
        }
        if bar:
            c.set_y_axis({**x, "reverse": True, "major_gridlines": {"visible": False}})
            c.set_x_axis({**y, "visible": False, "major_gridlines": {"visible": False}})
        else:
            c.set_x_axis(x)
            c.set_y_axis(y)
        c.set_title({"none": True})
        c.set_legend({"position": "top", "font": font} if s.get("legend") else {"none": True})
        c.set_chartarea({"border": {"none": True}, "fill": {"color": "white"}})
        c.set_size({"width": 700, "height": 330})
        w.insert_chart(
            r + 1,
            1,
            c,
            {"x_offset": 4, "y_offset": 6, "object_position": 2, "description": f"Chart {k}: {s['title']}"},
        )
        height = max(int(17 - extra / 18), n + 4) + 1
        size = height + extra / 18 + 1
        if page + size > 47:
            breaks.append(r)
            page = 0
        page += size
        r += height
    w.set_landscape()
    w.set_paper(9)
    w.fit_to_pages(1, 0)
    w.set_h_pagebreaks(breaks)
    w.set_footer("&R&9&A, page &P")
    wb.close()


def explicit(xml):
    """Writes out the settings that Excel would otherwise guess: visible axes, only values in the labels, no white bars, straight lines."""
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
    root = etree.fromstring(xml)

    def put(parent, tag, value, after):
        """adds a setting behind the last of the elements named in after"""
        old = parent.find(ns + tag)
        if old is not None:
            old.set("val", value)
            return
        at = max([i + 1 for i, e in enumerate(parent) if etree.QName(e).localname in after.split()] or [0])
        parent.insert(at, etree.Element(ns + tag, val=value))

    put(root, "roundedCorners", "0", "date1904 lang")
    for c in root.iter(ns + "chart"):
        put(c, "dispBlanksAs", "gap", "plotArea legend plotVisOnly")
    for t in ("title", "legend"):
        for e in root.iter(ns + t):
            put(e, "overlay", "0", "tx layout legendPos legendEntry")
    for t in ("catAx", "valAx"):
        for e in root.iter(ns + t):
            if e.find(ns + "delete") is None:
                put(e, "delete", "0", "axId scaling")
            put(
                e,
                "minorTickMark",
                "none",
                "axId scaling delete axPos majorGridlines minorGridlines title numFmt majorTickMark",
            )
    for t in ("barChart", "lineChart"):
        for e in root.iter(ns + t):
            put(e, "varyColors", "0", "barDir grouping")
    for bars in root.iter(ns + "barChart"):
        for s in bars.iter(ns + "ser"):
            put(s, "invertIfNegative", "0", "idx order tx spPr")
        for p in bars.iter(ns + "dPt"):
            put(p, "invertIfNegative", "0", "idx")
    for lines in root.iter(ns + "lineChart"):
        for s in lines.iter(ns + "ser"):
            put(s, "smooth", "0", "idx order tx spPr marker dPt dLbls trendline errBars cat val")
    for d in root.iter(ns + "dLbls"):
        before = "numFmt spPr txPr dLblPos"
        bars = d.getparent().getparent()
        if bars.tag == ns + "barChart" and bars.find(ns + "grouping").get("val") == "clustered":
            put(d, "dLblPos", "outEnd", "numFmt spPr txPr")
        for tag in (
            "showLegendKey",
            "showVal",
            "showCatName",
            "showSerName",
            "showPercent",
            "showBubbleSize",
        ):
            put(d, tag, "1" if tag == "showVal" else "0", before)
            before += " " + tag
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def default_font(styles, theme):
    """Makes the font of the project the default of the workbook, also for text that is typed later.
    At size 10 its digits are as wide as those of Calibri 11, so the columns keep their width."""
    for i, f in enumerate(styles.find(f"{{{MAIN}}}fonts")):
        name = f.find(f"{{{MAIN}}}name")
        if name.get("val") in ("Calibri", "Arial"):
            name.set("val", FONT)
        if i == 0:
            f.find(f"{{{MAIN}}}sz").set("val", "10")
    for e in theme.iter(f"{{{DRAW}}}majorFont", f"{{{DRAW}}}minorFont"):
        e.find(f"{{{DRAW}}}latin").set("typeface", FONT)


def insert(book, sheet, before):
    """Copies the Charts sheet into the workbook, before the sheet with the given name. The other sheets keep their bytes."""
    a, b = (
        {i.filename: z.read(i) for i in z.infolist()} for z in (zipfile.ZipFile(book), zipfile.ZipFile(sheet))
    )
    X, m = etree.fromstring, lambda t: f"{{{MAIN}}}{t}"

    def out(e):
        return etree.tostring(e, xml_declaration=True, encoding="UTF-8", standalone=True)

    # formats: added at the end of each list, so the numbers of the old ones do not change
    sa, sb = X(a["xl/styles.xml"]), X(b["xl/styles.xml"])
    shift = {}
    for t in ("fonts", "fills", "borders"):
        p, q = sa.find(m(t)), sb.find(m(t))
        shift[t] = len(p)
        for e in q:
            p.append(copy.deepcopy(e))
        p.set("count", str(len(p)))
    codes = {}
    old = sa.find(m("numFmts"))
    new = sb.find(m("numFmts"))
    if new is not None:
        if old is None:
            old = etree.Element(m("numFmts"))
            sa.insert(0, old)
        top = max([163] + [int(e.get("numFmtId")) for e in old])
        for i, e in enumerate(new, 1):
            codes[e.get("numFmtId")] = str(top + i)
            e = copy.deepcopy(e)
            e.set("numFmtId", str(top + i))
            old.append(e)
        old.set("count", str(len(old)))
    p = sa.find(m("cellXfs"))
    base = len(p)
    for e in sb.find(m("cellXfs")):
        e = copy.deepcopy(e)
        e.set("xfId", "0")
        e.set("numFmtId", codes.get(e.get("numFmtId"), e.get("numFmtId")))
        for t, n in (("fonts", "fontId"), ("fills", "fillId"), ("borders", "borderId")):
            e.set(n, str(int(e.get(n)) + shift[t]))
        p.append(e)
    p.set("count", str(len(p)))
    theme = X(a["xl/theme/theme1.xml"])
    default_font(sa, theme)
    a["xl/styles.xml"], a["xl/theme/theme1.xml"] = out(sa), out(theme)
    # the sheet, with its texts written in the cells
    texts = ["".join(t.text or "" for t in s.iter(m("t"))) for s in X(b["xl/sharedStrings.xml"])]
    s = X(b["xl/worksheets/sheet1.xml"])
    for v in s.iter(m("sheetView")):
        v.attrib.pop("tabSelected", None)
    for c in s.iter(m("c")):
        c.set("s", str(int(c.get("s", 0)) + base))
        if c.get("t") == "s":
            v = c.find(m("v"))
            text = texts[int(v.text)]
            c.remove(v)
            c.set("t", "inlineStr")
            t = etree.SubElement(etree.SubElement(c, m("is")), m("t"))
            t.text = text
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    a["xl/worksheets/charts.xml"] = out(s)
    a["xl/worksheets/_rels/charts.xml.rels"] = b["xl/worksheets/_rels/sheet1.xml.rels"].replace(
        b"drawing1.xml", b"charts.xml"
    )
    a["xl/drawings/charts.xml"] = b["xl/drawings/drawing1.xml"]
    a["xl/drawings/_rels/charts.xml.rels"] = (
        b["xl/drawings/_rels/drawing1.xml.rels"]
        .replace(b"/chart", b"/documents_chart")
        .replace(b"relationships/documents_chart", b"relationships/chart")
        .replace(b"/documents_charts/", b"/charts/")
        .replace(b"../charts/chart", b"../charts/documents_chart")
    )
    ct = X(a["[Content_Types].xml"])

    def add(part, kind):
        return etree.SubElement(
            ct,
            f"{{{TYPES}}}Override",
            PartName=part,
            ContentType=f"application/vnd.openxmlformats-officedocument.{kind}+xml",
        )

    for f in b:
        if f.startswith("xl/charts/chart"):
            name = "xl/charts/documents_" + f.rsplit("/", 1)[1]
            a[name] = explicit(b[f])
            add("/" + name, "drawingml.chart")
    add("/xl/worksheets/charts.xml", "spreadsheetml.worksheet")
    add("/xl/drawings/charts.xml", "drawing")
    a["[Content_Types].xml"] = out(ct)
    rels = X(a["xl/_rels/workbook.xml.rels"])
    etree.SubElement(
        rels,
        f"{{{PKG}}}Relationship",
        Id="rIdCharts",
        Type=REL + "/worksheet",
        Target="worksheets/charts.xml",
    )
    a["xl/_rels/workbook.xml.rels"] = out(rels)
    book_xml = X(a["xl/workbook.xml"])
    sheets = book_xml.find(m("sheets"))
    names = [e.get("name") for e in sheets]
    at = names.index(before)
    e = etree.Element(
        m("sheet"),
        {
            "name": "Charts",
            "sheetId": str(max(int(i.get("sheetId")) for i in sheets) + 1),
            f"{{{REL}}}id": "rIdCharts",
        },
    )
    sheets.insert(at, e)
    for d in book_xml.iter(m("definedName")):
        if int(d.get("localSheetId", -1)) >= at:
            d.set("localSheetId", str(int(d.get("localSheetId")) + 1))
    a["xl/workbook.xml"] = out(book_xml)
    with zipfile.ZipFile(book, "w", zipfile.ZIP_DEFLATED) as z:
        for f, data in a.items():
            z.writestr(f, data)


def navaro():
    """The fourteen charts. The cash forecast, the channels and the EBITDA are linked to the other sheets, the rest comes from the warehouse."""
    sys.path.insert(0, str(ROOT / "src"))
    import figures

    f = figures.load(ROOT)
    x = openpyxl.load_workbook(ROOT / "excel" / "navaro_fpa_pack.xlsx", data_only=True)

    def link(sheet, cell, by=1):
        return (f"={sheet}!{cell}" + (f"/{by}" if by != 1 else ""), x[sheet][cell].value / by)

    M = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    IT = "Gen Feb Mar Apr Mag Giu Lug Ago Set".split()
    eb = f["eb"]
    ebitda = [round(v / 1000, 1) for v in eb.ebitda]
    gap = [round(v / 1000, 1) for v in eb.difference.cumsum()]

    def bridge(names, comma=False):
        steps = [
            f["discounts"],
            f["slow_margin"],
            f["other_sales"],
            -f["material_price"],
            -f["other_production"],
            f["opex_saving"],
        ]
        level, rows = f["ebitda_budget"], []

        def m(v):
            return (f"{v / 1e6:.2f}m").replace(".", "," if comma else ".")

        rows.append([f"{names[0]}\n{m(level)}", 0, link("PnL_BvA", "B24"), 0, 0])
        for n, v in zip(names[1:-1], steps):
            new = level + v
            rows.append(
                [
                    f"{n}\n{'+' if v > 0 else chr(8722)}{abs(v) / 1000:.0f}k",
                    round(min(level, new)),
                    0,
                    round(max(-v, 0)),
                    round(max(v, 0)),
                ]
            )
            level = new
        return rows + [[f"{names[-1]}\n{m(level)}", 0, link("PnL_BvA", "C24"), 0, 0]]

    g = f["product_gap"].gap / 1000
    low, others = g[["P16", "P05", "T07"]], g.drop(["P16", "P05", "T07"])
    slow = [round(v, 1) for v in low]
    k = '+#,##0"k";\u2212#,##0"k"'
    signed = "+#,##0;\u2212#,##0"
    names = [f["product_gap"].name[s] for s in ("P16", "P05", "T07")]
    ch = f["channel"]
    vm = f["var_month"]
    sm = f["slow_month"].tail(12)
    disc = (
        __import__("pandas")
        .read_sql(
            "SELECT month, 1 - SUM(revenue) / SUM(list_value) d FROM fact_sales WHERE channel = 'GDO' GROUP BY 1 ORDER BY 1",
            __import__("sqlite3").connect(ROOT / "data" / "warehouse" / "navaro.db"),
        )
        .d
    )
    B = {
        "stacked": True,
        "gap": 40,
        "colours": [None, BLUE, RED, GREEN],
        "heads": ["Step", "Hidden base", "Total", "Lower", "Higher"],
    }
    P = {
        "type": "bar",
        "colours": [RED],
        "labels": {0: k},
        "axis": {"min": -560, "max": 60},
        "heads": ["Product", "Difference"],
        "format": "#,##0.0;-#,##0.0",
    }
    N = {
        "colours": [RED],
        "labels": {0: signed},
        "gap": 35,
        "months": "high",
        "heads": ["Month", "Difference"],
        "format": "#,##0.0;-#,##0.0",
    }
    return [
        {
            "title": "EBITDA by month, EUR thousand",
            "heads": ["Month", "EBITDA"],
            "rows": [[M[i], v] for i, v in enumerate(ebitda)],
            "colours": [BLUE],
            "shade": {0: [g - (gap[i - 1] if i else 0) for i, g in enumerate(gap)]},
            "labels": {0: "#,##0"},
            "gap": 30,
            "format": "#,##0.0",
            "note": "Every month was below budget, and a darker red is further below. From July, when the raw material got more expensive, the gap grew.",
        },
        {
            "title": "EBITDA against budget, added up month by month, EUR thousand",
            **N,
            "rows": [[M[i], v] for i, v in enumerate(gap)],
            "note": "Navaro was behind the budget from January. After June the gap grew much faster.",
        },
        {
            "title": "EBITDA from budget to actual, January to September 2026, EUR",
            **B,
            "rows": bridge(
                [
                    "Budget",
                    "Supermarket\ndiscounts",
                    "Three slow\nproducts",
                    "Other\nsales",
                    "Raw material\nprice",
                    "Other\nproduction",
                    "Operating\ncosts",
                    "Actual",
                ]
            ),
            "note": "Discounts to supermarkets cost the most. Read it from left to right: red takes profit away, green adds some back.",
        },
        {
            "title": "Revenue against budget by product, January to September 2026, EUR thousand",
            **P,
            "axis": {"min": -1000, "max": 650},
            "labels": {0: signed},
            "points": {0: {4: GREEN}},
            "rows": [[a, b] for a, b in zip(names, slow)]
            + [
                [f"{(others < 0).sum()} other products, below budget", round(others[others < 0].sum(), 1)],
                [f"{(others >= 0).sum()} other products, above budget", round(others[others >= 0].sum(), 1)],
            ],
            "note": "Three products alone are most of the missing sales. The others are partly up and partly down.",
        },
        {
            "title": "Revenue from January to September 2026, EUR million",
            "heads": ["Channel", "Budget", "Actual (green above budget, red below)"],
            "rows": [
                [n, round(ch.budget[c] / 1e6, 2), round(ch.revenue[c] / 1e6, 2)]
                for n, c in (
                    ("Supermarkets", "GDO"),
                    ("Online shops", "E-commerce"),
                    ("Wholesalers", "Wholesaler"),
                )
            ],
            "colours": [GREY, BLUE],
            "shade": {1: "budget"},
            "labels": {0: "0.00", 1: "0.00"},
            "gap": 60,
            "legend": True,
            "format": "0.00",
            "note": "Supermarkets are the big one, and they are the ones below budget. The online shops did better than planned.",
        },
        {
            "title": "Average discount to supermarkets, January 2025 to September 2026",
            "type": "line",
            "heads": ["Month", "Average discount", "Budget 2026"],
            "rows": [[M[i % 12], round(d * 100, 1), 24 if i > 11 else None] for i, d in enumerate(disc)],
            "colours": [INK, "#B84A30"],
            "dashed": (1,),
            "legend": True,
            "grid": True,
            "axis": {"min": 20, "max": 30, "major_unit": 2, "num_format": '0"%"'},
            "format": "0.0",
            "note": "The discount went up in January 2026 and stayed there. The budget still had 24%.",
        },
        {
            "title": "Production costs above standard by month, EUR thousand",
            "stacked": True,
            "heads": ["Month", "Other production costs", "Raw material price"],
            "rows": [
                [M[i], round(o / 1000, 1), round(max(p, 0) / 1000, 1)]
                for i, (p, o) in enumerate(zip(vm.mp, vm.other))
            ],
            "shade": {1: "red"},
            "colours": [GREY, RED],
            "legend": True,
            "grid": True,
            "axis": {"min": 0, "max": 160, "major_unit": 40, "num_format": "#,##0"},
            "format": "#,##0.0",
            "note": "The grey part is more or less the same every month. The red part, the raw material, starts in July.",
        },
        {
            "title": "The three slow products, October 2025 to September 2026, thousand units",
            "heads": ["Month", "Made or bought", "Sold"],
            "rows": [
                [M[int(i[-2:]) - 1], round(a / 1000, 1), round(b / 1000, 1)]
                for i, a, b in zip(sm.index, sm.made, sm.sold)
            ],
            "colours": [RED, BLUE],
            "shade": {0: "red", 1: "blue"},
            "legend": True,
            "grid": True,
            "axis": {"min": 0, "max": 100, "major_unit": 25, "num_format": "#,##0"},
            "format": "0.0",
            "note": "Sales went from 77 to 19 thousand units a month, but production did not slow down. That is why the stock grew.",
        },
        {
            "title": "Forecast cash at the end of each month, October 2026 to September 2027, EUR million",
            "heads": ["Month", "Cash at the end of the month"],
            "rows": [
                [M[(9 + i) % 12], link("Cash_Calendar", f"{c}44", 1000000)]
                for i, c in enumerate("CDEFGHIJKLMN")
            ],
            "colours": [BLUE],
            "points": {0: {2: RED}},
            "shade": {0: "minimum"},
            "labels": {0: "0.0"},
            "axis": {"min": 0, "max": 3.5},
            "format": "0.00",
            "note": "December is the month to watch: extra salary, VAT advance and a loan repayment all fall together.",
        },
        {
            "title": "Duplicated invoice lines found in the sales file",
            "heads": ["Way of looking", "Duplicated lines found"],
            "rows": [["Comparing whole rows", f["dup_exact"]], ["After cleaning", f["dup_rows"]]],
            "colours": [GREY],
            "points": {0: {1: BLUE}},
            "labels": {0: "0"},
            "gap": 70,
            "axis": {"min": 0, "max": 120},
            "note": "Some copies had a different date format, so a simple comparison missed almost half of them.",
        },
        {
            "title": "Revenue against budget by product, EUR thousand",
            **P,
            "rows": [[a, b] for a, b in zip(names, slow)]
            + [["The other 27 products", round(others.sum(), 1)]],
            "note": "The short version of chart 4, for the one-pager.",
        },
        {
            "title": "EBITDA dal budget al consuntivo, gennaio-settembre 2026, euro",
            **B,
            "rows": bridge(
                [
                    "Budget",
                    "Sconti ai\nsupermercati",
                    "Tre prodotti\nfermi",
                    "Altre\nvendite",
                    "Prezzo\nmateria prima",
                    "Altri costi di\nproduzione",
                    "Costi\noperativi",
                    "Consuntivo",
                ],
                True,
            ),
            "note": "Chart 3 in Italian, for the Italian one-pager.",
        },
        {
            "title": "Differenza di EBITDA sommata per mese, migliaia di euro",
            **N,
            "heads": ["Mese", "Differenza"],
            "rows": [[IT[i], v] for i, v in enumerate(gap)],
            "note": "Chart 2 in Italian.",
        },
        {
            "title": "Ricavi rispetto al budget per prodotto, migliaia di euro",
            **P,
            "heads": ["Prodotto", "Differenza"],
            "rows": [[a, b] for a, b in zip(("Detergente superfici 5", "Bucato 5", "Accessorio 7"), slow)]
            + [["Gli altri 27 prodotti", round(others.sum(), 1)]],
            "note": "Chart 11 in Italian.",
        },
    ]


if __name__ == "__main__":
    if "Charts" in openpyxl.load_workbook(ROOT / "excel" / "navaro_fpa_pack.xlsx", read_only=True).sheetnames:
        sys.exit("The workbook already has its Charts sheet")
    with tempfile.TemporaryDirectory() as tmp:
        sheet = Path(tmp) / "charts.xlsx"
        draw(
            sheet,
            "Charts",
            "The charts of the documents, one after another. Each one is next to its data",
            navaro(),
            "#548235",
            "#C6E0B4",
        )
        insert(ROOT / "excel" / "navaro_fpa_pack.xlsx", sheet, "Checks")
    print("Charts sheet added")
