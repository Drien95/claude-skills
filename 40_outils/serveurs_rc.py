"""Serveurs Remote Control en terminal pour les dossiers de travail d'Adrien (Windows).

    python 40_outils/serveurs_rc.py installer [--dossiers D1 D2 ...] [--capacite N] [--maintenant]
    python 40_outils/serveurs_rc.py desinstaller
    python 40_outils/serveurs_rc.py etat
    python 40_outils/serveurs_rc.py lancer DOSSIER [--capacite N]     (appelé par le raccourci, pas à la main)

Pourquoi : une session lancée depuis l'app de bureau démarre vers 90 000 jetons, une session servie par
`claude remote-control` (terminal) vers 58 000 avec le même profil (mesures du 08/12/2026). Chaque dossier
a son serveur : les fils du projet le voient comme un dossier servi et y lancent leurs sessions.

installer : écrit un petit .cmd par dossier dans le dossier Démarrage de Windows (ouverture de session) ;
    --maintenant les démarre aussi tout de suite. Rien d'autre n'est modifié.
lancer : lance `claude remote-control --spawn same-dir --no-create-session-in-dir` dans le dossier et le
    relance s'il s'arrête (attente 5 s, doublée à chaque échec rapide jusqu'à 5 min, remise à 5 s après 2 min de marche).
    Un seul serveur par dossier (fichier verrou). Arrêt voulu : créer le fichier « stop » du dossier de
    journaux (voir `etat`) puis arrêter le serveur en cours (Ctrl+C), ou fermer la fenêtre.
Au tout premier lancement, `claude remote-control` demande « Enable Remote Control? (y/n) » : déjà accepté
une fois sur ce PC, il ne redemande pas ; sinon répondre y dans la fenêtre.
Python 3.8+, bibliothèque standard.
"""
import argparse
import ntpath
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROJETS = Path(os.environ.get("SS_PROJETS") or Path(__file__).resolve().parents[2])
DOSSIERS_DEFAUT = [str(PROJETS / nom) for nom in ("RECHERCHE_GMOD", "SaintSeiya_GMod")]
CAPACITE_DEFAUT = 6
ATTENTE_MIN, ATTENTE_MAX, MARCHE_OK = 5, 300, 120
PREFIXE = "claude-rc-"


def nom(dossier):
    return Path(str(dossier).replace("\\", "/")).name


def dossier_demarrage():
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def dossier_journaux():
    # Hors AppData : le Python du Microsoft Store y redirige ses écritures (constat du 08/12/2026).
    return Path.home() / ".claude-rc"


def trouver_claude(which=shutil.which, existe=os.path.isfile):
    """claude.exe si possible : lancé via claude.cmd, Ctrl+C reste bloqué sur « Terminer le programme de commandes ? »."""
    exe = which("claude.exe")
    if exe:
        return exe
    cmd = which("claude.cmd") or which("claude")
    if not cmd:
        return "claude"
    natif = ntpath.join(ntpath.dirname(cmd), "node_modules", "@anthropic-ai", "claude-code", "bin", "claude.exe")
    return natif if existe(natif) else cmd


class FsLocal:
    """Dossier Démarrage lu et écrit directement (Linux, tests)."""

    def ecrire(self, fichier, texte):
        Path(fichier).parent.mkdir(parents=True, exist_ok=True)
        Path(fichier).write_text(texte, encoding="ascii", errors="replace", newline="")

    def lister(self, dossier):
        d = Path(dossier)
        return sorted(f.name for f in d.glob(PREFIXE + "*.cmd")) if d.is_dir() else []

    def supprimer(self, fichier):
        Path(fichier).unlink()


class FsPowerShell:
    """Le Python du Microsoft Store redirige les écritures sous AppData vers son paquet : le dossier Démarrage
    réel ne verrait jamais le .cmd. Un processus PowerShell, lui, écrit au vrai emplacement."""

    def _ps(self, script, entree=None, **env):
        e = dict(os.environ, **env)
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], input=entree,
                           capture_output=True, text=True, env=e)
        return r.stdout

    def ecrire(self, fichier, texte):
        self._ps("$d=Split-Path $env:RC_F; New-Item -ItemType Directory -Force $d | Out-Null; "
                 "[IO.File]::WriteAllText($env:RC_F, [Console]::In.ReadToEnd(), [Text.Encoding]::ASCII)",
                 entree=texte.replace("\r\n", "\n"), RC_F=str(fichier))  # text=True remet \r\n sous Windows

    def lister(self, dossier):
        out = self._ps("Get-ChildItem -LiteralPath $env:RC_D -Filter '%s*.cmd' -ErrorAction SilentlyContinue "
                       "| ForEach-Object { $_.Name }" % PREFIXE, RC_D=str(dossier))
        return sorted(x.strip() for x in out.splitlines() if x.strip())

    def supprimer(self, fichier):
        self._ps("Remove-Item -LiteralPath $env:RC_F -Force", RC_F=str(fichier))


def fs_defaut():
    return FsPowerShell() if os.name == "nt" else FsLocal()


def commande(dossier, capacite, claude=None):
    return [claude or trouver_claude(), "remote-control", "--spawn", "same-dir", "--no-create-session-in-dir",
            "--capacity", str(capacite), "--name", nom(dossier)]


def contenu_cmd(dossier, capacite, python=None, script=None):
    python = python or sys.executable
    script = script or str(Path(__file__).resolve())
    return ('@echo off\r\n'
            'rem Cree par tools\\serveurs_rc.py : serveur Remote Control terminal de %s\r\n'
            'start "Claude RC %s" /min "%s" "%s" lancer "%s" --capacite %d\r\n'
            % (nom(dossier), nom(dossier), python, script, dossier, capacite))


def installer(dossiers, capacite, maintenant=False, demarrage=None, demarrer=None, fs=None):
    fs = fs or fs_defaut()
    demarrage = Path(demarrage or dossier_demarrage())
    lignes = []
    for d in dossiers:
        if not Path(d).is_dir():
            lignes.append("%s : dossier absent, ignoré" % d)
            continue
        f = demarrage / ("%s%s.cmd" % (PREFIXE, nom(d)))
        fs.ecrire(f, contenu_cmd(d, capacite))
        ok = PREFIXE + nom(d) + ".cmd" in fs.lister(demarrage)
        lignes.append("%s : %s%s" % (nom(d), f, "" if ok else "  ATTENTION : le fichier n'apparaît pas dans le dossier Démarrage"))
        if maintenant and ok:
            (demarrer or _demarrer)(f)
    return lignes


def _demarrer(fichier):
    subprocess.Popen(["cmd", "/c", str(fichier)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def desinstaller(demarrage=None, fs=None):
    fs = fs or fs_defaut()
    demarrage = Path(demarrage or dossier_demarrage())
    faits = []
    for n in fs.lister(demarrage):
        fs.supprimer(demarrage / n)
        faits.append(n)
    return faits


def pid_vivant(pid):
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/FI", "IMAGENAME eq python*", "/NH"],
                           capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def prendre_verrou(fichier, vivant=pid_vivant):
    """Un seul serveur par dossier. Rend True si le verrou est pris."""
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    if fichier.exists():
        try:
            if vivant(int(fichier.read_text(encoding="utf-8").strip())):
                return False
        except (ValueError, OSError):
            pass
    fichier.write_text(str(os.getpid()), encoding="utf-8")
    return True


def boucle(dossier, capacite, journaux=None, run=subprocess.call, dormir=time.sleep, horloge=time.monotonic,
           vivant=pid_vivant, tours=None, pas=5, claude=None):
    """Lance le serveur et le relance à chaque arrêt. `tours` limite les relances (tests)."""
    journaux = Path(journaux or dossier_journaux())
    n = nom(dossier)
    if not prendre_verrou(journaux / (n + ".pid"), vivant):
        print("Un serveur tourne déjà pour %s." % n)
        return 0
    arret = journaux / (n + ".stop")
    log = journaux / (n + ".log")
    if arret.exists():
        arret.unlink()  # un « stop » d'une session précédente ne doit pas empêcher le démarrage
    cmd = commande(dossier, capacite, claude)
    echecs = fait = 0
    while True:
        if arret.exists():
            _ecrire(log, "arrêt demandé (%s)" % arret.name)
            return 0
        debut = horloge()
        _ecrire(log, "démarrage : %s" % " ".join(cmd))
        try:
            code = run(cmd, cwd=str(dossier))
        except OSError as e:
            code = "erreur : %s" % e
        marche = horloge() - debut
        _ecrire(log, "arrêté après %d s, code %s" % (marche, code))
        echecs = 0 if marche >= MARCHE_OK else echecs + 1
        attente = ATTENTE_MIN if not echecs else min(ATTENTE_MIN * 2 ** (echecs - 1), ATTENTE_MAX)
        fait += 1
        if tours is not None and fait >= tours:
            return 0
        reste = attente
        while reste > 0 and not arret.exists():   # le stop est vu au plus ~5 s après, pas au bout de l'attente
            dormir(min(pas, reste))
            reste -= pas


def _ecrire(log, texte):
    try:
        with open(log, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), texte))
    except OSError:
        pass


def etat(demarrage=None, journaux=None, vivant=pid_vivant, fs=None):
    fs = fs or fs_defaut()
    demarrage = Path(demarrage or dossier_demarrage())
    journaux = Path(journaux or dossier_journaux())
    lignes = []
    for f in fs.lister(demarrage):
        n = f[len(PREFIXE):-len(".cmd")]
        marche = False
        try:
            marche = vivant(int((journaux / (n + ".pid")).read_text(encoding="utf-8").strip()))
        except (ValueError, OSError):
            pass
        try:
            dernier = (journaux / (n + ".log")).read_text(encoding="utf-8").strip().splitlines()[-1]
        except (OSError, IndexError):
            dernier = "pas de journal"
        lignes.append("%s : démarrage auto installé ; lanceur %s ; dernière ligne du journal : %s ; "
                      "arrêt : créer %s" % (n, "EN MARCHE" if marche else "arrêté", dernier, journaux / (n + ".stop")))
    return lignes or ["Aucun démarrage automatique installé."]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("installer")
    i.add_argument("--dossiers", nargs="+", default=DOSSIERS_DEFAUT)
    i.add_argument("--capacite", type=int, default=CAPACITE_DEFAUT)
    i.add_argument("--maintenant", action="store_true")
    sp.add_parser("desinstaller")
    sp.add_parser("etat")
    la = sp.add_parser("lancer")
    la.add_argument("dossier")
    la.add_argument("--capacite", type=int, default=CAPACITE_DEFAUT)
    a = p.parse_args(argv)
    if a.cmd == "installer":
        print("\n".join(installer(a.dossiers, a.capacite, a.maintenant)))
    elif a.cmd == "desinstaller":
        print("Retiré : %s" % (", ".join(desinstaller()) or "rien"))
    elif a.cmd == "etat":
        print("\n".join(etat()))
    else:
        return boucle(a.dossier, a.capacite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
