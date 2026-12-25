// ===== 01 fnSetting  (Power Query: New Source > Blank Query > Advanced Editor, name it fnSetting) =====
// Reads one value from the tControl table on the Control sheet.
(name as text) as any =>
let
    Control = Excel.CurrentWorkbook(){[Name = "tControl"]}[Content],
    Match = Table.SelectRows(Control, each [Setting] = name)
in
    if Table.RowCount(Match) = 0 then error "Setting not found in tControl: " & name else Match{0}[Value]

// ===== 02 fnReadGL  (Power Query: New Source > Blank Query > Advanced Editor, name it fnReadGL) =====
// Reads one ERP trial-balance export: 2 title lines, semicolons, Italian numbers, messy cost-centre codes.
(fileContent as binary, fileName as text) as table =>
let
    Source = Csv.Document(fileContent, [Delimiter = ";", Columns = 7, Encoding = 1252, QuoteStyle = QuoteStyle.None]),
    SkipTitles = Table.Skip(Source, 2),
    Promoted = Table.PromoteHeaders(SkipTitles, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {"Conto", "Descrizione conto", "Centro di costo", "Dare", "Avere", "Saldo"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Conto", Int64.Type}, {"Descrizione conto", type text}, {"Centro di costo", type text}, {"Dare", type number}, {"Avere", type number}, {"Saldo", type number}}, "it-IT"),
    CleanCC = Table.TransformColumns(Typed, {{"Centro di costo", each Text.Upper(Text.Remove(_, {" "})), type text}}),
    MonthText = Text.Middle(fileName, 10, 7),
    AddMonth = Table.AddColumn(CleanCC, "Month", each MonthText, type text),
    AddMonthNum = Table.AddColumn(AddMonth, "MonthNum", each Number.FromText(Text.End(MonthText, 2)), Int64.Type),
    AddFile = Table.AddColumn(AddMonthNum, "SourceFile", each fileName, type text)
in
    AddFile

// ===== 03 qFiles  (Power Query: New Source > Blank Query > Advanced Editor, name it qFiles) =====
// Lists every file in the GL folder and shows which ones the pack uses (re-exports like "(1)" are ignored).
let
    Files = Folder.Files(fnSetting("GL_Folder")),
    Flagged = Table.AddColumn(Files, "Used", each Text.Lower([Extension]) = ".csv" and Text.StartsWith([Name], "GL_export_") and Text.Length([Name]) = 21, type logical),
    Out = Table.SelectColumns(Flagged, {"Name", "Date modified", "Used"})
in
    Out

// ===== 04 qGL  (Power Query: New Source > Blank Query > Advanced Editor, name it qGL) =====
// Combines the monthly GL exports from the folder. Drop a new month's file in the folder, then Refresh All.
let
    FolderPath = fnSetting("GL_Folder"),
    Files = Folder.Files(FolderPath),
    GLOnly = Table.SelectRows(Files, each Text.Lower([Extension]) = ".csv" and Text.StartsWith([Name], "GL_export_") and Text.Length([Name]) = 21),
    Read = Table.AddColumn(GLOnly, "Data", each fnReadGL([Content], [Name])),
    Combined = Table.Combine(Read[Data]),
    AddActual = Table.AddColumn(Combined, "Actual", each if [Conto] < 500000 then -[Saldo] else [Saldo], type number),
    Renamed = Table.RenameColumns(AddActual, {{"Conto", "Account"}, {"Descrizione conto", "AccountName"}, {"Centro di costo", "CostCentre"}})
in
    Renamed

// ===== 05 qControlTotals  (Power Query: New Source > Blank Query > Advanced Editor, name it qControlTotals) =====
// ERP control totals per month: row count, total debits, total credits.
let
    Source = Csv.Document(File.Contents(fnSetting("Control_File")), [Delimiter = ";", Columns = 4, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"row_count", Int64.Type}, {"total_dare", type number}, {"total_avere", type number}}, "it-IT")
in
    Typed

// ===== 06 qGLReconcile  (Power Query: New Source > Blank Query > Advanced Editor, name it qGLReconcile) =====
// Check 1: every month's rows and totals equal the ERP control totals (catches a duplicated or missing file).
let
    Grouped = Table.Group(qGL, {"Month"}, {{"Rows", each Table.RowCount(_), Int64.Type}, {"Dare", each List.Sum([Dare]), type number}, {"Avere", each List.Sum([Avere]), type number}}),
    Joined = Table.NestedJoin(qControlTotals, {"month"}, Grouped, {"Month"}, "GL", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "GL", {"Rows", "Dare", "Avere"}),
    Status = Table.AddColumn(Expanded, "Status", each if [Rows] = [row_count] and Number.Abs([Dare] - [total_dare]) < 1 and Number.Abs([Avere] - [total_avere]) < 1 then "OK" else "CHECK", type text)
in
    Status

// ===== 07 qBudget  (Power Query: New Source > Blank Query > Advanced Editor, name it qBudget) =====
// Approved budget: wide file (one column per month, Italian month names) unpivoted to one row per month.
let
    Year = Text.From(fnSetting("Year")),
    Source = Excel.Workbook(File.Contents(fnSetting("Budget_File")), null, true),
    Sheet = Source{[Item = "Budget", Kind = "Sheet"]}[Data],
    Skipped = Table.Skip(Sheet, 2),
    Promoted = Table.PromoteHeaders(Skipped, [PromoteAllScalars = true]),
    Months = {"Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"},
    Unpivoted = Table.Unpivot(Promoted, Months, "Mese", "Budget"),
    AddNum = Table.AddColumn(Unpivoted, "MonthNum", each List.PositionOf(Months, [Mese]) + 1, Int64.Type),
    AddMonth = Table.AddColumn(AddNum, "Month", each Year & "-" & Text.PadStart(Text.From([MonthNum]), 2, "0"), type text),
    Typed = Table.TransformColumnTypes(AddMonth, {{"Conto", Int64.Type}, {"Centro di costo", type text}, {"Budget", type number}}),
    Renamed = Table.RenameColumns(Typed, {{"Conto", "Account"}, {"Centro di costo", "CostCentre"}}),
    Out = Table.SelectColumns(Renamed, {"Month", "MonthNum", "Account", "CostCentre", "Budget"})
in
    Out

// ===== 08 qFTE  (Power Query: New Source > Blank Query > Advanced Editor, name it qFTE) =====
// Headcount (FTE) actual and budget per cost centre and month, from HR.
let
    Source = Csv.Document(File.Contents(fnSetting("FTE_File")), [Delimiter = ";", Columns = 4, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"cost_centre", type text}, {"fte_actual", type number}, {"fte_budget", type number}}, "it-IT"),
    AddNum = Table.AddColumn(Typed, "MonthNum", each Number.FromText(Text.End([month], 2)), Int64.Type)
in
    AddNum

// ===== 09 qBilling  (Power Query: New Source > Blank Query > Advanced Editor, name it qBilling) =====
// Billing by client and contract currency (actual and budget amounts in the contract currency).
let
    Source = Csv.Document(File.Contents(fnSetting("Billing_File")), [Delimiter = ";", Columns = 6, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"business_unit", type text}, {"client", type text}, {"contract_currency", type text}, {"budget_amount_ccy", type number}, {"actual_amount_ccy", type number}}, "it-IT"),
    AddNum = Table.AddColumn(Typed, "MonthNum", each Number.FromText(Text.End([month], 2)), Int64.Type)
in
    AddNum

// ===== 10 qFX  (Power Query: New Source > Blank Query > Advanced Editor, name it qFX) =====
// Monthly average exchange rates from the ECB Data API (free, no key). Falls back to the cached file when offline.
let
    Year = Text.From(fnSetting("Year")),
    Live = try Table.Buffer(Csv.Document(Web.Contents("https://data-api.ecb.europa.eu/service/data/EXR/M.USD+GBP+CHF.EUR.SP00.A", [Query = [format = "csvdata", startPeriod = Year & "-01", endPeriod = Year & "-12"]]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])) otherwise null,
    Cached = Csv.Document(File.Contents(fnSetting("ECB_Cache_File")), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Raw = if Live = null then Cached else Live,
    Promoted = Table.PromoteHeaders(Raw, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {"CURRENCY", "TIME_PERIOD", "OBS_VALUE"}),
    Typed = Table.TransformColumnTypes(Selected, {{"CURRENCY", type text}, {"TIME_PERIOD", type text}, {"OBS_VALUE", type number}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"CURRENCY", "Currency"}, {"TIME_PERIOD", "Month"}, {"OBS_VALUE", "RateActual"}}),
    Flagged = Table.AddColumn(Renamed, "Source", each if Live = null then "Cached file" else "ECB API (live)", type text)
in
    Flagged

// ===== 11 qBillingFX  (Power Query: New Source > Blank Query > Advanced Editor, name it qBillingFX) =====
// Revenue in EUR at actual ECB rates and at budget rates; the difference is the FX effect.
let
    BudgetFX = Table.TransformColumnTypes(Excel.CurrentWorkbook(){[Name = "tBudgetFX"]}[Content], {{"Currency", type text}, {"BudgetRate", type number}}),
    J1 = Table.NestedJoin(qBilling, {"contract_currency", "month"}, qFX, {"Currency", "Month"}, "FX", JoinKind.LeftOuter),
    E1 = Table.ExpandTableColumn(J1, "FX", {"RateActual"}),
    RateA = Table.AddColumn(E1, "RateA", each if [contract_currency] = "EUR" then 1 else [RateActual], type number),
    J2 = Table.NestedJoin(RateA, {"contract_currency"}, BudgetFX, {"Currency"}, "BFX", JoinKind.LeftOuter),
    E2 = Table.ExpandTableColumn(J2, "BFX", {"BudgetRate"}),
    A1 = Table.AddColumn(E2, "ActualEUR", each Number.Round([actual_amount_ccy] / [RateA], 2), type number),
    A2 = Table.AddColumn(A1, "ActualAtBudgetRateEUR", each Number.Round([actual_amount_ccy] / [BudgetRate], 2), type number),
    A3 = Table.AddColumn(A2, "BudgetEUR", each Number.Round([budget_amount_ccy] / [BudgetRate], 2), type number),
    A4 = Table.AddColumn(A3, "FXEffect", each [ActualEUR] - [ActualAtBudgetRateEUR], type number),
    Out = Table.RemoveColumns(A4, {"RateActual"})
in
    Out

// ===== 12 qMapAccounts  (Power Query: New Source > Blank Query > Advanced Editor, name it qMapAccounts) =====
// Account mapping maintained by the controller on the Map_Accounts sheet.
let
    Source = Excel.CurrentWorkbook(){[Name = "tMapAccounts"]}[Content],
    Typed = Table.TransformColumnTypes(Source, {{"Account", Int64.Type}, {"AccountNameEN", type text}, {"PnL_Line", type text}, {"LineOrder", Int64.Type}})
in
    Typed

// ===== 13 qMapCC  (Power Query: New Source > Blank Query > Advanced Editor, name it qMapCC) =====
// Cost-centre mapping maintained on the Map_CostCentres sheet.
let
    Source = Excel.CurrentWorkbook(){[Name = "tMapCC"]}[Content],
    Typed = Table.TransformColumnTypes(Source, {{"CostCentre", type text}, {"CCName", type text}, {"BusinessUnit", type text}, {"Function", type text}})
in
    Typed

// ===== 14 qFact  (Power Query: New Source > Blank Query > Advanced Editor, name it qFact) =====
// One table for the pack: actual and budget per month, account and cost centre, mapped to P&L lines.
let
    Act = Table.Group(qGL, {"Month", "MonthNum", "Account", "CostCentre"}, {{"Actual", each List.Sum([Actual]), type number}}),
    ActKey = Table.AddColumn(Act, "Key", each [Month] & "|" & Text.From([Account]) & "|" & [CostCentre], type text),
    BudKey = Table.AddColumn(qBudget, "Key", each [Month] & "|" & Text.From([Account]) & "|" & [CostCentre], type text),
    Keys = Table.Distinct(Table.Combine({Table.SelectColumns(ActKey, {"Key", "Month", "MonthNum", "Account", "CostCentre"}), Table.SelectColumns(BudKey, {"Key", "Month", "MonthNum", "Account", "CostCentre"})}), {"Key"}),
    JA = Table.NestedJoin(Keys, {"Key"}, ActKey, {"Key"}, "A", JoinKind.LeftOuter),
    EA = Table.ExpandTableColumn(JA, "A", {"Actual"}),
    JB = Table.NestedJoin(EA, {"Key"}, BudKey, {"Key"}, "B", JoinKind.LeftOuter),
    EB = Table.ExpandTableColumn(JB, "B", {"Budget"}),
    Zeros = Table.ReplaceValue(EB, null, 0, Replacer.ReplaceValue, {"Actual", "Budget"}),
    JM = Table.NestedJoin(Zeros, {"Account"}, qMapAccounts, {"Account"}, "M", JoinKind.LeftOuter),
    EM = Table.ExpandTableColumn(JM, "M", {"AccountNameEN", "PnL_Line", "LineOrder"}),
    Unmapped = Table.ReplaceValue(EM, null, "UNMAPPED", Replacer.ReplaceValue, {"PnL_Line"}),
    JC = Table.NestedJoin(Unmapped, {"CostCentre"}, qMapCC, {"CostCentre"}, "C", JoinKind.LeftOuter),
    EC = Table.ExpandTableColumn(JC, "C", {"CCName", "BusinessUnit", "Function"}),
    Out = Table.RemoveColumns(EC, {"Key"})
in
    Out

// ===== 15 qRevenueRec  (Power Query: New Source > Blank Query > Advanced Editor, name it qRevenueRec) =====
// Check 3: billing converted at ECB rates equals GL revenue (consulting, managed services, software) every month.
let
    Bil = Table.Group(qBillingFX, {"month"}, {{"BillingEUR", each List.Sum([ActualEUR]), type number}}),
    GlRev = Table.Group(Table.SelectRows(qFact, each List.Contains({410100, 410200, 410300}, [Account])), {"Month"}, {{"GLRevenue", each List.Sum([Actual]), type number}}),
    Joined = Table.NestedJoin(Bil, {"month"}, GlRev, {"Month"}, "G", JoinKind.FullOuter),
    Expanded = Table.ExpandTableColumn(Joined, "G", {"GLRevenue"}),
    Diff = Table.AddColumn(Expanded, "Difference", each Number.Round([BillingEUR] - [GLRevenue], 2), type number),
    Status = Table.AddColumn(Diff, "Status", each if Number.Abs([Difference]) <= 1 then "OK" else "CHECK", type text)
in
    Status
