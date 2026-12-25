// Cost-centre mapping maintained on the Map_CostCentres sheet.
let
    Source = Excel.CurrentWorkbook(){[Name = "tMapCC"]}[Content],
    Typed = Table.TransformColumnTypes(Source, {{"CostCentre", type text}, {"CCName", type text}, {"BusinessUnit", type text}, {"Function", type text}})
in
    Typed
