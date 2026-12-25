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
