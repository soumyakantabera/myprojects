Attribute VB_Name = "RunCheck"
Option Explicit
' Saves the workbook, runs the Python check and refreshes its results on the Checks sheet.
' Not tested in desktop Excel yet: try it on a copy first. The workbook has to be saved as .xlsm to keep a macro.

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
