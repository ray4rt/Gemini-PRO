@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Pemeriksaan dan perbaikan lingkungan

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan.
  echo     Instal Python 3.10+ :  https://www.python.org/downloads/
  pause & exit /b 1
)

set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo ============================================================
echo   Pemeriksaan dan perbaikan lingkungan
echo ============================================================
echo.
echo   Skrip ini akan:
echo     1. memeriksa Python
echo     2. menginstal frida jika belum ada
echo     3. mencari adb ^(atau mengunduh platform-tools^)
echo     4. menemukan emulator dan akun Google-nya
echo     5. memeriksa root / Play Store / Google One / modul penagihan
echo.
echo   Mode perbaikan AKTIF (--fix).
echo ============================================================
echo.

%PY% "pro_trials.py" --env --fix
echo.
echo ------------------------------------------------------------
echo   Jika tertulis "environment OK", jalankan aktifkan-uji-coba-pro-berlapis.bat
echo ------------------------------------------------------------
pause