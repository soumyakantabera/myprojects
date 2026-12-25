// Account mapping maintained by the controller on the Map_Accounts sheet.
let
    Source = Excel.CurrentWorkbook(){[Name = "tMapAccounts"]}[Content],
    Typed = Table.TransformColumnTypes(Source, {{"Account", Int64.Type}, {"AccountNameEN", type text}, {"PnL_Line", type text}, {"LineOrder", Int64.Type}})
in
    Typed
