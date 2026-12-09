"""Hook SessionEnd : retire le medium forcé par demarrer.py (0 jeton, ne bloque jamais).

demarrer.py pose `env.CLAUDE_CODE_EFFORT_LEVEL=medium` dans .claude/settings.local.json pour qu'un sujet
medium tienne toute la session. Un retrait en cours de session ne prend pas (la variable est déjà dans le
processus) : on le retire donc en fin de session, pour que la session suivante, d'un autre sujet,
parte avec son effort normal.
"""
import json
import os
import sys

CLE = "CLAUDE_CODE_EFFORT_LEVEL"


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


def main():
    try:
        entree = json.load(sys.stdin)
    except Exception:
        entree = {}
    retirer(os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
