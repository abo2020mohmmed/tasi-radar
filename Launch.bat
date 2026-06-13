@echo off
title Abo Mohammad Platform Launcher
cd /d "%~dp0"

echo [1/3] Activating Virtual Environment...
call .venv\Scripts\activate

echo [2/3] Checking Dependencies...
pip install -r requirements.txt --quiet

echo [3/3] Launching Browser and Server...
:: هذا الأمر سيفتح الموقع في المتصفح الافتراضي لديك
start http://127.0.0.1:8000

:: تشغيل السيرفر
python run.py

pause