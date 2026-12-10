"""Hook SessionEnd : retire le medium forcé par demarrer.py (0 jeton, ne bloque jamais).

demarrer.py pose `env.CLAUDE_CODE_EFFORT_LEVEL=medium` dans .claude/settings.local.json pour qu'un sujet
medium tienne toute la session. Un retrait en cours de session ne prend pas (la variable est déjà dans le
processus) : on le retire donc en fin de session, pour que la session suivante, d'un autre sujet,
parte avec son effort normal.

Arrête aussi la boucle du point d'état que demarrer.py a lancée pour cette session (marque dans ~/.claude/etat_fond).
"""
import json
import os
import re
import subprocess
import sys

CLE = "CLAUDE_CODE_EFFORT_LEVEL"
MARQUES = os.path.join(os.path.expanduser("~"), ".claude", "etat_fond")


def retirer(projet):
    """Retire le medium forcé de <projet>/.claude/settings.local.json ; vrai si retiré."""
    chemin = os.path.join(projet, ".claude", "settings.local.json")
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            local = json.load(f)
    except (OSError, ValueError):
        return False
    env = local.get("env")
    if not isinstance(env, dict) or env.get(CLE) != "medium":
        return False
    env.pop(CLE)
    if not env:
        del local["env"]
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(json.dumps(local, indent=2, ensure_ascii=False) + "\n")
    return True


def arreter_point(session, marques=MARQUES):
    """Arrête la boucle d'état lancée pour cette session ; vrai si l'arrêt a été demandé."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", session or ""):
        return False
    marque = os.path.join(marques, session + ".json")
    try:
        with open(marque, encoding="utf-8") as f:
            point = json.load(f)
        outil = os.path.join(point["worktree"], "40_outils", "etat_session.py")
        sujet = point["sujet"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    os.remove(marque)
    if not os.path.isfile(outil) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", str(sujet)):
        return False
    return subprocess.run([sys.executable, outil, sujet, "--arret"], capture_output=True, timeout=30).returncode == 0


def main():
    try:
        entree = json.load(sys.stdin)
    except Exception:
        entree = {}
    retirer(os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd())
    arreter_point(entree.get("session_id"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
