// Billing by client and contract currency (actual and budget amounts in the contract currency).
let
    Source = Csv.Document(File.Contents(fnSetting("Billing_File")), [Delimiter = ";", Columns = 6, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"business_unit", type text}, {"client", type text}, {"contract_currency", type text}, {"budget_amount_ccy", type number}, {"actual_amount_ccy", type number}}, "it-IT"),
    AddNum = Table.AddColumn(Typed, "MonthNum", each Number.FromText(Text.End([month], 2)), Int64.Type)
in
    AddNum
