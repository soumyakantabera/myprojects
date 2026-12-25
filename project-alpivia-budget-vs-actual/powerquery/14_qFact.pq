// One table for the pack: actual and budget per month, account and cost centre, mapped to P&L lines.
let
    Act = Table.Group(qGL, {"Month", "MonthNum", "Account", "CostCentre"}, {{"Actual", each List.Sum([Actual]), type number}}),
    ActKey = Table.AddColumn(Act, "Key", each [Month] & "|" & Text.From([Account]) & "|" & [CostCentre], type text),
    BudKey = Table.AddColumn(qBudget, "Key", each [Month] & "|" & Text.From([Account]) & "|" & [CostCentre], type text),
    Keys = Table.Distinct(Table.Combine({Table.SelectColumns(ActKey, {"Key", "Month", "MonthNum", "Account", "CostCentre"}), Table.SelectColumns(BudKey, {"Key", "Month", "MonthNum", "Account", "CostCentre"})}), {"Key"}),
    JA = Table.NestedJoin(Keys, {"Key"}, ActKey, {"Key"}, "A", JoinKind.LeftOuter),
    EA = Table.ExpandTableColumn(JA, "A", {"Actual"}),
    JB = Table.NestedJoin(EA, {"Key"}, BudKey, {"Key"}, "B", JoinKind.LeftOuter),
    EB = Table.ExpandTableColumn(JB, "B", {"Budget"}),
    Zeros = Table.ReplaceValue(EB, null, 0, Replacer.ReplaceValue, {"Actual", "Budget"}),
    JM = Table.NestedJoin(Zeros, {"Account"}, qMapAccounts, {"Account"}, "M", JoinKind.LeftOuter),
    EM = Table.ExpandTableColumn(JM, "M", {"AccountNameEN", "PnL_Line", "LineOrder"}),
    Unmapped = Table.ReplaceValue(EM, null, "UNMAPPED", Replacer.ReplaceValue, {"PnL_Line"}),
    JC = Table.NestedJoin(Unmapped, {"CostCentre"}, qMapCC, {"CostCentre"}, "C", JoinKind.LeftOuter),
    EC = Table.ExpandTableColumn(JC, "C", {"CCName", "BusinessUnit", "Function"}),
    Out = Table.RemoveColumns(EC, {"Key"})
in
    Out
