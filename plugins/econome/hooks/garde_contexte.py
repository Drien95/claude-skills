#!/usr/bin/env python3
"""Garde de contexte (UserPromptSubmit). Repris du projet GMod (R002), 01/12/2026.

- contexte >= GARDE_ALERTE (100 000) : rappel ajouté au message (préparer la passation).
- contexte >= GARDE_BLOCAGE (150 000) : message bloqué ; faire la passation puis /clear.
- Un message qui commence par "!force" passe toujours (pour demander la passation).
0 = garde coupée.
Les seuils sont ceux d'une session qui démarre vers GARDE_BASE (45 000, session en terminal). Une session qui démarre
plus lourd (app de bureau : ~90 000) les voit décalés d'autant, plafonné à 60 000 : sinon la garde sonne dès le
1er message et bloque après 1 ou 2 tours de travail (constat du 08/12/2026).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402


def main():
    ev = commun.lire_evenement()
    if (ev.get("prompt") or "").lstrip().startswith("!force"):
        return 0
    alerte = commun.entier_env("GARDE_ALERTE", 100000)
    blocage = commun.entier_env("GARDE_BLOCAGE", 150000)
    depart, taille = commun.tailles_contexte(ev.get("transcript_path") or "")
    decalage = min(max(0, depart - commun.entier_env("GARDE_BASE", 45000)), 60000)
    if alerte:
        alerte += decalage
    if blocage:
        blocage += decalage
    if 0 < blocage <= taille:
        commun.dire(erreur=True, texte="Contexte à %d jetons (limite %d, départ %d) : chaque message relit tout. Écris '!force' suivi de la "
                         "demande de passation (/builds-evo:relais, /releve...), puis /clear et repars de la "
                         "passation.\n" % (taille, blocage, depart))
        return 2
    if 0 < alerte <= taille:
        commun.dire(texte="[garde de contexte] Contexte à %d jetons (départ %d). Finis l'étape en cours, puis propose la "
                         "passation. Ne relis aucun gros fichier en entier." % (taille, depart))
    return 0


if __name__ == "__main__":
    sys.exit(main())
