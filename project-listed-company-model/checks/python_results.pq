// python_results: loads checks\python_results.csv (written by check_model.py) into Checks!N4.
// The file path comes from the named cell Python_CSV on the Control sheet.
// Culture "en-US" because Python writes decimals with a point, whatever your Windows language.
let
    CsvPath = Excel.CurrentWorkbook(){[Name = "Python_CSV"]}[Content]{0}[Column1],
    Source = Csv.Document(File.Contents(CsvPath), [Delimiter = ",", Columns = 3, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Blanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, {"num_value", "text_value"}),
    Typed = Table.TransformColumnTypes(Blanks, {{"key", type text}, {"num_value", type number}, {"text_value", type text}}, "en-US")
in
    Typed
