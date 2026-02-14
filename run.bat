@echo off
setlocal

cd /d "%~dp0"

set "MODE=%~1"
if "%MODE%"=="" set "MODE=mock"

if /I not "%MODE%"=="mock" if /I not "%MODE%"=="live" if /I not "%MODE%"=="auto" (
  echo Invalid DigiLocker mode: %MODE%
  echo Usage: run.bat [mock^|live^|auto]
  pause
  exit /b 1
)

echo [1/3] Running scholarship verification pipeline (DigiLocker mode: %MODE%)...
python -m src.main --input data/sample_applications.json --output outputs/results.json --csv outputs/results.csv --audit-log outputs/audit_log.jsonl --pdf-dir outputs/pdf_reports --digilocker-mode %MODE%
if errorlevel 1 (
  echo Pipeline failed. Check DigiLocker credentials/endpoints if using live mode.
  pause
  exit /b 1
)

echo [2/3] Syncing demo data...
copy /Y outputs\results.json demo\results.sample.json >nul
if errorlevel 1 (
  echo Failed to sync demo results file.
  pause
  exit /b 1
)

echo [3/3] Starting demo server at http://localhost:8080
python -m http.server 8080 --directory demo

endlocal
