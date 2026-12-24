#!/usr/bin/env python3
"""Garde de contexte (UserPromptSubmit). Repris du projet GMod (R002), 01/12/2026.

- contexte >= GARDE_ALERTE (350 000) : rappel ajouté au message (préparer la passation).
- contexte >= GARDE_HAUT (400 000) : alerte plus ferme (passation tout de suite).
- Aucun blocage : le message arrive toujours à Claude (demande d'Adrien, 24/12/2026 : à 220 000, ses fils ne répondaient
  plus, avec un départ de session vers 112 000).
0 = palier coupé.
Seuils fixes depuis 0.6.0 : pas de décalage selon le poids de départ. La fenêtre de claude-sonnet-5-6 et claude-opus-5-6
est de 1 000 000 (documentation de l'API, 24/12/2026) : la limite est le coût de relecture, pas la fenêtre.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402


def main():
    ev = commun.lire_evenement()
    alerte = commun.entier_env("GARDE_ALERTE", 350000)
    haut = commun.entier_env("GARDE_HAUT", 400000)
    depart, taille = commun.tailles_contexte(ev.get("transcript_path") or "")
    if 0 < haut <= taille:
        commun.dire(texte="[garde de contexte] Contexte à %d jetons (repère haut %d, départ %d). Réponds au message, puis "
                         "fais la passation (/builds-evo:relais, /releve...) avant toute nouvelle tâche et dis à Adrien "
                         "de repartir d'une session neuve." % (taille, haut, depart))
    elif 0 < alerte <= taille:
        commun.dire(texte="[garde de contexte] Contexte à %d jetons (départ %d). Finis l'étape en cours, puis propose la "
                         "passation. Ne relis aucun gros fichier en entier." % (taille, depart))
    return 0


if __name__ == "__main__":
    sys.exit(main())
