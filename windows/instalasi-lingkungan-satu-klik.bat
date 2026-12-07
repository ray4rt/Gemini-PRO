@echo off
chcp 65001 >nul
title Instalasi lingkungan sekali klik
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo ============================================================
echo   Google AI Pro - instalasi lingkungan sekali klik
echo ============================================================
echo   [1] periksa Python
echo   [2] instal frida 16.5.9
echo   [3] cari adb (bawaan MuMu / unduh otomatis)
echo   [4] hubungkan emulator
echo   [5] pemeriksaan mandiri
echo ============================================================
echo.

REM ---------- locate Python ----------
set "PY=python"
where python >nul 2>nul
if not errorlevel 1 goto HAVEPY
set "PY=py -3"
where py >nul 2>nul
if not errorlevel 1 goto HAVEPY

echo [ERROR] Python tidak ditemukan
echo.
echo   Instal Python 3.10 atau yang lebih baru:
echo   https://www.python.org/downloads/
echo.
echo   Ingat centang "Add python.exe to PATH" saat instalasi.
echo.
pause
exit /b 1

:HAVEPY
echo [1/5] Python: %PY%
%PY% --version
echo.

if /i "%~1"=="check" goto CHECKONLY

echo [2/5] Menginstal. Jalankan pertama bisa memakan waktu 1-2 menit (unduhan frida).
echo.
%PY% setup_env.py
if errorlevel 1 goto SETUPFAIL

echo.
echo ============================================================
echo   LINGKUNGAN SIAP
echo ============================================================
echo   Langkah berikutnya: klik dua kali aktifkan-uji-coba-pro-berlapis.bat
echo.
echo   Untuk menjalankan ulang pemeriksaan mandiri saja nanti, jalankan file ini dengan:
echo     check
echo ============================================================
echo.
pause
exit /b 0

:SETUPFAIL
echo.
echo ============================================================
echo   INSTALASI GAGAL
echo ============================================================
echo   Penyebab umum:
echo     1. ROOT MuMu belum diaktifkan         - lihat gambar 1 di INSTALL.md
echo     2. ADB MuMu belum diaktifkan          - lihat gambar 2 di INSTALL.md
echo     3. MuMu tidak berjalan / port salah   - jalankan, atau pakai --serial
echo     4. Jaringan memblokir unduhan frida   - coba lagi di jaringan lain
echo     5. Play Store / Google One tidak ada   - lihat gambar 3 di INSTALL.md
echo.
pause
exit /b 1

:CHECKONLY
echo [mode check] hanya lingkungan, tanpa instalasi
echo.
%PY% pro0.py --check
echo.
pause
exit /b 0
