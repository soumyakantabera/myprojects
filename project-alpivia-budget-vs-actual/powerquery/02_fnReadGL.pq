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
