#!/usr/bin/env python3
"""Jauge de contexte réelle, tirée du journal de la session (PostToolUse et Stop). Python 3.8+, bibliothèque standard.

Une session Remote Control n'a pas de ligne d'état : ni Adrien ni le modèle ne voient les jetons. Le journal (transcript_path)
les donne : contexte = entrée + cache lu + cache écrit de la dernière réponse (même calcul que garde_contexte.py).

- PostToolUse (`jauge.py`, après chaque outil, lecture de la fin du journal seulement) : écrit l'état et, au franchissement d'un
  palier (GARDE_ALERTE 190000, PASSATION_SEUIL 200000, GARDE_BLOCAGE 220000), ajoute un message court au contexte du modèle.
  Au-delà du blocage : rappel tous les 10 000 jetons. Un palier n'est dit qu'une fois par session.
- Stop (`jauge.py stop`, fin de tour) : écrit l'état, ajoute une ligne au journal des tours (tours.tsv) et montre à Adrien une ligne de
  jauge (systemMessage ; JAUGE_VISIBLE=0 la coupe).
- Contrairement à passation.py (sessions lancées par demarrer.py seulement), cette jauge sert toute session.

Fichiers, sous <config> = CLAUDE_CONFIG_DIR ou ~/.claude (rien dans les dépôts) :
  econome/etat/<session>.json  état : contexte, départ, palier, tour, heure ; `python jauge.py --etat` affiche le dernier
  econome/tours.tsv            un tour par ligne : durée, réponses, appels d'outils, jetons de début, de fin, ajoutés, lus
0 = palier coupé (comme les autres gardes).
"""
import json
import os
import re
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

ENTETE = ("debut\tfin\tsession\ttour\tduree_s\treponses\tappels_outils\tjetons_debut\tjetons_fin\tjetons_ajoutes\t"
          "jetons_lus\tmodele\n")
FIN_LUE = 262144  # octets lus en fin de journal à chaque outil
PAS_APRES_BLOCAGE = 10000


def config():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def seuils():
    return (commun.entier_env("GARDE_ALERTE", 190000), commun.entier_env("PASSATION_SEUIL", 200000),
            commun.entier_env("GARDE_BLOCAGE", 220000))


def contexte_de(usage):
    return sum((usage.get(c) or 0) for c in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def contexte_fin(chemin):
    """Contexte de la dernière réponse du journal (0 si inconnu), en ne lisant que la fin du fichier."""
    try:
        with open(chemin, "rb") as f:
            f.seek(0, os.SEEK_END)
            taille = f.tell()
            lu = FIN_LUE
            while True:
                debut = max(0, taille - lu)
                f.seek(debut)
                morceau = f.read(taille - debut).decode("utf-8", errors="replace")
                lignes = morceau.split("\n")
                if debut:
                    lignes = lignes[1:]  # la première est coupée
                for ligne in reversed(lignes):
                    if '"usage"' not in ligne:
                        continue
                    try:
                        e = json.loads(ligne)
                    except ValueError:
                        continue
                    msg = e.get("message") if isinstance(e, dict) else None
                    u = msg.get("usage") if isinstance(msg, dict) else None
                    if isinstance(u, dict) and not e.get("isSidechain") and contexte_de(u):
                        return contexte_de(u)
                if debut == 0:
                    return 0
                lu *= 4
    except (OSError, TypeError):
        return 0


def _heure(texte):
    try:
        return datetime.fromisoformat(texte.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return None


def _est_demande(e):
    """Ligne « user » qui ouvre un tour : du texte d'Adrien, pas un résultat d'outil ni une note interne."""
    if e.get("type") != "user" or e.get("isSidechain") or e.get("isMeta"):
        return False
    c = (e.get("message") or {}).get("content")
    if isinstance(c, str):
        return bool(c.strip())
    return isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in c)


def lire_tours(chemin):
    """Les tours du journal : [{debut, fin, reponses, appels, depart, fin_ctx, lus, modele, n}] ; None si illisible."""
    tours, cour, vues = [], None, set()
    try:
        f = open(chemin, encoding="utf-8", errors="replace")
    except (OSError, TypeError):
        return None
    with f:
        for brut in f:
            try:
                e = json.loads(brut)
            except ValueError:
                continue
            if not isinstance(e, dict) or e.get("isSidechain"):
                continue
            heure = e.get("timestamp") or ""
            if _est_demande(e):
                cour = {"debut": heure, "fin": heure, "reponses": 0, "appels": 0, "depart": 0, "fin_ctx": 0,
                        "lus": 0, "modele": "", "n": len(tours) + 1}
                tours.append(cour)
                continue
            if cour is None:
                continue
            if heure:
                cour["fin"] = heure
            msg = e.get("message") if isinstance(e.get("message"), dict) else {}
            if e.get("type") == "assistant":
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        cour["appels"] += 1
                u = msg.get("usage")
                taille = contexte_de(u) if isinstance(u, dict) else 0
                if taille:
                    cour["fin_ctx"] = taille
                    cour["depart"] = cour["depart"] or taille
                    cour["modele"] = msg.get("model") or cour["modele"]
                    requete = e.get("requestId") or "%d-%d" % (cour["n"], cour["reponses"])
                    if requete not in vues:  # une réponse s'écrit sur plusieurs lignes
                        vues.add(requete)
                        cour["reponses"] += 1
                        cour["lus"] += taille
    return tours


def palier(contexte):
    """(nom du palier atteint ou '', clé de rappel) : le plus haut des seuils posés (> 0) franchi."""
    alerte, passation, blocage = seuils()
    if 0 < blocage <= contexte:
        return "blocage", "blocage-%d" % ((contexte - blocage) // PAS_APRES_BLOCAGE)
    if 0 < passation <= contexte:
        return "passation", "passation"
    if 0 < alerte <= contexte:
        return "alerte", "alerte"
    return "", ""


def message_palier(nom, contexte, chemin_etat):
    ko = contexte // 1000
    fin = " État : %s" % chemin_etat
    if nom == "alerte":
        return ("[jauge] Contexte réel : %d k jetons (rappel à %d k). Finis l'étape en cours, n'ouvre aucun gros fichier, "
                "prépare la passation.%s" % (ko, seuils()[0] // 1000, fin))
    if nom == "passation":
        return ("[jauge] Contexte réel : %d k jetons, seuil de passation (%d k) franchi. Écris la passation MAINTENANT "
                "(reprise.md ou 00_lire/passation.md, une demi-page), committe, puis dis à Adrien de couper la session et "
                "de repartir d'une session neuve.%s" % (ko, seuils()[1] // 1000, fin))
    return ("[jauge] Contexte réel : %d k jetons, au-dessus du blocage (%d k). Plus aucune nouvelle tâche : passation "
            "immédiate, puis coupe la session (l'auto-compactage approche, vers 230 k).%s" % (ko, seuils()[2] // 1000, fin))


def dossier_etat():
    return os.path.join(config(), "econome", "etat")


def chemin_etat_de(session):
    return os.path.join(dossier_etat(), "%s.json" % (re.sub(r"\W", "", session or "") or "inconnue"))


def lire_etat(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ecrire_etat(chemin, etat):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(etat, f, ensure_ascii=False, indent=1)
    os.replace(tmp, chemin)


def mettre_a_jour(ev, contexte):
    """Écrit l'état et rend (état, message de palier à dire ou '')."""
    chemin = chemin_etat_de(ev.get("session_id"))
    ancien = lire_etat(chemin)
    nom, cle = palier(contexte)
    dit = ancien.get("cles_dites") or []
    message = ""
    if nom and cle not in dit:
        message = message_palier(nom, contexte, chemin)
        dit = dit + [cle]
    etat = {"session": ev.get("session_id") or "", "contexte": contexte,
            "depart": ancien.get("depart") or contexte, "pic": max(contexte, ancien.get("pic") or 0),
            "palier": nom, "cles_dites": dit, "seuils": list(seuils()), "journal": ev.get("transcript_path") or "",
            "maj": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    ecrire_etat(chemin, etat)
    return etat, message


def ligne_tour(session, t):
    s0, s1 = _heure(t["debut"]), _heure(t["fin"])
    duree = round(s1 - s0, 1) if s0 is not None and s1 is not None else ""
    return [t["debut"][:19], t["fin"][:19], re.sub(r"\W", "", session or "")[:8], t["n"], duree, t["reponses"], t["appels"],
            t["depart"], t["fin_ctx"], t["fin_ctx"] - t["depart"], t["lus"], t["modele"]]


def journaliser(session, t):
    """Ajoute le tour au TSV, ou remplace sa ligne (un Stop peut tomber deux fois dans un même tour)."""
    chemin = os.path.join(config(), "econome", "tours.tsv")
    ligne = "\t".join(str(v) for v in ligne_tour(session, t)) + "\n"
    cle = "\t".join(ligne.split("\t")[:1] + ligne.split("\t")[2:4])  # début, session, n
    try:
        with open(chemin, encoding="utf-8") as f:
            lignes = f.readlines()
    except OSError:
        lignes = [ENTETE]
    if not lignes or lignes[0] != ENTETE:
        lignes = [ENTETE] + [x for x in lignes if x != ENTETE]
    for i, x in enumerate(lignes[1:], 1):
        c = x.split("\t")
        if "\t".join(c[:1] + c[2:4]) == cle:
            lignes[i] = ligne
            break
    else:
        lignes.append(ligne)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(lignes)


def ligne_visible(contexte, t):
    alerte, passation, blocage = seuils()
    cible = passation or alerte
    texte = "Jauge : %d k jetons de contexte" % (contexte // 1000)
    if cible:
        texte += " (passation à %d k, reste %d k)" % (cible // 1000, max(0, cible - contexte) // 1000)
    if t:
        duree = _heure(t["fin"]) - _heure(t["debut"]) if _heure(t["fin"]) and _heure(t["debut"]) else 0
        texte += " · tour %d : %d s, %d appels, +%d k" % (t["n"], round(duree), t["appels"], (t["fin_ctx"] - t["depart"]) // 1000)
    return texte


def sortie_json(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=True))
    sys.stdout.flush()


def apres_outil(ev):
    contexte = contexte_fin(ev.get("transcript_path"))
    if not contexte:
        return 0
    _, message = mettre_a_jour(ev, contexte)
    if message:
        sortie_json({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": message}})
    return 0


def fin_de_tour(ev):
    tours = lire_tours(ev.get("transcript_path")) or []
    t = tours[-1] if tours else None
    contexte = (t or {}).get("fin_ctx") or contexte_fin(ev.get("transcript_path"))
    if not contexte:
        return 0
    mettre_a_jour(ev, contexte)
    if t and t["reponses"]:
        journaliser(ev.get("session_id"), t)
    if os.environ.get("JAUGE_VISIBLE", "1") != "0":
        sortie_json({"systemMessage": ligne_visible(contexte, t)})
    return 0


def afficher_etat():
    dossier = dossier_etat()
    try:
        fichiers = sorted((os.path.join(dossier, x) for x in os.listdir(dossier) if x.endswith(".json")), key=os.path.getmtime)
    except OSError:
        fichiers = []
    if not fichiers:
        commun.dire("Aucun état de jauge dans %s (la session n'a pas encore fini d'outil ni de tour).\n" % dossier)
        return 1
    e = lire_etat(fichiers[-1])
    commun.dire("contexte %d jetons (départ %d, pic %d), palier %s, seuils %s, mis à jour %s\n"
                % (e.get("contexte", 0), e.get("depart", 0), e.get("pic", 0), e.get("palier") or "aucun",
                   e.get("seuils"), e.get("maj")))
    return 0


def main():
    if "--etat" in sys.argv[1:]:
        return afficher_etat()
    ev = commun.lire_evenement()
    try:
        return fin_de_tour(ev) if "stop" in sys.argv[1:] or ev.get("hook_event_name") == "Stop" else apres_outil(ev)
    except OSError:
        return 0  # une jauge ne doit jamais gêner la session


if __name__ == "__main__":
    sys.exit(main())
