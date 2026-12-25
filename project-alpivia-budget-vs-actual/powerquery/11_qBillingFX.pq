// Revenue in EUR at actual ECB rates and at budget rates; the difference is the FX effect.
let
    BudgetFX = Table.TransformColumnTypes(Excel.CurrentWorkbook(){[Name = "tBudgetFX"]}[Content], {{"Currency", type text}, {"BudgetRate", type number}}),
    J1 = Table.NestedJoin(qBilling, {"contract_currency", "month"}, qFX, {"Currency", "Month"}, "FX", JoinKind.LeftOuter),
    E1 = Table.ExpandTableColumn(J1, "FX", {"RateActual"}),
    RateA = Table.AddColumn(E1, "RateA", each if [contract_currency] = "EUR" then 1 else [RateActual], type number),
    J2 = Table.NestedJoin(RateA, {"contract_currency"}, BudgetFX, {"Currency"}, "BFX", JoinKind.LeftOuter),
    E2 = Table.ExpandTableColumn(J2, "BFX", {"BudgetRate"}),
    A1 = Table.AddColumn(E2, "ActualEUR", each Number.Round([actual_amount_ccy] / [RateA], 2), type number),
    A2 = Table.AddColumn(A1, "ActualAtBudgetRateEUR", each Number.Round([actual_amount_ccy] / [BudgetRate], 2), type number),
    A3 = Table.AddColumn(A2, "BudgetEUR", each Number.Round([budget_amount_ccy] / [BudgetRate], 2), type number),
    A4 = Table.AddColumn(A3, "FXEffect", each [ActualEUR] - [ActualAtBudgetRateEUR], type number),
    Out = Table.RemoveColumns(A4, {"RateActual"})
in
    Out
