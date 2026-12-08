"""Hook SessionStart : profil d'outils, modèle et effort du projet, bandeau de démarrage.

1re ouverture d'un dossier : pose son profil (plugins, réglages). À chaque démarrage
d'un dossier profilé : repose modèle et effort s'ils manquent, puis affiche une ligne
(modèle, effort, plugins, config) pour Adrien. Le contexte du modèle ne reçoit cette
ligne qu'en cas d'écart avec le profil ou en Remote Control. Ne bloque jamais.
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


def profil(entree, sortie):
    """Pose le profil à la 1re ouverture, impose modèle et effort ensuite ; rend le message ou ''."""
    import aiguilleur_lib as A

    projet = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    etat = A.lire_etat()
    c = A.conf()
    if A.cle(projet) in etat:
        noms = etat[A.cle(projet)].get("profils") or []
        connus = c.get("dossiers", {}).get(os.path.basename(os.path.abspath(projet)))
        if connus is not None and list(connus) != list(noms):
            # profil changé dans profils.json : le nouveau vaut pour ce dossier (plugins et réglages manquants)
            A.appliquer_profils(projet, list(connus), etat, c, avec_mcp=False)
            noms = list(connus)
            A.ecrire_etat(etat)
        if not noms:
            return ""
        avant = A.modele_effort(projet, entree)
        poses = A.imposer(projet, noms, etat, c)
        poses += ["coupé:" + x for x in A.nettoyer(projet, noms, etat, c)]
        if poses:
            A.ecrire_etat(etat)
        sortie["bandeau"] = A.bandeau(projet, entree, noms, c, poses, avant, sortie.setdefault("carte", {}))
        return ""
    if not A.est_eligible(projet, c):
        return ""
    noms = A.choisir_profils(projet, c)
    fiche = A._fiche(etat, projet)
    if not noms:
        fiche["profils"] = []
        A.ecrire_etat(etat)
        return ""
    avant = A.modele_effort(projet, entree)
    # Pas de MCP ici : la session qui démarre écrit aussi ~/.claude.json.
    faits, mcp_proposes = A.appliquer_profils(projet, noms, etat, c, avec_mcp=False)
    faits += ["coupé:" + x for x in A.nettoyer(projet, noms, etat, c)]
    A.ecrire_etat(etat)
    sortie["bandeau"] = A.bandeau(projet, entree, noms, c, faits, avant, sortie.setdefault("carte", {}))
    if not faits and not mcp_proposes:
        return ""
    msg = "Aiguilleur : profil %s pour ce dossier." % "+".join(noms)
    poses_vus = [f for f in faits if not f.startswith("coupé:")]
    if poses_vus:
        msg += (" Posé : %s. Tape /reload-plugins maintenant : avant ton premier message"
                " ça ne coûte rien." % ", ".join(poses_vus))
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
    sortie, morceaux = {}, []
    for f in (lambda e: profil(e, sortie), lambda e: rappel_conseiller()):
        try:
            m = f(entree)
        except Exception:
            m = ""
        if m:
            morceaux.append(m)
    try:
        import carte
        carte.montrer(sortie.get("carte"))
    except Exception:
        pass  # la carte est un confort : jamais bloquer le démarrage
    ligne, contexte = sortie.get("bandeau") or ("", "")
    if ligne:
        morceaux.insert(0, ligne)
    if not morceaux:
        return
    rendu = {"systemMessage": " ".join(morceaux)}
    if contexte:
        rendu["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": contexte}
    print(json.dumps(rendu))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
