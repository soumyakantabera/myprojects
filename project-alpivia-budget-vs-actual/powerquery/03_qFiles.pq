// Lists every file in the GL folder and shows which ones the pack uses (re-exports like "(1)" are ignored).
let
    Files = Folder.Files(fnSetting("GL_Folder")),
    Flagged = Table.AddColumn(Files, "Used", each Text.Lower([Extension]) = ".csv" and Text.StartsWith([Name], "GL_export_") and Text.Length([Name]) = 21, type logical),
    Out = Table.SelectColumns(Flagged, {"Name", "Date modified", "Used"})
in
    Out
