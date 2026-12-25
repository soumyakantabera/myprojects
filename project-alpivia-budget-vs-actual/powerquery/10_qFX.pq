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
