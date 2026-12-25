// Combines the monthly GL exports from the folder. Drop a new month's file in the folder, then Refresh All.
let
    FolderPath = fnSetting("GL_Folder"),
    Files = Folder.Files(FolderPath),
    GLOnly = Table.SelectRows(Files, each Text.Lower([Extension]) = ".csv" and Text.StartsWith([Name], "GL_export_") and Text.Length([Name]) = 21),
    Read = Table.AddColumn(GLOnly, "Data", each fnReadGL([Content], [Name])),
    Combined = Table.Combine(Read[Data]),
    AddActual = Table.AddColumn(Combined, "Actual", each if [Conto] < 500000 then -[Saldo] else [Saldo], type number),
    Renamed = Table.RenameColumns(AddActual, {{"Conto", "Account"}, {"Descrizione conto", "AccountName"}, {"Centro di costo", "CostCentre"}})
in
    Renamed
