Set shell = CreateObject("WScript.Shell")
base = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

pythonw = Chr(34) & base & "\.venv\Scripts\pythonw.exe" & Chr(34)
app    = Chr(34) & base & "\lasso_app.py" & Chr(34)

cmd = pythonw & " " & app
shell.Run cmd, 0, False
