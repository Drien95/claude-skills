"""Allège le Claude Code par défaut d'Adrien, de façon réversible (restaurer.py).

1. Photographie la config actuelle (plugins, serveurs MCP utilisateur) dans ~/.aiguilleur/etat-avant.json.
2. Installe le plugin aiguilleur (catalogue drien95) et les plugins des profils encore absents (econome), coupés par défaut.
3. Coupe au niveau utilisateur tous les plugins hors socle (les intégrés @builtin ne sont pas touchés).
4. Retire les serveurs MCP du niveau utilisateur ; ils restent dans le catalogue et sont reposés par projet.
5. Coupe les connecteurs claude.ai dans Claude Code (variable ENABLE_CLAUDEAI_MCP_SERVERS=false).
6. Pose les profils des dossiers connus.

Options : --simulation (montre sans rien changer), --garder-connecteurs, --force.
Aucune session Claude n'est lancée : aucun quota consommé.
"""
import datetime
import json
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
    if SIMU:
        return
    r = A.claude(*args)
    if r.returncode != 0:
        print("   ÉCHEC : %s" % (r.stderr or r.stdout).strip()[:300])
    return r


def main():
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        print("CLAUDE_CONFIG_DIR est défini (%s) : ce script vise le Claude par défaut. Lance-le hors de cet environnement."
              % os.environ["CLAUDE_CONFIG_DIR"])
        return 1
    base = A.dossier_etat()
    chemin_avant = os.path.join(base, "etat-avant.json")
    if os.path.exists(chemin_avant) and "--force" not in sys.argv and not SIMU:
        print("Déjà allégé (photo du %s). Pour revenir en arrière : restaurer.cmd."
              % A.lire_json(chemin_avant, {}).get("date", "?"))
        return 1

    c = A.conf()
    r = A.claude("plugin", "list", "--json", verifier=True)
    plugins = json.loads(r.stdout)
    claude_json = A.lire_json(os.path.join(os.path.expanduser("~"), ".claude.json"), {})
    mcp_user = claude_json.get("mcpServers", {})
    connecteurs = "--garder-connecteurs" not in sys.argv

    avant = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "plugins": [{"id": p["id"], "scope": p.get("scope"), "enabled": p.get("enabled")} for p in plugins],
        "mcp_user": mcp_user,
        "connecteurs_coupes": connecteurs and os.name == "nt" and not os.environ.get("AIGUILLEUR_TEST"),
    }
    if not SIMU:
        A.ecrire_json(chemin_avant, avant)
        cat = A.catalogue_mcp()
        cat.update(mcp_user)
        A.ecrire_json(os.path.join(base, "catalogue_mcp.json"), cat)
        print("Photo de la config enregistrée : %s" % chemin_avant)

    ids = {p["id"] for p in plugins}
    faire("Mise à jour du catalogue drien95", "plugin", "marketplace", "update", "drien95")
    installes = []
    for ident in ["aiguilleur@drien95"] + list(c.get("a_installer", [])):
        if ident not in ids:
            faire("Installation de %s" % ident, "plugin", "install", ident, "--scope", "user")
            installes.append(ident)
            plugins.append({"id": ident, "scope": "user", "enabled": True})
    if not SIMU:
        avant["installes"] = installes
        A.ecrire_json(chemin_avant, avant)

    socle = set(c.get("socle", []))
    coupes = []
    for p in plugins:
        if p.get("scope") == "user" and p.get("enabled") and not p["id"].endswith("@builtin") and p["id"] not in socle:
            faire("Coupe %s" % p["id"], "plugin", "disable", p["id"], "--scope", "user")
            coupes.append(p["id"].split("@")[0])

    for nom in mcp_user:
        faire("Retire le serveur MCP %s du niveau utilisateur (gardé au catalogue)" % nom,
              "mcp", "remove", nom, "-s", "user")

    if connecteurs and os.name == "nt" and not os.environ.get("AIGUILLEUR_TEST"):
        print(("[simulation] " if SIMU else "") + "Coupe les connecteurs claude.ai dans Claude Code")
        if not SIMU:
            subprocess.run(["setx", "ENABLE_CLAUDEAI_MCP_SERVERS", "false"], capture_output=True)

    poses = []
    if not SIMU:
        etat = A.lire_etat()
        cat = A.catalogue_mcp()
        for nom, profils in c.get("dossiers", {}).items():
            for racine in c.get("racines", []):
                projet = os.path.join(racine, nom)
                if os.path.isdir(projet) and A.cle(projet) not in etat:
                    faits, manquants = A.appliquer_profils(projet, profils, etat, c, cat)
                    detail = ", ".join(faits) or "déjà en place"
                    if manquants:
                        detail += " ; pas posés : " + ", ".join(manquants)
                    poses.append((nom, "+".join(profils), detail))
        A.ecrire_etat(etat)

    print()
    print("| Élément | Résultat |")
    print("|---|---|")
    print("| Socle gardé partout | %s |" % ", ".join(sorted(x.split("@")[0] for x in socle)))
    print("| Plugins coupés par défaut | %d : %s |" % (len(coupes), ", ".join(coupes)))
    print("| Serveurs MCP passés au niveau projet | %s |" % (", ".join(mcp_user) or "aucun"))
    print("| Connecteurs claude.ai | %s |" % ("coupés dans Claude Code" if connecteurs and os.name == "nt" and not os.environ.get("AIGUILLEUR_TEST") else "inchangés"))
    print("| Projets profilés | %d |" % len(poses))
    for nom, prof, faits in poses:
        print("|   %s | %s : %s |" % (nom, prof, faits))
    print()
    print("Ferme et rouvre tes fenêtres Claude Code. Pour tout remettre : restaurer.cmd.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
