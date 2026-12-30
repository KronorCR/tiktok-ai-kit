$ErrorActionPreference = "Continue"
$ConfirmPreference = "None"
cd C:\ProyectoTikTok\backend
& C:\ProyectoTikTok\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
