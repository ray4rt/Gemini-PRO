@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Uji coba Pro berlapis

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Instal Python 3.9+ dulu.
  pause & exit /b 1
)

set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo ============================================================
echo   Uji coba gratis Google AI Pro berlapis
echo ============================================================
echo.
echo   TAGIHAN HARI INI: US$0.00
echo   Kamu harus mengetuk [Berlangganan] DUA KALI secara manual.
echo   JANGAN putuskan jaringan selama "Memproses".
echo ============================================================
echo.

%PY% "pro_trials.py"

echo.
pause