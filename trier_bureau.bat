@echo off
chcp 65001 >nul
cd /d "%~dp0"
py trier_bureau.py
pause

