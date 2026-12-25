// Check 1: every month's rows and totals equal the ERP control totals (catches a duplicated or missing file).
let
    Grouped = Table.Group(qGL, {"Month"}, {{"Rows", each Table.RowCount(_), Int64.Type}, {"Dare", each List.Sum([Dare]), type number}, {"Avere", each List.Sum([Avere]), type number}}),
    Joined = Table.NestedJoin(qControlTotals, {"month"}, Grouped, {"Month"}, "GL", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "GL", {"Rows", "Dare", "Avere"}),
    Status = Table.AddColumn(Expanded, "Status", each if [Rows] = [row_count] and Number.Abs([Dare] - [total_dare]) < 1 and Number.Abs([Avere] - [total_avere]) < 1 then "OK" else "CHECK", type text)
in
    Status
