#!/usr/bin/env python3
"""Crochets du savoir (SessionStart, UserPromptSubmit, PostToolUse, PostToolUseFailure, Stop) : lanceur léger, Python 3.9+.

Le code est dans le dépôt castlevania-apprentissage (40_outils/savoir_hook.py) : paquet de départ du sujet, règles proposées
quand un symptôme connu apparaît (mots d'Adrien, commande en échec, contrôle refusé, juge sous 7,5/10), journal d'usage.
Ce lanceur retrouve le dépôt et l'appelle dans le même processus (un seul démarrage de Python). Il ne bloque jamais :
dépôt introuvable ou erreur = sortie 0 sans rien dire. SAVOIR_HOOK=0 coupe tout.

Recherche du dépôt, dans l'ordre : SAVOIR_DEPOT ; <dossier du projet>/depots/castlevania-apprentissage ; le dossier du projet
lui-même ; C:\\Project\\RECHERCHE_GMOD\\depots\\castlevania-apprentissage ; C:\\Project\\castlevania-apprentissage ; ~/castlevania-apprentissage.
"""
import os
import sys

NOM = "castlevania-apprentissage"
CIBLE = os.path.join("40_outils", "savoir_hook.py")


def candidats():
    projet = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return [os.environ.get("SAVOIR_DEPOT"), os.path.join(projet, "depots", NOM), projet,
            r"C:\Project\RECHERCHE_GMOD\depots" + "\\" + NOM, "C:\\Project\\" + NOM, os.path.expanduser("~/" + NOM)]


def depot():
    for d in candidats():
        if d and os.path.isfile(os.path.join(d, CIBLE)):
            return d
    return None


def main():
    if os.environ.get("SAVOIR_HOOK") == "0":
        return 0
    d = depot()
    if not d:
        return 0
    sys.path.insert(0, os.path.join(d, "40_outils"))
    import savoir_hook
    return savoir_hook.main([])


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code or 0)
