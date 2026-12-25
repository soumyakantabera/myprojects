// Headcount (FTE) actual and budget per cost centre and month, from HR.
let
    Source = Csv.Document(File.Contents(fnSetting("FTE_File")), [Delimiter = ";", Columns = 4, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"cost_centre", type text}, {"fte_actual", type number}, {"fte_budget", type number}}, "it-IT"),
    AddNum = Table.AddColumn(Typed, "MonthNum", each Number.FromText(Text.End([month], 2)), Int64.Type)
in
    AddNum
