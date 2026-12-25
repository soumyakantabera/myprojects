Attribute VB_Name = "MonthEndPack"
Option Explicit
' Alpivia budget vs actual pack (made-up company and data).
' One click: reload the data, run the checks, save the PDF, write a line in Run_Log.
'
' First time: Developer > Visual Basic > File > Import File, pick this file.
' Then run AddButtons once (Alt+F8). It puts two buttons on the Control sheet.

Private Const APP_TITLE As String = "Alpivia pack"

Public Sub RunMonthEndPack()
    Dim t0 As Double, selMonth As String, pdfPath As String, comments As String
    Dim errNo As Long, errText As String, stage As String

    t0 = Timer
    On Error GoTo Fail

    ' Look for simple mistakes first, before spending time on the refresh
    stage = "reading the settings"
    selMonth = SettingValue("Selected_Month")
    If Not IsMonth(selMonth) Then Err.Raise vbObjectError + 514, , "Selected_Month must look like 2025-09. It says: " & selMonth
    pdfPath = OutputFolder() & "Alpivia_BvA_Pack_" & selMonth & ".pdf"

    stage = "refreshing the data"
    Application.ScreenUpdating = False
    RefreshQueries

    ' Never send a pack when a check has failed
    stage = "running the checks"
    If Not ChecksAreOK() Then
        LogRun selMonth, "Stopped: checks failed", SecondsSince(t0)
        TidyUp
        MsgBox "Checks failed, so no PDF was made. Open the Checks sheet and fix the lines that say CHECK." & vbCrLf & _
               "If there is already a PDF for " & selMonth & ", it is from an earlier run.", vbExclamation, APP_TITLE
        Exit Sub
    End If

    stage = "saving the PDF (close it first if it is open)"
    ExportPdf pdfPath

    comments = CommentsNote(selMonth)
    LogRun selMonth, "OK: " & pdfPath & ". " & comments, SecondsSince(t0)
    TidyUp
    MsgBox "Pack ready in " & Format(SecondsSince(t0), "0") & " seconds." & vbCrLf & pdfPath & vbCrLf & vbCrLf & _
           comments & vbCrLf & "Save the workbook to keep the Run_Log line.", vbInformation, APP_TITLE
    Exit Sub

Fail:
    ' Keep the error now: the next calls would clear it
    errNo = Err.Number
    errText = Err.Description
    LogRun selMonth, "Error while " & stage & ": " & errText, SecondsSince(t0)
    TidyUp
    MsgBox "Stopped while " & stage & "." & vbCrLf & errText & " (error " & errNo & ")", vbCritical, APP_TITLE
End Sub

Public Sub SetMonth()
    Dim m As String
    m = Trim(InputBox("Which month? Type it as YYYY-MM, for example 2025-09.", APP_TITLE, SettingValue("Selected_Month")))
    If m = "" Then Exit Sub
    If IsMonth(m) Then
        FindSetting("Selected_Month").Value = m
    Else
        MsgBox "That is not a month in " & SettingValue("Year") & ". Type it like 2025-09.", vbExclamation, APP_TITLE
    End If
End Sub

Public Sub AddButtons()
    ' Safe to run again: it replaces its own two buttons and touches nothing else
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Sheets("Control")
    On Error Resume Next
    ws.Buttons("btnRunPack").Delete
    ws.Buttons("btnSetMonth").Delete
    On Error GoTo 0
    AddOneButton ws, "btnRunPack", "Run month-end pack", "RunMonthEndPack", 0
    AddOneButton ws, "btnSetMonth", "Change month", "SetMonth", 42
End Sub

Private Sub AddOneButton(ws As Worksheet, btnName As String, label As String, macroName As String, down As Double)
    Dim b As Object
    Set b = ws.Buttons.Add(ws.Range("F5").Left, ws.Range("F5").Top + down, 170, 32)
    b.Name = btnName
    b.Caption = label
    b.OnAction = macroName
End Sub

Private Sub RefreshQueries()
    ' One at a time and in the foreground, so a query that fails stops the macro
    ' instead of leaving old numbers on the page
    Dim c As WorkbookConnection
    Dim n As Long
    For Each c In ThisWorkbook.Connections
        If c.Type = xlConnectionTypeOLEDB Then
            Application.StatusBar = "Refreshing: " & c.Name
            c.OLEDBConnection.BackgroundQuery = False
            c.Refresh
            n = n + 1
        End If
    Next c
    If n = 0 Then Err.Raise vbObjectError + 515, , "This workbook has no queries to refresh."
    Application.CalculateUntilAsyncQueriesDone
    Application.CalculateFull
End Sub

Private Function ChecksAreOK() As Boolean
    Dim v As Variant
    v = ThisWorkbook.Names("ChecksStatus").RefersToRange.Value
    If IsError(v) Then Exit Function    ' an error counts as a failed check
    ChecksAreOK = (CStr(v) = "OK")
End Function

Private Sub ExportPdf(pdfPath As String)
    ThisWorkbook.Activate
    ThisWorkbook.Sheets(Array("Report", "KPIs")).Select
    ActiveSheet.ExportAsFixedFormat Type:=xlTypePDF, Filename:=pdfPath, Quality:=xlQualityStandard, _
        IncludeDocProperties:=False, IgnorePrintAreas:=False, OpenAfterPublish:=False
End Sub

Private Function CommentsNote(selMonth As String) As String
    ' Counts the lines marked Explain that have no comment yet, or only a draft
    Dim rep As Worksheet, lo As ListObject, r As Long, i As Long
    Dim missing As Long, drafts As Long, found As Boolean, v As Variant
    Set rep = ThisWorkbook.Sheets("Report")
    Set lo = ThisWorkbook.Sheets("Commentary").ListObjects("tCommentary")
    For r = 7 To 14
        If CStr(rep.Cells(r, 8).Value) = "Explain" Then
            found = False
            For i = 1 To lo.ListRows.Count
                v = lo.ListRows(i).Range.Value
                If CStr(v(1, 1)) = selMonth And CStr(v(1, 2)) = CStr(rep.Cells(r, 2).Value) And Trim(CStr(v(1, 5))) <> "" Then
                    found = True
                    If CStr(v(1, 7)) <> "Final" Then drafts = drafts + 1
                    Exit For
                End If
            Next i
            If Not found Then missing = missing + 1
        End If
    Next r
    If missing = 0 And drafts = 0 Then
        CommentsNote = "All flagged lines have a final comment."
    Else
        CommentsNote = "Comments: " & missing & " missing, " & drafts & " still draft."
    End If
End Function

Private Function OutputFolder() As String
    Dim p As String
    p = Trim(SettingValue("Output_Folder"))
    If p = "" Then Err.Raise vbObjectError + 516, , "Output_Folder is empty on the Control sheet."
    If Right(p, 1) = "\" Then p = Left(p, Len(p) - 1)
    If Dir(p, vbDirectory) = "" Then MkDir p
    OutputFolder = p & "\"
End Function

Private Function IsMonth(m As String) As Boolean
    If Not (m Like "####-##") Then Exit Function
    If Left(m, 4) <> SettingValue("Year") Then Exit Function
    IsMonth = (CLng(Right(m, 2)) >= 1 And CLng(Right(m, 2)) <= 12)
End Function

Private Function SecondsSince(t0 As Double) As Double
    SecondsSince = Timer - t0
    If SecondsSince < 0 Then SecondsSince = SecondsSince + 86400    ' ran past midnight
End Function

Private Function FindSetting(settingName As String) As Range
    Dim r As ListRow
    For Each r In ThisWorkbook.Sheets("Control").ListObjects("tControl").ListRows
        If CStr(r.Range.Cells(1, 1).Value) = settingName Then
            Set FindSetting = r.Range.Cells(1, 2)
            Exit Function
        End If
    Next r
    Err.Raise vbObjectError + 513, , "Setting not found on the Control sheet: " & settingName
End Function

Private Function SettingValue(settingName As String) As String
    SettingValue = CStr(FindSetting(settingName).Value)
End Function

Private Sub LogRun(selMonth As String, note As String, secs As Double)
    ' A problem with the log must not hide the real message
    On Error Resume Next
    Dim lo As ListObject, rw As Range
    Set lo = ThisWorkbook.Sheets("Run_Log").ListObjects("tRunLog")
    If lo.ListRows.Count = 1 Then
        If CStr(lo.ListRows(1).Range.Cells(1, 1).Value) = "" Then Set rw = lo.ListRows(1).Range
    End If
    If rw Is Nothing Then Set rw = lo.ListRows.Add.Range
    rw.Cells(1, 1).Value = Now
    rw.Cells(1, 1).NumberFormat = "yyyy-mm-dd hh:mm"
    rw.Cells(1, 2).NumberFormat = "@"
    rw.Cells(1, 2).Value = selMonth
    rw.Cells(1, 3).Value = "Automated (macro)"
    rw.Cells(1, 4).Value = Round(secs / 60, 2)
    rw.Cells(1, 5).Value = note
End Sub

Private Sub TidyUp()
    ' Selecting one sheet also ungroups Report and KPIs
    On Error Resume Next
    Application.StatusBar = False
    ThisWorkbook.Sheets("Report").Select
    Application.ScreenUpdating = True
End Sub
