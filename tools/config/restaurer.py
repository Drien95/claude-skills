"""Remet la config Claude Code d'avant alleger.py, exactement.

Réactive les plugins coupés, remet les serveurs MCP au niveau utilisateur,
rétablit les connecteurs, retire de chaque projet ce que l'aiguilleur y a posé
(rien d'autre), puis désinstalle ce que l'allègement avait installé (aiguilleur, econome).
Option : --simulation.
"""
import os
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.join(DEPOT, "plugins", "aiguilleur"))
import aiguilleur_lib as A  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SIMU = "--simulation" in sys.argv


def faire(desc, *args):
    print(("[simulation] " if SIMU else "") + desc)
    if not SIMU:
        r = A.claude(*args)
        if r.returncode != 0:
            print("   ÉCHEC : %s" % (r.stderr or r.stdout).strip()[:300])


def main():
    base = A.dossier_etat()
    chemin_avant = os.path.join(base, "etat-avant.json")
    avant = A.lire_json(chemin_avant, None)
    if avant is None:
        print("Pas de photo de config (%s) : rien à restaurer." % chemin_avant)
        return 1

    for p in avant["plugins"]:
        if p.get("scope") == "user" and p.get("enabled") and not p["id"].endswith("@builtin"):
            faire("Réactive %s" % p["id"], "plugin", "enable", p["id"], "--scope", "user")

    actuels = A.lire_json(os.path.join(os.path.expanduser("~"), ".claude.json"), {}).get("mcpServers", {})
    for nom, d in avant.get("mcp_user", {}).items():
        if nom in actuels:
            continue
        args = A.args_mcp_add(nom, d, "user")
        faire("Remet le serveur MCP %s au niveau utilisateur" % nom, *args)

    if avant.get("connecteurs_coupes") and os.name == "nt" and not os.environ.get("AIGUILLEUR_TEST"):
        print(("[simulation] " if SIMU else "") + "Rétablit les connecteurs claude.ai")
        if not SIMU:
            subprocess.run(["reg", "delete", r"HKCU\Environment", "/v", "ENABLE_CLAUDEAI_MCP_SERVERS", "/f"],
                           capture_output=True)

    etat = A.lire_etat()
    for k in list(etat):
        projet = etat[k].get("chemin", k)
        print(("[simulation] " if SIMU else "") + "Retire les ajouts de l'aiguilleur dans %s" % projet)
        if not SIMU and os.path.isdir(projet):
            A.retirer_tout(projet, etat)
        elif not SIMU:
            etat.pop(k, None)
    if not SIMU:
        A.ecrire_etat(etat)

    for ident in avant.get("installes", []):
        faire("Désinstalle %s (ajouté par l'allègement)" % ident, "plugin", "uninstall", ident, "--scope", "user")
    if not SIMU:
        os.replace(chemin_avant, chemin_avant.replace(".json", "-restaure.json"))
    print("\nConfig d'avant remise. Ferme et rouvre tes fenêtres Claude Code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
