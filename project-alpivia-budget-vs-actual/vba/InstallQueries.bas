Attribute VB_Name = "InstallQueries"
Option Explicit
' Backup only. Alpivia_BvA_Pack.xlsm already contains the queries.
' Use this if Excel ever loses them, or if you start again from the STARTER file.
' It turns on "Ignore the Privacy Levels" for this workbook, adds queries 01 to 15,
' loads the seven result tables, and compares the row counts with what they should be.
' Running it twice is safe: existing tables are refreshed, not rebuilt.

Public Sub InstallQueries()
    Dim folder As String, files As Variant, tables As Variant, counts As Variant
    Dim i As Long, n As Long, bad As Long, doing As String, qName As String, msg As String
    Dim lo As Object

    On Error GoTo Fail
    doing = "finding the query files"
    folder = QueryFolder()
    If Dir(folder & "02_fnReadGL.pq") = "" Then
        MsgBox "I can't find the query files in:" & vbCrLf & folder & vbCrLf & vbCrLf & _
            "Check the GL_Folder path on the Control sheet.", vbExclamation
        Exit Sub
    End If

    doing = "setting the privacy option"
    ThisWorkbook.Queries.FastCombine = True

    files = Array("01_fnSetting", "02_fnReadGL", "03_qFiles", "04_qGL", "05_qControlTotals", _
        "06_qGLReconcile", "07_qBudget", "08_qFTE", "09_qBilling", "10_qFX", "11_qBillingFX", _
        "12_qMapAccounts", "13_qMapCC", "14_qFact", "15_qRevenueRec")
    For i = LBound(files) To UBound(files)
        qName = Mid(files(i), 4)
        doing = "adding " & qName
        PutQuery qName, ReadText(folder & files(i) & ".pq")
    Next i

    tables = Array("qFiles", "qGLReconcile", "qFTE", "qFX", "qBillingFX", "qFact", "qRevenueRec")
    counts = Array(13, 12, 96, 36, 108, 607, 12)
    For i = LBound(tables) To UBound(tables)
        doing = "loading " & tables(i)
        Set lo = LoadQuery(CStr(tables(i)))
        n = lo.ListRows.Count
        msg = msg & tables(i) & ": " & n & " rows"
        If n <> counts(i) Then
            msg = msg & "  <-- should be " & counts(i)
            bad = bad + 1
        End If
        msg = msg & vbCrLf
    Next i

    If bad = 0 Then
        MsgBox "All 15 queries work." & vbCrLf & vbCrLf & msg & vbCrLf & "Save the workbook now.", vbInformation
    Else
        MsgBox "The queries ran, but some counts are off." & vbCrLf & vbCrLf & msg, vbExclamation
    End If
    Exit Sub
Fail:
    MsgBox "It stopped while " & doing & "." & vbCrLf & vbCrLf & "Error " & Err.Number & ": " & Err.Description, vbCritical
End Sub

' The powerquery folder sits next to the data folder, so work it out from GL_Folder.
Private Function QueryFolder() As String
    Dim lo As Object, i As Long, p As String, k As Long
    Set lo = ThisWorkbook.Sheets("Control").ListObjects("tControl")
    For i = 1 To lo.ListRows.Count
        If lo.DataBodyRange.Cells(i, 1).Value = "GL_Folder" Then p = CStr(lo.DataBodyRange.Cells(i, 2).Value)
    Next i
    k = InStr(1, LCase(p), "\data\source")
    If k > 0 Then p = Left(p, k - 1)
    QueryFolder = p & "\powerquery\"
End Function

Private Function ReadText(path As String) As String
    Dim n As Integer, s As String, txt As String
    n = FreeFile
    Open path For Input As #n
    Do While Not EOF(n)
        Line Input #n, s
        txt = txt & s & vbCrLf
    Loop
    Close #n
    ReadText = txt
End Function

Private Sub PutQuery(qName As String, code As String)
    Dim q As Object
    For Each q In ThisWorkbook.Queries
        If q.Name = qName Then
            q.Formula = code
            Exit Sub
        End If
    Next q
    ThisWorkbook.Queries.Add qName, code
End Sub

' Refreshes the table if it is already there. Otherwise loads the query to its own sheet.
Private Function LoadQuery(qName As String) As Object
    Dim ws As Object, lo As Object
    For Each ws In ThisWorkbook.Worksheets
        If ws.Name = qName Then
            Set lo = ws.ListObjects(1)
            lo.QueryTable.BackgroundQuery = False
            lo.QueryTable.Refresh False
            Set LoadQuery = lo
            Exit Function
        End If
    Next ws
    Set ws = ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Sheets(ThisWorkbook.Sheets.Count))
    ws.Name = qName
    Set lo = ws.ListObjects.Add(0, "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=" & qName & ";Extended Properties=""""", , 1, ws.Range("A1"))
    lo.QueryTable.CommandType = 2
    lo.QueryTable.CommandText = Array("SELECT * FROM [" & qName & "]")
    lo.QueryTable.BackgroundQuery = False
    lo.QueryTable.Refresh False
    lo.Name = qName
    Set LoadQuery = lo
End Function
