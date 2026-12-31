Attribute VB_Name = "RunCheck"
Option Explicit
' Saves the workbook, runs checks\check_model.py on it and refreshes the results on the Checks sheet.
' It needs Python with the packages in requirements.txt. Save the workbook as .xlsm to keep the macro.

Public Sub RunPythonCheck()
    Dim root As String, py As String, cmd As String, rc As Long
    If ThisWorkbook.Path = "" Then MsgBox "Save the workbook in the excel folder first.", vbExclamation: Exit Sub
    ThisWorkbook.Save
    root = ThisWorkbook.Path & "\.."
    py = FindPython(root)
    cmd = "cmd /c cd /d """ & root & """ && " & py & " checks\check_model.py ""excel\" & ThisWorkbook.Name & """"
    rc = CreateObject("WScript.Shell").Run(cmd, 1, True)
    If rc = 9009 Then
        MsgBox "Python was not found on this computer, so the check did not run.", vbExclamation
        Exit Sub
    End If
    ThisWorkbook.RefreshAll
    If rc = 0 Then
        MsgBox "Python agrees with Excel on every key number. See the Checks sheet.", vbInformation
    Else
        MsgBox "Python did not finish, or a number is different. Open checks\python_report.md.", vbExclamation
    End If
End Sub

' Looks in the project folder, then in the usual folder of Python on Windows. If both are empty it uses the command "python".
Private Function FindPython(ByVal root As String) As String
    Dim base As String, folder As String
    FindPython = "python"
    If Dir(root & "\.venv\Scripts\python.exe") <> "" Then
        FindPython = """" & root & "\.venv\Scripts\python.exe"""
        Exit Function
    End If
    base = Environ("LOCALAPPDATA") & "\Programs\Python\"
    folder = Dir(base & "Python3*", vbDirectory)
    If folder <> "" Then
        If Dir(base & folder & "\python.exe") <> "" Then FindPython = """" & base & folder & "\python.exe"""
    End If
End Function
