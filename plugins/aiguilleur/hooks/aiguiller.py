"""Hook SessionStart : pose le profil d'outils d'un projet à sa première ouverture.

Silencieux et sans effet si le projet est déjà connu. N'écrit rien dans le
contexte du modèle (systemMessage seulement, visible par Adrien). Ne bloque
jamais : toute erreur est avalée.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def rappel_conseiller():
    """/advisor est enregistré pour toutes les sessions : le signaler au démarrage."""
    import aiguilleur_lib as A
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    modele = A.lire_json(os.path.join(base, "settings.json"), {}).get("advisorModel")
    if modele and str(modele).lower() not in ("off", "none", ""):
        return ("Conseiller %s actif pour toutes les sessions (chaque consultation relit toute la conversation). "
                "Tâche courante : /advisor off." % modele)
    return ""


def profil(entree):
    """Pose le profil du projet à sa première ouverture ; rend le message à afficher ou ''."""
    import aiguilleur_lib as A

    projet = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    etat = A.lire_etat()
    if A.cle(projet) in etat:
        return ""
    c = A.conf()
    if not A.est_eligible(projet, c):
        return ""
    noms = A.choisir_profils(projet, c)
    fiche = A._fiche(etat, projet)
    if not noms:
        fiche["profils"] = []
        A.ecrire_etat(etat)
        return ""
    # Pas de MCP ici : la session qui démarre écrit aussi ~/.claude.json.
    faits, mcp_proposes = A.appliquer_profils(projet, noms, etat, c, avec_mcp=False)
    A.ecrire_etat(etat)
    if not faits and not mcp_proposes:
        return ""
    msg = "Aiguilleur : profil %s pour ce dossier." % "+".join(noms)
    if faits:
        msg += (" Posé : %s. Tape /reload-plugins maintenant : avant ton premier message"
                " ça ne coûte rien." % ", ".join(faits))
    serveurs = [m for m in mcp_proposes if "(" not in m]
    absents = [m for m in mcp_proposes if "(" in m]
    if serveurs:
        msg += (" Serveurs MCP du profil : %s ; demande-les à Claude (skill outils) si tu en as besoin."
                % ", ".join(serveurs))
    if absents:
        msg += " Absents : %s." % ", ".join(absents)
    return msg


def main():
    try:
        entree = json.load(sys.stdin)
    except Exception:
        entree = {}
    if entree.get("source") not in (None, "startup") or os.environ.get("AIGUILLEUR_OFF"):
        return
    morceaux = []
    for f in (profil, lambda e: rappel_conseiller()):
        try:
            m = f(entree)
        except Exception:
            m = ""
        if m:
            morceaux.append(m)
    if morceaux:
        print(json.dumps({"systemMessage": " ".join(morceaux)}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
