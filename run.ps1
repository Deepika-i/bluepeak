# One-click setup + run for Windows PowerShell
# Usage:  .\run.ps1
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
Write-Host "Open http://127.0.0.1:8000/ in your browser" -ForegroundColor Green
python manage.py runserver
