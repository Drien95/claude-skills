#!/usr/bin/env python3
"""Banc chiffré des sessions réelles : départ, composition, reprise, compactages, PR, hooks. Lecture des journaux.

  python 40_outils/banc_sessions.py SORTIE [--depuis AAAA-MM-JJTHH:MM] [--projets DOSSIER]

Écrit dans SORTIE : sessions.tsv, composition.tsv, appels.tsv (demarrer.py et pr.py), compactages.tsv,
hooks_stop.tsv. Heures en UTC. Les jetons « mesurés » viennent du champ usage de l'API ; les « estimés »
valent caractères / 3,2. Aucun texte de conversation n'est écrit."""
import argparse
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

DOSSIERS = ("C--Project-RECHERCHE-GMOD", "C--Project-SaintSeiya-GMod", "C--Project-claude-skills")
# En position de commande seulement : un nom cité dans un grep ou un texte ne compte pas.
APPELS = re.compile(r"""(?:^|[;&\n]\s*)python3?\s+["']?[^\s"';|&]*?\b(demarrer|pr)\.py["']?"""
                    r"""[ \t]+(["'][^"'\n]+|[a-z][\w-]*)""")
REPERE = 150_000  # seuil de passation des règles d'Adrien
PIECES = ("instructions", "skill_listing", "agent_listing_delta", "deferred_tools_delta",
          "hook_additional_context", "session_context", "environment")


def estime(objet) -> int:
    texte = objet if isinstance(objet, str) else json.dumps(objet, ensure_ascii=False)
    return int(len(texte) / 3.2)


def contexte(usage: dict) -> int:
    return sum(usage.get(c) or 0 for c in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def secondes(debut: str, fin: str) -> float:
    return (datetime.fromisoformat(fin.replace("Z", "+00:00"))
            - datetime.fromisoformat(debut.replace("Z", "+00:00"))).total_seconds()


class Session:
    """Une passe sur un journal ; chaque type de ligne a sa méthode (table dans lire)."""

    def __init__(self):
        self.debut = self.modele = self.effort = ""
        self.depart = self.pic = self.lus = self.lus_au_dela = 0
        self.requetes: set = set()
        self.pieces: dict[str, int] = {}
        self.appels: list[dict] = []
        self.compactages: list[tuple] = []
        self.stops: list[list[int]] = []
        self._ouverts: dict[str, dict] = {}
        self._sans_suite: list[dict] = []

    def assistant(self, ligne: dict):
        message = ligne.get("message") or {}
        usage = message.get("usage")
        if not usage or ligne.get("isSidechain"):
            return
        taille = contexte(usage)
        if not taille:
            return
        if not self.depart:
            self.depart, self.debut = taille, ligne.get("timestamp", "")
            self.modele, self.effort = message.get("model", ""), ligne.get("effort", "")
        self.pic = max(self.pic, taille)
        requete = ligne.get("requestId") or len(self.requetes)  # une réponse = plusieurs lignes
        if requete not in self.requetes:
            self.requetes.add(requete)
            self.lus += taille
            self.lus_au_dela += max(0, taille - REPERE)
        for appel in self._sans_suite:
            appel["jetons_ajoutes"] = taille - appel["avant"]
        self._sans_suite = []
        for bloc in message.get("content") or []:
            commande = (bloc.get("input") or {}).get("command", "") if bloc.get("type") == "tool_use" else ""
            trouve = APPELS.search(commande)
            if trouve:
                self._ouverts[bloc["id"]] = {"outil": trouve.group(1), "arg": trouve.group(2).strip("\"'"),
                                             "heure": ligne.get("timestamp", ""), "avant": taille}

    def user(self, ligne: dict):
        contenu = (ligne.get("message") or {}).get("content")
        for bloc in contenu if isinstance(contenu, list) else []:
            appel = self._ouverts.pop(bloc.get("tool_use_id"), None)
            if appel:
                appel["duree_s"] = round(secondes(appel["heure"], ligne.get("timestamp", appel["heure"])), 1)
                appel["jetons_sortie_estimes"] = estime(bloc.get("content") or "")
                appel["jetons_ajoutes"] = ""
                self.appels.append(appel)
                self._sans_suite.append(appel)

    def system(self, ligne: dict):
        if ligne.get("subtype") == "compact_boundary":
            m = ligne.get("compactMetadata") or {}
            self.compactages.append((ligne.get("timestamp", ""), m.get("trigger"), m.get("preTokens"),
                                     m.get("postTokens"), round((m.get("durationMs") or 0) / 1000, 1)))
        if ligne.get("subtype") == "stop_hook_summary":
            durees = [h["durationMs"] for h in ligne.get("hookInfos") or [] if "durationMs" in h]
            if durees:
                self.stops.append(durees)

    def attachment(self, ligne: dict):
        piece = ligne.get("attachment") or {}
        nom = piece.get("type")
        if nom == "prompt_snapshot" and piece.get("tools") and "schemas_outils" not in self.pieces:
            self.pieces["schemas_outils"] = estime(piece["tools"])  # écrit après la 1re réponse
        if self.depart:
            return
        if nom in PIECES:
            self.pieces[nom] = self.pieces.get(nom, 0) + estime(piece.get("content") or piece)
        if nom == "prompt_snapshot":
            self.pieces["prompt_systeme"] = estime(piece.get("systemPrompt") or "")


def lire(chemin: Path) -> Session:
    s = Session()
    table = {"assistant": s.assistant, "user": s.user, "system": s.system, "attachment": s.attachment}
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for brut in f:
            try:
                ligne = json.loads(brut)
            except ValueError:
                continue
            if ligne.get("type") in table:
                table[ligne["type"]](ligne)
    return s


def ecrire(chemin: Path, entete: str, lignes: list):
    texte = [entete.replace(" ", "\t")] + ["\t".join(str(v) for v in ligne) for ligne in lignes]
    chemin.write_text("\n".join(texte) + "\n", encoding="utf-8", newline="\n")


def collecter(projets: Path, depuis: str) -> list:
    trouves = []
    for dossier in DOSSIERS:
        for chemin in sorted((projets / dossier).glob("*.jsonl")):
            s = lire(chemin)
            if s.depart and s.debut >= depuis:
                trouves.append((s.debut, dossier.removeprefix("C--Project-"), chemin.stem[:8], s))
    return sorted(trouves, key=lambda t: t[0])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--depuis", default="2026-12-08T00:00")
    ap.add_argument("--projets", type=Path, default=Path.home() / ".claude" / "projects")
    a = ap.parse_args(argv)
    sessions = collecter(a.projets, a.depuis)
    if not sessions:
        print("aucune session depuis %s dans %s" % (a.depuis, a.projets), file=sys.stderr)
        return 1
    a.sortie.mkdir(parents=True, exist_ok=True)
    ecrire(a.sortie / "sessions.tsv", "debut depot session modele effort jetons_depart jetons_pic reponses jetons_lus lus_au_dela_150k",
           [(d[:19], p, i, s.modele, s.effort, s.depart, s.pic, len(s.requetes), s.lus, s.lus_au_dela)
            for d, p, i, s in sessions])
    ecrire(a.sortie / "composition.tsv", "session piece jetons_estimes",
           [(i, n, v) for _, _, i, s in sessions for n, v in sorted(s.pieces.items())])
    ecrire(a.sortie / "appels.tsv", "heure session outil argument duree_s jetons_sortie_estimes jetons_ajoutes",
           [(c["heure"][:19], i, c["outil"], re.sub(r"\s+", " ", c["arg"])[:40], c["duree_s"],
             c["jetons_sortie_estimes"], c["jetons_ajoutes"]) for _, _, i, s in sessions for c in s.appels])
    ecrire(a.sortie / "compactages.tsv", "heure session declencheur jetons_avant jetons_apres duree_s",
           [(c[0][:19], i) + c[1:] for _, _, i, s in sessions for c in s.compactages])
    ecrire(a.sortie / "hooks_stop.tsv", "session fins_de_tour hooks mediane_du_plus_lent_ms max_ms",
           [(i, len(s.stops), max(map(len, s.stops)), int(statistics.median(map(max, s.stops))),
             max(map(max, s.stops))) for _, _, i, s in sessions if s.stops])
    print("%d sessions, TSV écrits dans %s" % (len(sessions), a.sortie))
    return 0


if __name__ == "__main__":
    sys.exit(main())
