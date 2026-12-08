"""Installe ou retire la ligne d'état de l'aiguilleur dans les configs Claude Code.

  python installer.py            installe dans ~/.claude et ~/.claude-gmod (s'il existe)
  python installer.py retirer    remet la ligne d'avant
  python installer.py --config <dossier> [...]

La ligne d'avant (builds-evo) est notée dans ~/.aiguilleur/lignes.json et reste affichée en 1re ligne.
Une ligne d'état est un réglage utilisateur : un plugin ne peut pas la poser lui-même.
"""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
import aiguilleur_lib as A  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def configs(args):
    if "--config" in args:
        return [a for a in args[args.index("--config") + 1:] if not a.startswith("-")]
    maison = os.path.expanduser("~")
    return [d for d in (os.path.join(maison, ".claude"), os.path.join(maison, ".claude-gmod")) if os.path.isdir(d)]


def commande():
    py = "python" if os.name == "nt" else (sys.executable or "python3")
    return '%s "%s"' % (py, os.path.join(ICI, "ligne.py").replace("\\", "/"))


def main(args):
    chemin = os.path.join(A.dossier_etat(), "lignes.json")
    prec = A.lire_json(chemin, {}) or {}
    retirer = bool(args) and args[0] == "retirer"
    for base in configs(args):
        f = os.path.join(base, "settings.json")
        r = A.lire_json(f, {}) or {}
        k = os.path.normcase(os.path.normpath(base))
        actuelle = r.get("statusLine")
        if retirer:
            if k in prec:
                ancienne = prec.pop(k).get("ancienne")
                if ancienne:
                    r["statusLine"] = ancienne
                else:
                    r.pop("statusLine", None)
                A.ecrire_json(f, r)
                print("Retirée de %s" % base)
            continue
        if actuelle and "aiguilleur" in str(actuelle.get("command", "")):
            print("Déjà installée dans %s" % base)
            continue
        prec[k] = {"ancienne": actuelle, "command": (actuelle or {}).get("command")}
        r["statusLine"] = {"type": "command", "command": commande(), "refreshInterval": 30}
        A.ecrire_json(f, r)
        print("Installée dans %s%s" % (base, " (ancienne gardée en 1re ligne)" if actuelle else ""))
    A.ecrire_json(chemin, prec)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
