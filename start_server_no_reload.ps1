$ErrorActionPreference = "Continue"
$ConfirmPreference = "None"
cd C:\ProyectoTikTok\backend
& C:\ProyectoTikTok\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
