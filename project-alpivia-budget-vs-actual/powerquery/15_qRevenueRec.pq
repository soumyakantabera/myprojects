// Check 3: billing converted at ECB rates equals GL revenue (consulting, managed services, software) every month.
let
    Bil = Table.Group(qBillingFX, {"month"}, {{"BillingEUR", each List.Sum([ActualEUR]), type number}}),
    GlRev = Table.Group(Table.SelectRows(qFact, each List.Contains({410100, 410200, 410300}, [Account])), {"Month"}, {{"GLRevenue", each List.Sum([Actual]), type number}}),
    Joined = Table.NestedJoin(Bil, {"month"}, GlRev, {"Month"}, "G", JoinKind.FullOuter),
    Expanded = Table.ExpandTableColumn(Joined, "G", {"GLRevenue"}),
    Diff = Table.AddColumn(Expanded, "Difference", each Number.Round([BillingEUR] - [GLRevenue], 2), type number),
    Status = Table.AddColumn(Diff, "Status", each if Number.Abs([Difference]) <= 1 then "OK" else "CHECK", type text)
in
    Status
