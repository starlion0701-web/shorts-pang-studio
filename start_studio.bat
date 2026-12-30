@echo off
chcp 65001 >nul
echo ======================================================
echo   지식팡팡 쇼츠 팩토리 (ShortsPang AI Studio) 시작 중...
echo   브라우저 접속 주소: http://127.0.0.1:8018
echo ======================================================
cd /d "%~dp0server"
start "" "http://127.0.0.1:8018"
..\..\ai-class-env\Scripts\python.exe main.py
pause
