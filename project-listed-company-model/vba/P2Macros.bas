Attribute VB_Name = "P2Macros"
Option Explicit
' P2 macros: freeze the FactSet data, switch the data source, run the Python check layer.
' Written without Excel: test each macro once on a COPY of your workbook before relying on it.

Private Const DATA_RANGE As String = "B5:O215"   ' same layout on Data_Live and Data_Snapshot

Public Sub TakeSnapshot()
    Dim src As Worksheet, dst As Worksheet, lg As Worksheet, c As Range
    Dim nErr As Long, r As Long, px As Variant, sh As Variant
    Set src = ThisWorkbook.Worksheets("Data_Live")
    Set dst = ThisWorkbook.Worksheets("Data_Snapshot")
    Set lg = ThisWorkbook.Worksheets("Snapshot_Log")
    Application.CalculateFull
    If Application.WorksheetFunction.Count(src.Range("E6:G34")) = 0 Then
        MsgBox "Data_Live has no numbers yet: press Refresh on the FactSet ribbon first.", vbExclamation
        Exit Sub
    End If
    For Each c In src.Range(DATA_RANGE)
        If IsError(c.Value) Then nErr = nErr + 1
    Next c
    If nErr > 0 Then
        If MsgBox(nErr & " cells on Data_Live show an error (item or period not found in FactSet)." & vbCrLf & _
                  "They will be saved as blanks. Take the snapshot anyway?", vbYesNo + vbQuestion) = vbNo Then Exit Sub
    End If
    dst.Range(DATA_RANGE).Value = src.Range(DATA_RANGE).Value      ' values only: your FactSet formulas stay on Data_Live
    For Each c In dst.Range(DATA_RANGE)
        If IsError(c.Value) Then c.ClearContents
    Next c
    dst.Range("C3").Value = Now
    r = lg.Cells(lg.Rows.Count, "B").End(xlUp).Row + 1
    If r < 5 Then r = 5
    px = src.Range("E38").Value: sh = src.Range("E39").Value
    lg.Cells(r, "B").Value = Now
    lg.Cells(r, "C").Value = "Data_Live"
    lg.Cells(r, "D").Value = ThisWorkbook.Names("Ticker").RefersToRange.Value
    If IsNumeric(px) Then lg.Cells(r, "E").Value = px
    If IsNumeric(px) And IsNumeric(sh) Then lg.Cells(r, "F").Value = px * sh
    lg.Cells(r, "G").Value = nErr & " error cells saved as blank"
    MsgBox "Snapshot taken at " & Format(Now, "dd/mm/yyyy hh:mm") & ". Switch to it with UseSnapshot.", vbInformation
End Sub

Public Sub UseSnapshot()
    ThisWorkbook.Names("Data_Source").RefersToRange.Value = "Snapshot"
    Application.CalculateFull
End Sub

Public Sub UseLive()
    ThisWorkbook.Names("Data_Source").RefersToRange.Value = "Live"
    Application.CalculateFull
End Sub

Public Sub RunPythonCheck()
    ' Saves the workbook, runs checks\p2_check.py on it, then refreshes the python_results query on the Checks sheet.
    Dim root As String, py As String, cmd As String, rc As Long
    If ThisWorkbook.Path = "" Then MsgBox "Save the workbook in the excel folder first.", vbExclamation: Exit Sub
    ThisWorkbook.Save
    root = ThisWorkbook.Path & "\.."
    py = "python"
    If Dir(root & "\.venv\Scripts\python.exe") <> "" Then py = """" & root & "\.venv\Scripts\python.exe"""
    cmd = "cmd /c cd /d """ & root & """ && " & py & " checks\p2_check.py ""excel\" & ThisWorkbook.Name & """"
    rc = CreateObject("WScript.Shell").Run(cmd, 1, True)
    ThisWorkbook.RefreshAll
    If rc = 0 Then
        MsgBox "Python agrees with Excel on every key number. See the Checks sheet.", vbInformation
    Else
        MsgBox "Python found differences (or did not run). Open checks\python_report.md.", vbExclamation
    End If
End Sub

' ---------------------------------------------------------------- FactSet loader
' LoadFactSetFormulas: writes the FactSet formulas on Data_Live for every code you confirmed on FactSet_Codes.
'   Lines without a code are left alone (type them from the annual report).
'   Run it once, and again only if you change a code. Afterwards: change Control > FactSet identifier, a peer ticker
'   or the index ticker, press Refresh on the FactSet ribbon, and the data reloads. Then TakeSnapshot as usual.
Public Sub LoadFactSetFormulas()
    Dim d As Worksheet, k As Worksheet, r As Long, n As Long, cr As Long, key As String, c As Variant, dt As String
    Set d = ThisWorkbook.Worksheets("Data_Live"): Set k = ThisWorkbook.Worksheets("FactSet_Codes")
    For r = 6 To 45                                     ' statements (rows 6-34: E F G = FY-2 FY-1 FY0) and market data (rows 38-45: E)
        key = Trim(CStr(d.Cells(r, "B").Value))
        cr = CodeRow(k, key)
        If cr > 0 Then
            If r <= 34 Then
                For Each c In Array("E", "F", "G")
                    d.Range(c & r).Formula = "=IFERROR(FDS(Ticker,FactSet_Codes!$" & c & "$" & cr & "),"""")"
                Next c
            Else
                d.Range("E" & r).Formula = "=IFERROR(FDS(Ticker,FactSet_Codes!$G$" & cr & "),"""")"
            End If
            n = n + 1
        End If
    Next r
    For r = 50 To 54                                    ' peers: the identifier is the ticker you type in column C
        PeerCell d, k, r, "D", "name", "G"
        PeerCell d, k, r, "E", "price", "G"
        PeerCell d, k, r, "F", "shares", "G"
        PeerCell d, k, r, "H", "mino", "G"
        PeerCell d, k, r, "I", "rev", "E"
        PeerCell d, k, r, "J", "rev", "G"
        PeerCell d, k, r, "K", "ebitda", "G"
        PeerCell d, k, r, "M", "ni", "G"
        PeerCell d, k, r, "N", "cons_ebitda1", "G"
        If CodeRow(k, "std") > 0 And CodeRow(k, "ltd") > 0 And CodeRow(k, "cash") > 0 Then
            d.Range("G" & r).Formula = "=IF($C" & r & "="""","""",IFERROR(FDS($C" & r & ",FactSet_Codes!$G$" & CodeRow(k, "std") & "),0)+IFERROR(FDS($C" & r & _
                ",FactSet_Codes!$G$" & CodeRow(k, "ltd") & "),0)-IFERROR(FDS($C" & r & ",FactSet_Codes!$G$" & CodeRow(k, "cash") & "),0))"
        End If
        If CodeRow(k, "ebitda") > 0 And CodeRow(k, "da") > 0 Then
            d.Range("L" & r).Formula = "=IFERROR(FDS($C" & r & ",FactSet_Codes!$G$" & CodeRow(k, "ebitda") & ")-FDS($C" & r & ",FactSet_Codes!$G$" & CodeRow(k, "da") & "),"""")"
        End If
    Next r
    cr = CodeRow(k, "px")                               ' weekly prices: company in E, index in F, date in C
    If cr > 0 Then
        For r = 59 To 215
            dt = "IF(FS_DateFmt=""yyyymmdd"",YEAR($C" & r & ")*10000+MONTH($C" & r & ")*100+DAY($C" & r & "),$C" & r & ")"
            d.Range("E" & r).Formula = "=IFERROR(FDS(Ticker,SUBSTITUTE(FactSet_Codes!$D$" & cr & ",""{DATE}""," & dt & ")),"""")"
            d.Range("F" & r).Formula = "=IFERROR(FDS(Index_Ticker,SUBSTITUTE(FactSet_Codes!$D$" & cr & ",""{DATE}""," & dt & ")),"""")"
        Next r
    End If
    MsgBox n & " company lines" & IIf(cr > 0, ", the peers and the weekly prices", " and the peers (no price code yet)") & " now follow the identifiers." & vbCrLf & _
           "Press Refresh on the FactSet ribbon, then check Checks 1, 11 and 12, then TakeSnapshot.", vbInformation
End Sub

Private Function CodeRow(k As Worksheet, key As String) As Long
    Dim i As Long
    If Len(key) = 0 Then Exit Function
    For i = 7 To 60
        If Trim(CStr(k.Cells(i, "B").Value)) = key And Len(Trim(CStr(k.Cells(i, "D").Value))) > 0 Then CodeRow = i: Exit Function
    Next i
End Function

Private Sub PeerCell(d As Worksheet, k As Worksheet, r As Long, col As String, key As String, ycol As String)
    Dim cr As Long
    cr = CodeRow(k, key)
    If cr > 0 Then d.Range(col & r).Formula = "=IFERROR(FDS($C" & r & ",FactSet_Codes!$" & ycol & "$" & cr & "),"""")"
End Sub
