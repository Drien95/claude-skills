#!/usr/bin/env python3
"""Garde de changement de modèle (PreModelSwitch). Repris du projet GMod (R002), 01/12/2026.

Changer de modèle en cours de session jette le cache : tout le contexte est réécrit au prix fort.
Bloque (code 2) si le contexte dépasse MODELE_SEUIL (30 000 jetons), sauf MODELE_LIBRE=1.
Contexte lu dans le champ context_tokens de l'événement, sinon dans le journal (transcript_path).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402


def main():
    if os.environ.get("MODELE_LIBRE") == "1":
        return 0
    ev = commun.lire_evenement()
    taille = ev.get("context_tokens")
    if not isinstance(taille, int):
        taille = commun.taille_contexte(ev.get("transcript_path") or "")
    seuil = commun.entier_env("MODELE_SEUIL", 30000)
    if seuil <= 0 or taille < seuil:
        return 0
    commun.dire(erreur=True, texte="Changement de modèle bloqué : %d jetons de contexte seraient réécrits sans cache. "
                     "Fais la passation (relais ou relève du projet), /clear, puis change de modèle en début "
                     "de session. MODELE_LIBRE=1 pour passer outre.\n" % taille)
    return 2


if __name__ == "__main__":
    sys.exit(main())
