@echo off
rem Double-clic : installe le demarrage automatique des serveurs Remote Control terminal
rem (RECHERCHE_GMOD et SaintSeiya_GMod) et les demarre tout de suite. A faire une seule fois.
rem Autres commandes : python serveurs_rc.py etat | desinstaller
python "%~dp0serveurs_rc.py" installer --maintenant %*
python "%~dp0serveurs_rc.py" etat
pause
