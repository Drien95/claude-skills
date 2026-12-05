@echo off
rem Double-clic : met a jour le clone claude-skills, OPTIMUS et la banque (--depots),
rem puis les plugins drien95 de Claude Code par defaut et de .claude-gmod.
rem Claude Code ferme de preference. Sans les autres depots : retirer --depots.
python "%~dp0maj_plugins.py" --depots %*
pause
