@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
".venv\Scripts\python.exe" -u "tools\mod.py" apply
set "result=%errorlevel%"
popd
if not "%result%"=="0" echo Cap nhat that bai. Kiem tra thong bao o tren.
pause
exit /b %result%
