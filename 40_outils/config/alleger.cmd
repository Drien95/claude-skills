@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set CLAUDE_CONFIG_DIR=
if exist alleger-fini.txt del alleger-fini.txt
echo === 1. Tests de l'aiguilleur (faux claude, rien ne change) === > alleger.log
echo Pense a faire git pull dans le dossier claude-skills avant. >> alleger.log
python -W ignore -m unittest discover -s ..\..\tests -t ..\.. -p test_aiguilleur.py -v >> alleger.log 2>&1
if errorlevel 1 goto echec
echo. >> alleger.log
echo === 2. Simulation sur ta vraie config === >> alleger.log
python alleger.py --simulation >> alleger.log 2>&1
if errorlevel 1 goto echec
echo. >> alleger.log
echo === 3. Allegement === >> alleger.log
python alleger.py >> alleger.log 2>&1
if errorlevel 1 goto echec
echo ok> alleger-fini.txt
type alleger.log
echo.
echo Termine. Ferme et rouvre tes fenetres Claude Code.
pause
exit /b 0
:echec
echo echec> alleger-fini.txt
type alleger.log
echo.
echo Arrete avant la fin : voir alleger.log. Si l'etape 3 a commence, restaurer.cmd remet tout.
pause
exit /b 1
