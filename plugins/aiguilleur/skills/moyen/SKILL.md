---
name: moyen
description: Passe ce tour en effort medium. Quand demarrer.py affiche « ÉCART effort » (sujet mécanique, rangement ou refactoring, dans une session lancée en high).
effort: medium
---

# Effort moyen, pour ce tour seulement

Les fils de projet sont lancés avec `--effort high`, plus fort que `effortLevel` des réglages : ce skill est le seul moyen, depuis la session, de passer en medium.

Fais le travail demandé. Medium tient ensuite tout seul : `demarrer.py` a posé `env.CLAUDE_CODE_EFFORT_LEVEL` dans `.claude/settings.local.json` (pris en compte au tour suivant, retiré à la fin de la session). Si `demarrer.py` n'a pas tourné, recharge ce skill à chaque tour.
