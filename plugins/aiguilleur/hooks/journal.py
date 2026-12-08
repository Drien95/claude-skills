"""Hook SessionEnd : une ligne par session dans le journal (0 jeton, ne bloque jamais).

Jetons (entrée, cache écrit et lu, sortie), modèles, durée, contexte final, passation
faite ou non, raison de fin, config et Remote Control. Écrit dans
~/.aiguilleur/journal.jsonl et, pour un projet qui a un dossier .claude, dans
.claude/aiguilleur/sessions.jsonl (exclu de git). Lecture : skills/journal/journal.py.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    import aiguilleur_lib as A
    try:
        entree = json.load(sys.stdin)
    except Exception:
        entree = {}
    if os.environ.get("AIGUILLEUR_OFF"):
        return
    projet = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    entree.setdefault("cwd", projet)
    A.ecrire_journal(A.journal_session(entree), projet)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
