// ERP control totals per month: row count, total debits, total credits.
let
    Source = Csv.Document(File.Contents(fnSetting("Control_File")), [Delimiter = ";", Columns = 4, Encoding = 65001, QuoteStyle = QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type text}, {"row_count", Int64.Type}, {"total_dare", type number}, {"total_avere", type number}}, "it-IT")
in
    Typed
