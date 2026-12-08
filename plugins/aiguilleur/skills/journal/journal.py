"""Journal des sessions de l'aiguilleur, en tableau (0 jeton de modèle).

Usage : python journal.py [N] [--projet NOM] [--json]
Lit ~/.aiguilleur/journal.jsonl (ou AIGUILLEUR_ETAT) ; N dernières sessions (20 par défaut).
"""
import json
import os
import sys


def lire(chemin):
    lignes = []
    try:
        with open(chemin, encoding="utf-8") as f:
            for l in f:
                try:
                    lignes.append(json.loads(l))
                except ValueError:
                    pass
    except FileNotFoundError:
        pass
    return lignes


def k(n):
    return "%dk" % round((n or 0) / 1000)


def tableau(sessions):
    tete = "| Début | Projet | Durée | Modèles | Écrit | Lu | Sortie | Conseiller | Départ | Contexte fin | Passation | Outils | Fin | Config |"
    out = [tete, "|" + "---|" * 14]
    for s in sessions:
        j = s.get("jetons") or {}
        cs = s.get("conseiller") or {}
        out.append("| %s | %s | %s min | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s%s |" % (
            (s.get("debut") or "?")[:16].replace("T", " "), os.path.basename(s.get("projet") or "?"),
            s.get("duree_min", "?"), ", ".join("%s %d" % kv for kv in (s.get("modeles") or {}).items()) or "?",
            k(j.get("cache_ecrit")), k(j.get("cache_lu")), k(j.get("sortie")),
            "%d appels, %s" % (cs.get("appels", 0), k(cs.get("jetons"))) if cs.get("appels") or cs.get("jetons") else "aucun",
            k(s.get("contexte_debut")), k(s.get("contexte_fin")),
            "oui" if s.get("passation") else "NON", "; ".join(s.get("outils") or []) or "-", s.get("fin_par") or "?", s.get("config") or "?",
            ", RC" if s.get("remote_control") else ""))
    return "\n".join(out)


def main(args):
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # console Windows en cp1252
    except Exception:
        pass
    base = os.environ.get("AIGUILLEUR_ETAT") or os.path.join(os.path.expanduser("~"), ".aiguilleur")
    sessions = lire(os.path.join(base, "journal.jsonl"))
    if "--projet" in args:
        nom = args[args.index("--projet") + 1].lower()
        sessions = [s for s in sessions if os.path.basename(s.get("projet") or "").lower() == nom]
    n = next((int(a) for a in args if a.isdigit()), 20)
    sessions = sessions[-n:]
    if "--json" in args:
        print(json.dumps(sessions, ensure_ascii=False))
    else:
        print(tableau(sessions) if sessions else "Journal vide : aucune session finie depuis l'installation.")


if __name__ == "__main__":
    main(sys.argv[1:])
