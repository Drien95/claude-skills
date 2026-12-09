"""Hook SessionStart : rangement automatique des planches du projet.

Si le dossier du projet contient `40_outils/rangement/ranger.py` (ou `tools/`) (SaintSeiya_GMod),
lance `ranger.py refs --appliquer` : tout fichier posé à la racine de
refs/<domaine>/ passe dans courant/, l'ancienne version va dans archives/.
Rien n'est supprimé. Sans ce script, le hook ne fait rien.
Python 3.8+, bibliothèque standard seulement.
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402


def main():
    commun.lire_evenement()
    if commun.desactive("rangement"):
        return
    racine = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    script = next((racine / d / "rangement" / "ranger.py" for d in ("40_outils", "tools")
                   if (racine / d / "rangement" / "ranger.py").is_file()), None)  # tools : ancien nom (gabarit < 1.2)
    if script is None:
        return
    try:
        r = subprocess.run([sys.executable, str(script), "refs", "--appliquer"], capture_output=True,
                           timeout=20, cwd=str(racine),
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))  # sortie lue en UTF-8 même sous Windows (cp1252)
    except (OSError, subprocess.TimeoutExpired):
        return
    sortie = r.stdout.decode("utf-8", errors="replace").strip()
    if r.returncode == 0 and sortie and "rien à ranger" not in sortie:
        commun.contexte("SessionStart", "Rangement automatique des planches de refs/ :\n" + sortie)


if __name__ == "__main__":
    main()
