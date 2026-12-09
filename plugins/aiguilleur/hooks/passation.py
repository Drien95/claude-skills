"""Hook Stop : passation automatique en fin d'étape (0 jeton tant qu'elle est à jour).

Quand Claude finit sa réponse et que des commits ont été faits depuis la dernière mise à
jour du fichier de passation (00_lire/passation.md ou docs/passation.md), la fin est refusée une fois
avec la consigne de mettre la passation à jour et de la committer. Une seule demande par
session et par état du dépôt (HEAD) : pas de boucle. AIGUILLEUR_PASSATION=0 la coupe,
AIGUILLEUR_PASSATION=chemin en choisit un autre. Ne bloque jamais sur une erreur.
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
    if os.environ.get("AIGUILLEUR_OFF") or entree.get("stop_hook_active"):
        return
    projet = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    texte = A.demande_passation(projet)
    if not texte:
        return
    tete = (A.git(projet, "rev-parse", "HEAD") or "").strip()
    chemin = os.path.join(A.dossier_etat(), "passation_demandes.json")
    vus = A.lire_json(chemin, {})
    cle = "%s|%s" % (entree.get("session_id") or "?", A.cle(projet))
    if vus.get(cle) == tete:
        return
    vus[cle] = tete
    if len(vus) > 200:
        vus = dict(list(vus.items())[-100:])
    A.ecrire_json(chemin, vus)
    print(json.dumps({"decision": "block", "reason": texte}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
