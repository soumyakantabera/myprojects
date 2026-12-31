"""The look of the workbook: the same colours and spacing on every sheet. It changes only the format, never a value or a formula."""

import math
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles.numbers import NumberFormat
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

COLOURS = {
    "guide": ("1F3864", "B4C6E7"),
    "data": ("2E75B6", "BDD7EE"),
    "work": ("9C6A00", "FFE699"),
    "result": ("548235", "C6E0B4"),
    "check": ("C55A3C", "F8CBAD"),
}


def fill(c):
    return PatternFill("solid", fgColor=c)


GREY, WHITE = Side(style="thin", color="D9D9D9"), Side(style="thin", color="FFFFFF")


def tidy(wb, groups, footer, col=1, heads=("1F5F8B",)):
    """groups: sheet name > kind of sheet. col: the column where the text starts. heads: the fill of the header cells."""
    for ws in wb.worksheets:
        dark, light = COLOURS[groups[ws.title]]
        ws.sheet_properties.tabColor = dark
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 90

        def head(c):
            return c.fill.fill_type and c.fill.fgColor.rgb[-6:] in heads

        used = [
            c.column for r in ws.iter_rows(min_row=3) for c in r if c.value is not None or c.fill.fill_type
        ]
        last = max(used + [col])

        def width(a, b):
            return sum(ws.column_dimensions[L(i)].width or 9 for i in range(a, b + 1))

        wide = last
        while width(col, wide) < 80:
            wide += 1  # room for the title on a narrow sheet
        guide = groups[ws.title] == "guide" and not any(head(c) for r in ws.iter_rows() for c in r)
        # title and subtitle
        for c in range(col, wide + 1):
            ws.cell(1, c).fill = fill(dark)
            ws.cell(2, c).fill = fill(light)
        ws.cell(1, col).font = Font(name="IBM Plex Sans Condensed", size=16, bold=True, color="FFFFFF")
        ws.cell(1, col).alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[1].height = 30
        note = ws.cell(2, col)
        note.font = Font(name="IBM Plex Sans Condensed", size=10, bold=True, italic=True, color="33384D")
        lines = 1
        if (
            note.value
            and wide > col
            and not any(ws.cell(2, c).value is not None for c in range(col + 1, wide + 1))
        ):
            if not any(note.coordinate in m for m in ws.merged_cells.ranges):
                ws.merge_cells(start_row=2, end_row=2, start_column=col, end_column=wide)
            lines = math.ceil(len(str(note.value)) / (width(col, wide) * 1.05))
        elif note.value:
            lines = math.ceil(len(str(note.value)) / (width(col, wide) * 1.05))
        note.alignment = Alignment(vertical="center", indent=1, wrap_text=lines > 1)
        ws.row_dimensions[2].height = max(20, 14 * lines + 4)
        # rows
        for row in ws.iter_rows(min_row=3, max_row=ws.max_row, min_col=col, max_col=last):
            r = row[0].row
            full = [c for c in row if c.value is not None]
            if not full:
                continue
            if any(head(c) for c in row):
                marked = [c.column for c in row if head(c)]
                for c in row:
                    if marked[0] <= c.column <= marked[-1] and not (c.value is not None and not head(c)):
                        c.fill = fill(dark)
                        c.border = Border(left=WHITE, right=WHITE) if c.value is not None else Border()
                        f = c.font
                        c.font = Font(name="IBM Plex Sans Condensed", size=f.sz, bold=True, color="FFFFFF")
                        c.alignment = Alignment(
                            horizontal="left" if c.column == col else "center",
                            vertical="center",
                            wrap_text=True,
                            indent=1 if c.column == col else 0,
                        )
                ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 0, 30)
                continue
            first = full[0]
            if (
                len(full) == 1
                and first.font.b
                and not first.fill.fill_type
                and isinstance(first.value, str)
                and not first.value.startswith("=")
            ):  # the name of a section
                for c in row:
                    c.fill = fill(light)
                first.font = Font(name="IBM Plex Sans Condensed", size=12, bold=True, color=dark)
                first.alignment = Alignment(vertical="center", indent=1)
                ws.row_dimensions[r].height = 21
                continue
            tall = 1
            end = max(c.column for c in row if c.value is not None or c.fill.fill_type)
            for c in row:
                a, text = c.alignment, isinstance(c.value, str) and not c.value.startswith("=")
                word = (
                    isinstance(c.value, str)
                    and c.value.startswith("=")
                    and '"' in c.value
                    and c.number_format == "General"
                )
                w = max(ws.column_dimensions[L(c.column)].width or 9, 110 if guide else 0)
                beside = c.column == last or ws.cell(r, c.column + 1).value is not None
                need = 1
                if text and (a.wrap_text or guide or beside):
                    need = math.ceil(len(c.value) / (w * 1.2))
                tall = max(tall, need)
                side = (
                    a.horizontal
                    if a.horizontal not in (None, "general")
                    else "left" if text else "center" if word else None
                )
                c.alignment = Alignment(
                    horizontal=side,
                    vertical="center",
                    wrap_text=True if need > 1 else None,
                    indent=a.indent or (1 if side == "left" else 0),
                )
                if not guide and c.column <= end:
                    c.border = Border(
                        bottom=GREY, top=c.border.top if c.border.top and c.border.top.style else None
                    )
            ws.row_dimensions[r].height = max(18, 14 * tall + 4)
        if guide:
            ws.column_dimensions[L(col)].width = max(ws.column_dimensions[L(col)].width or 9, 110)
        area = f"{L(col)}4:{L(last)}{ws.max_row}"
        a = f"{L(col)}4"
        ws.conditional_formatting.add(
            area,
            CellIsRule(
                operator="equal", formula=['"OK"'], fill=fill("C6E0B4"), font=Font(color="375623", bold=True)
            ),
        )
        ws.conditional_formatting.add(
            area,
            FormulaRule(
                formula=[f'OR(EXACT({a},"CHECK"),EXACT({a},"BELOW"))'],
                fill=fill("F8CBAD"),
                font=Font(color="9C2B0F", bold=True),
            ),
        )
        (
            ws.page_setup.orientation,
            ws.page_setup.paperSize,
            ws.page_setup.fitToWidth,
            ws.page_setup.fitToHeight,
        ) = ("landscape", 9, 1, 0)
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.oddFooter.left.text, ws.oddFooter.right.text = footer, "&A, page &P"
        ws.sheet_view.selection[0].activeCell = ws.sheet_view.selection[0].sqref = (
            "A1" if not ws.freeze_panes else ws.sheet_view.selection[0].sqref
        )


STRIPES = {"1F3864": "E3E9F5", "2E75B6": "E3EEF9", "9C6A00": "FFF6DC", "548235": "E9F3E1", "C55A3C": "FDEDE6"}
INPUTS = {"EEF3FA": "DEE9F7", "E7EEF6": "CFDDF0"}
LOSS, GAIN = ("FBE4DE", "F6C3B7", "EE9C8A", "E2745E"), ("E4F2E4", "C2E2C5", "95CC9D", "66B274")
AMOUNT, PERCENT = '#,##0;-#,##0;"-"', "0.0%;-0.0%;0.0%"
# sheet, cells, 1 if a positive number is good and -1 if it is bad, the level that counts as zero, format
SHADED = (
    ("PnL_BvA", "D5:D14", 1, 0, AMOUNT),
    ("PnL_BvA", "E5:E14", 1, 0, PERCENT),
    ("PnL_BvA", "D18:D24", 1, 0, AMOUNT),
    ("PnL_BvA", "E18:E24", 1, 0, PERCENT),
    ("PnL_BvA", "D29:D33", -1, 0, AMOUNT),
    ("PnL_BvA", "E29:E33", -1, 0, PERCENT),
    ("PVM_Bridge", "J5:M9", 1, 0, AMOUNT),
    ("PVM_Bridge", "J10:M10", 1, 0, AMOUNT),
    ("Cost_Variances", "F5:G24", -1, 0, AMOUNT),
    ("Cost_Variances", "J5:J24", -1, 0, AMOUNT),
    ("Cost_Variances", "N5:P24", -1, 0, AMOUNT),
    ("Cash_Calendar", "C42:N42", 1, 0, AMOUNT),
    ("Cash_Calendar", "C44:N44", 1, 1000000, AMOUNT),
)


def colour(wb):
    """Stripes in the tables, and red or green for the differences: the larger the difference, the darker the shade."""
    for ws in wb.worksheets:
        stripe, n = None, 0
        for row in ws.iter_rows(min_row=3):
            fills = [c.fill.fgColor.rgb[-6:] if c.fill.fill_type else "" for c in row]
            head = next((f for f in fills if f in STRIPES), None)
            if head or not any(c.value is not None for c in row):
                stripe, n = STRIPES.get(head), 0
                continue
            n += 1
            for c, f in zip(row, fills):
                if f in INPUTS:
                    c.fill = fill(INPUTS[f])
                elif stripe and n % 2 == 0 and not f and c.border.bottom.style:
                    c.fill = fill(stripe)
    for sheet, cells, good, zero, form in SHADED:
        a, b = (f"${x.rstrip('0123456789')}${x.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}" for x in cells.split(":"))
        first = cells.split(":")[0]
        top = f"MAX(MAX({a}:{b}),-MIN({a}:{b}))"
        for step, share in ((3, 0.75), (2, 0.4), (1, 0.15), (0, 0)):
            for sign, shades, ink in ((-good, LOSS, "6B1D12"), (good, GAIN, "1C4A2A")):
                rule = FormulaRule(
                    formula=[f"AND(ISNUMBER({first}),{sign}*({first}-{zero})>{share}*{top})"],
                    fill=PatternFill("solid", fgColor=shades[step], bgColor=shades[step]),
                    font=Font(color=ink),
                )
                rule.dxf.numFmt = NumberFormat(170 if form == PERCENT else 171, form)
                wb[sheet].conditional_formatting.add(cells, rule)
