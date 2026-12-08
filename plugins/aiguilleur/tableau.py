"""Tableau de bord des sessions Claude Code ouvertes sur ce PC (demande d'Adrien, 08/12/2026). 0 jeton.

Sources, toutes locales : <config>/sessions/<pid>.json (sessions ouvertes), <config>/projects/*/<session>.jsonl
(journal) et <session>/subagents/ (agents). Les fils cloud n'écrivent rien ici : ils sont absents, pas à zéro.

    python tableau.py            ouvre la fenêtre
    python tableau.py --json     un relevé
    python tableau.py --flux 4   un relevé par ligne toutes les 4 s (lu par tableau.ps1)
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

import carte

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tableau.ps1")
MAX_SESSIONS, MAX_FICHES, MAX_AGENTS, AGENT_RECENT = 30, 1000, 500, 600
ETATS = {"busy": "au travail", "idle": "en attente"}


def dossiers_config(env=None, racine=None):
    """Les dossiers de config qui tiennent un registre de sessions (.claude, .claude-gmod…)."""
    env = os.environ if env is None else env
    racine = racine or os.path.expanduser("~")
    candidats = glob.glob(os.path.join(glob.escape(racine), ".claude*"))
    if env.get("CLAUDE_CONFIG_DIR"):
        candidats.append(env["CLAUDE_CONFIG_DIR"])
    uniques = {os.path.normcase(os.path.abspath(c)): os.path.abspath(c) for c in candidats}
    return [c for _, c in sorted(uniques.items()) if os.path.isdir(os.path.join(c, "sessions"))]


def processus_vivant(pid, debut):
    """Le processus tourne et c'est bien celui de la fiche : même heure de départ, car un PID se réutilise."""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.argtypes, k.OpenProcess.restype = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD], wintypes.HANDLE
    k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    poignee = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not poignee:
        return False
    try:
        code, temps = wintypes.DWORD(), [wintypes.FILETIME() for _ in range(4)]
        if not k.GetExitCodeProcess(poignee, ctypes.byref(code)) or code.value != 259:  # STILL_ACTIVE
            return False
        if not debut or not k.GetProcessTimes(poignee, *[ctypes.byref(t) for t in temps]):
            return True
        return str(temps[0].dwHighDateTime << 32 | temps[0].dwLowDateTime) == str(debut)
    finally:
        k.CloseHandle(poignee)


def _lire(chemin):
    """{} si le fichier manque, est abîmé ou en cours d'écriture : le tableau ne fait que lire."""
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _date(chemin):
    try:
        return os.path.getmtime(chemin)
    except OSError:  # supprimé entre la recherche et la lecture
        return 0.0


def instant(texte):
    try:
        return datetime.fromisoformat(str(texte).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _n(usage, cle):
    v = usage.get(cle)
    return v if isinstance(v, int) else 0


class Compteur:
    """Un journal lu au fil de l'eau : chaque passage ne lit que les lignes nouvelles."""

    def __init__(self, chemin):
        self.chemin = chemin
        self._zero()

    def _zero(self):
        self.position, self.vus = 0, set()
        self.neuf = self.relu = self.sortie = self.contexte = 0
        self.modele = self.effort = self.conseiller = ""
        self.fin = 0.0

    def lire(self):
        try:
            if os.path.getsize(self.chemin) < self.position:
                self._zero()
            with open(self.chemin, "rb") as f:
                f.seek(self.position)
                for ligne in f:
                    if not ligne.endswith(b"\n"):  # ligne en cours d'écriture : au prochain passage
                        break
                    self.position += len(ligne)
                    self._ligne(ligne)
        except OSError:
            pass  # journal disparu ou verrouillé : on garde le dernier compte

    def _ligne(self, ligne):
        try:
            d = json.loads(ligne.decode("utf-8", "replace"))
        except ValueError:
            return
        if not isinstance(d, dict):
            return
        self.fin = max(self.fin, instant(d.get("timestamp")))
        m = d.get("message")
        if d.get("type") != "assistant" or not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
            return
        # un message occupe une ligne par bloc, avec le même usage : une seule fois
        if m.get("model") == "<synthetic>" or m.get("id") in self.vus:
            return
        self.vus.add(m.get("id"))
        self.modele = m.get("model") or self.modele
        self.effort = d.get("effort") or self.effort
        self.conseiller = d.get("advisorModel") or ""
        self._jetons(m["usage"])

    def _jetons(self, usage):
        iterations = usage.get("iterations")
        passages = [p for p in iterations if isinstance(p, dict)] if isinstance(iterations, list) else []
        # le total de tête ne contient pas le conseiller : on l'ajoute
        for p in [usage] + [p for p in passages if p.get("type") == "advisor_message"]:
            self.neuf += _n(p, "input_tokens") + _n(p, "cache_creation_input_tokens")
            self.relu += _n(p, "cache_read_input_tokens")
            self.sortie += _n(p, "output_tokens")
        dernier = next((p for p in reversed(passages) if p.get("type") == "message"), usage)
        self.contexte = sum(_n(dernier, k) for k in
                            ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def court(n):
    if n < 1000:
        return str(n)
    valeur, unite = (n / 1000, "k") if n < 999_500 else (n / 1_000_000, "M")
    texte = "%.1f" % valeur if valeur < 100 else "%.0f" % valeur
    return "%s %s" % (texte.removesuffix(".0").replace(".", ","), unite)


def joli_modele(ident):
    nu = re.sub(r"\[.*?\]|-\d{8}$", "", str(ident or "")).removeprefix("claude-")
    nom, _, version = nu.partition("-")
    return ("%s %s" % (nom.capitalize(), version.replace("-", "."))).strip()


def il_y_a(secondes):
    for borne, diviseur, unite in ((3600, 60, "min"), (86400, 3600, "h"), (float("inf"), 86400, "j")):
        if secondes < 60:
            break
        if secondes < borne:
            return "il y a %d %s" % (secondes // diviseur, unite)
    return "à l'instant"


def _texte_agents(agents):
    if not agents:
        return ""
    total = "%d agent%s" % (len(agents), "s" if len(agents) > 1 else "")
    actifs = ["%s (%s)" % (nom, joli_modele(c.modele)) for nom, c, en_cours in agents if en_cours]
    if not actifs:
        return total + " lancé" + ("s" if len(agents) > 1 else "")
    return "%s, %d en cours : %s" % (total, len(actifs), ", ".join(actifs[:3]))


class Tableau:
    def __init__(self, configs, vivant=processus_vivant):
        self.configs, self.vivant, self.compteurs = configs, vivant, {}

    def _compteur(self, chemin):
        compteur = self.compteurs.setdefault(chemin, Compteur(chemin))
        compteur.lire()
        return compteur

    def _ouvertes(self):
        """Au plus MAX_SESSIONS sessions vivantes : les fiches mortes ne prennent pas de place."""
        vivantes = []
        for config in self.configs:
            motif = os.path.join(glob.escape(config), "sessions", "*.json")
            for fiche in glob.glob(motif)[:MAX_FICHES]:
                d = _lire(fiche)
                if isinstance(d.get("pid"), int) and self.vivant(d["pid"], d.get("procStart")):
                    vivantes.append((config, d))
        return vivantes[:MAX_SESSIONS]

    def _journal(self, config, session):
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", str(session)):
            return None
        trouves = glob.glob(os.path.join(glob.escape(config), "projects", "*", session + ".jsonl"))
        return max(trouves, key=_date) if trouves else None

    def _agents(self, journal, maintenant):
        """([(type, compteur, en cours)], tout lu) : en cours = ni fini ni arrêté, et journal écrit récemment."""
        motif = os.path.join(glob.escape(journal[:-len(".jsonl")]), "subagents", "**", "agent-*.jsonl")
        agents = []
        chemins = sorted(glob.glob(motif, recursive=True), key=_date, reverse=True)
        for chemin in chemins[:MAX_AGENTS]:
            meta = _lire(chemin[:-len(".jsonl")] + ".meta.json")
            compteur = self._compteur(chemin)
            compteur.modele = compteur.modele or meta.get("model") or ""
            fini = meta.get("finished") or meta.get("stoppedByUser")
            en_cours = not fini and maintenant - _date(chemin) < AGENT_RECENT
            agents.append((meta.get("agentType") or "agent", compteur, en_cours))
        return agents, len(chemins) <= MAX_AGENTS

    def _ligne(self, config, d, maintenant):
        dossier = os.path.basename(str(d.get("cwd") or "").replace("\\", "/").rstrip("/"))
        derive = d.get("nameSource") == "derived"
        titre = (dossier if derive else d.get("name")) or d.get("name") or "session"
        journal = self._journal(config, d.get("sessionId"))
        main = self._compteur(journal) if journal else Compteur("")
        agents, complet = self._agents(journal, maintenant) if journal else ([], True)
        tous = [main] + [c for _, c, _ in agents]
        neuf, relu, sortie = (sum(getattr(c, k) for c in tous) for k in ("neuf", "relu", "sortie"))
        statut = d.get("statusUpdatedAt")
        activite = max([c.fin for c in tous] + [statut / 1000 if isinstance(statut, (int, float)) else 0])
        etat = ETATS.get(d.get("status"), str(d.get("status") or "état inconnu"))
        autre = os.path.basename(config)
        sous = [d.get("name") if derive else dossier, "" if autre == ".claude" else autre,
                etat, il_y_a(maintenant - activite) if activite else ""]
        total = neuf + relu + sortie
        return {
            "titre": str(titre), "sous": "  ·  ".join(str(s) for s in sous if s),
            "remote": bool(d.get("bridgeSessionId")), "travaille": d.get("status") == "busy",
            "modele": joli_modele(main.modele) or "pas encore de réponse", "effort": main.effort,
            "conseiller": "conseiller " + joli_modele(main.conseiller) if main.conseiller else "",
            "jetons": ("" if complet else "≥ ") + court(total) if total else "—",
            "detail": "%s écrits · %s neufs · %s relus" % (court(sortie), court(neuf), court(relu)) if total else "",
            "contexte": "contexte " + court(main.contexte) if main.contexte else "",
            "agents": _texte_agents(agents), "total": total, "activite": activite,
        }

    def releve(self, maintenant=None):
        maintenant = time.time() if maintenant is None else maintenant
        lignes = [self._ligne(config, d, maintenant) for config, d in self._ouvertes()]
        lignes.sort(key=lambda l: (not l["travaille"], -l["activite"]))
        resume = "%d session%s ouverte%s  ·  %d au travail  ·  %s jetons" % (
            len(lignes), "s" * (len(lignes) > 1), "s" * (len(lignes) > 1),
            sum(l["travaille"] for l in lignes), court(sum(l["total"] for l in lignes)))
        return {"lignes": lignes, "resume": resume,
                "heure": time.strftime("%H:%M:%S", time.localtime(maintenant))}


def ouvrir(env=None, systeme=None, lancer=subprocess.Popen):
    """(True, '') si la fenêtre est lancée, sinon (False, raison)."""
    env = dict(os.environ if env is None else env)
    if (systeme or os.name) != "nt":
        return False, "hors Windows"
    return carte.lancer_ps1(SCRIPT, env, lancer)


def flux(secondes, releve=None, ecrire=None):
    releve = releve or Tableau(dossiers_config()).releve
    ecrire = ecrire or (lambda texte: print(texte, flush=True))
    while True:  # s'arrête quand la fenêtre ferme le tuyau
        try:
            donnees = releve()
        except Exception as e:  # un relevé raté ne fige pas la fenêtre : il est affiché, le suivant repart
            donnees = {"erreur": "relevé raté : %s" % e}
        try:
            ecrire(json.dumps(donnees))
            time.sleep(secondes)
        except (OSError, KeyboardInterrupt):
            return 0


def main(args):
    if args[:1] == ["--flux"]:
        return flux(max(1.0, float(args[1])) if len(args) > 1 else 4.0)
    if args[:1] == ["--json"]:
        print(json.dumps(Tableau(dossiers_config()).releve(), indent=1))
        return 0
    ok, raison = ouvrir()
    print("Tableau de bord ouvert." if ok else "Tableau de bord non ouvert : " + raison)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
