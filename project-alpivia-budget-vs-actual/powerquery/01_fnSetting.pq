// Reads one value from the tControl table on the Control sheet.
(name as text) as any =>
let
    Control = Excel.CurrentWorkbook(){[Name = "tControl"]}[Content],
    Match = Table.SelectRows(Control, each [Setting] = name)
in
    if Table.RowCount(Match) = 0 then error "Setting not found in tControl: " & name else Match{0}[Value]
