@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Hanya memindai uji coba Pro gratis
set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY ( echo [X] Python tidak ditemukan. & pause & exit /b 1 )
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
echo Hanya memindai. Kasir tidak akan dibuka.
echo.
%PY% "pro_trials.py" --scan
echo.
pause