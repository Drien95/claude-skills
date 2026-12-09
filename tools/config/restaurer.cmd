@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set CLAUDE_CONFIG_DIR=
python restaurer.py > restaurer.log 2>&1
type restaurer.log
pause
