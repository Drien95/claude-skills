#!/usr/bin/env python3
"""Rappel (PostToolUse Edit) : au 5e fichier retouché à la main dans une session, proposer un outil. Une seule fois."""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

SEUIL = 5
RAPPEL = ("%d fichiers retouchés à la main dans cette session. Règle d'Adrien : une correction qui se répète "
          "ne se fait jamais à la main. Écrire ou réutiliser un outil (script, `ss …`), l'appliquer en une passe, "
          "puis vérifier.")


def compter(session, chemin, dossier):
    """Nombre de fichiers distincts retouchés ; 0 si ce fichier était déjà compté."""
    etat = os.path.join(dossier, "econome-retouches-%s.txt" % re.sub(r"\W", "_", session)[:64])
    try:
        with open(etat, encoding="utf-8") as f:
            vus = f.read().splitlines()[:SEUIL]
    except OSError:
        vus = []
    if chemin in vus or len(vus) >= SEUIL:
        return 0
    with open(etat, "a", encoding="utf-8") as f:
        f.write(chemin + "\n")
    return len(vus) + 1


def main():
    evenement = commun.lire_evenement()
    chemin = (evenement.get("tool_input") or {}).get("file_path") or ""
    seuil = commun.entier_env("ECONOME_SEUIL_RETOUCHES", SEUIL)
    if chemin and compter(str(evenement.get("session_id") or ""), chemin, tempfile.gettempdir()) == seuil:
        sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                           "additionalContext": RAPPEL % seuil}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
