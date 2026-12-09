#!/usr/bin/env python3
"""Fichiers dérivés du dépôt : la version d'un plugin s'écrit dans son plugin.json, le reste en découle.

  python outils/derives.py               régénère marketplace.json et la colonne « État » du README
  python outils/derives.py --verifier    échoue si l'un des deux est périmé (CI et tests)
  python outils/derives.py --installer   pose le hook pre-commit de ce clone (une fois)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
MARCHE = ".claude-plugin/marketplace.json"


def versions(racine: Path) -> dict:
    manifestes = sorted(racine.glob("plugins/*/.claude-plugin/plugin.json"))
    lus = (json.loads(f.read_text(encoding="utf-8")) for f in manifestes)
    return {m["name"]: m["version"] for m in lus}


def marche(texte: str, connues: dict) -> str:
    """Remplace la seule version de chaque plugin, sans reformater le fichier."""
    for nom, version in connues.items():
        motif = r'("name":\s*"%s",[^{}]*?"version":\s*")[^"]*(")' % re.escape(nom)
        texte = re.sub(motif, lambda m, v=version: m.group(1) + v + m.group(2), texte)
    return texte


def lisez_moi(texte: str, connues: dict) -> str:
    """Dernière colonne des lignes « | `plugin` | ... | version | » du tableau d'entrée."""
    for nom, version in connues.items():
        motif = r"(?m)^(\| `%s` \|.*\|) [^|\n]* \|$" % re.escape(nom)
        texte = re.sub(motif, lambda m, v=version: "%s %s |" % (m.group(1), v), texte, count=1)
    return texte


DERIVES = {MARCHE: marche, "README.md": lisez_moi}


def perimes(racine: Path = RACINE, ecrire: bool = False) -> list:
    connues, trouves = versions(racine), []
    for relatif, produire in DERIVES.items():
        fichier = racine / relatif
        ancien = fichier.read_bytes().decode("utf-8")
        neuf = produire(ancien.replace("\r\n", "\n"), connues)
        if neuf != ancien.replace("\r\n", "\n"):
            trouves.append(relatif)
            if ecrire:
                fichier.write_bytes(neuf.replace("\n", "\r\n" if "\r\n" in ancien else "\n").encode("utf-8"))
    return trouves


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if argv == ["--installer"]:
        return subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=RACINE, check=False).returncode
    if argv not in ([], ["--verifier"]):
        print(__doc__)
        return 2
    trouves = perimes(ecrire=not argv)
    if trouves:
        print(("périmés : " if argv else "régénérés : ") + ", ".join(trouves))
    return 1 if argv and trouves else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
