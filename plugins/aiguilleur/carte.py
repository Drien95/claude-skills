"""Carte de démarrage sur le bureau Windows (demande d'Adrien, 08/12/2026) : lance carte.ps1 sans attendre."""
import json
import os
import subprocess
import sys

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carte.ps1")
SANS_FENETRE, HORS_JOB = 0x08000000, 0x01000000


def montrer(donnees, env=None, systeme=None, lancer=subprocess.Popen):
    """(True, '') si la carte est lancée, sinon (False, raison). Ne bloque pas le démarrage."""
    env = dict(os.environ if env is None else env)
    if not donnees:
        return False, "pas de bandeau"
    if (systeme or os.name) != "nt":
        return False, "hors Windows"
    if env.get("AIGUILLEUR_CARTE") == "0":
        return False, "coupée (AIGUILLEUR_CARTE=0)"
    if env.get("AIGUILLEUR_TEST"):
        return False, "test"
    env["AIGUILLEUR_CARTE_DONNEES"] = json.dumps(donnees)
    return lancer_ps1(SCRIPT, env, lancer)


def lancer_ps1(script, env, lancer=subprocess.Popen):
    """Lance une fenêtre PowerShell détachée : (True, '') ou (False, raison)."""
    env = dict(env, AIGUILLEUR_PYTHON=sys.executable)  # la carte ouvre le tableau de bord avec ce Python
    commande = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script]
    erreur = ""
    # hors du job de Claude Code si c'est permis, sinon dedans
    for drapeaux in (SANS_FENETRE | HORS_JOB, SANS_FENETRE):
        try:
            lancer(commande, env=env, creationflags=drapeaux, close_fds=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, ""
        except OSError as e:
            erreur = str(e)
    return False, erreur
