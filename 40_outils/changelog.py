#!/usr/bin/env python3
"""Assemble les fragments changelog.d/*.md dans CHANGELOG.md : python 40_outils/changelog.py [VERSION] [--depot DOSSIER]."""
import datetime
import re
import sys
from pathlib import Path


def assembler(racine: Path, version: str = "") -> int:
    fragments = sorted((racine / "changelog.d").glob("*.md"))
    if not fragments:
        return 0
    journal = racine / "CHANGELOG.md"
    texte = journal.read_text(encoding="utf-8")
    titre = "## Non publié"
    debut = texte.index(titre) + len(titre)
    corps = "".join(f.read_text(encoding="utf-8").strip() + "\n" for f in fragments)
    entete = f"\n\n## {version} ({datetime.date.today():%Y-%m-%d})" if version else ""
    journal.write_text(texte[:debut] + entete + "\n\n" + corps + texte[debut:].lstrip("\n"), encoding="utf-8")
    for f in fragments:
        f.unlink()
    return len(fragments)


def fragment(racine: Path, branche: str, titre: str) -> Path:
    """Écrit le fragment d'une PR (une ligne : son titre) sous changelog.d/, nommé d'après la branche."""
    nom = re.sub(r"[^a-z0-9]+", "-", branche.lower().removeprefix("claude/")).strip("-") or "pr"
    dossier = racine / "changelog.d"
    dossier.mkdir(exist_ok=True)
    chemin = dossier / f"{nom}.md"
    chemin.write_text(f"- {titre}\n", encoding="utf-8")
    return chemin


if __name__ == "__main__":
    args = sys.argv[1:]
    depot = Path(args.pop(args.index("--depot") + 1)) if "--depot" in args and args.index("--depot") + 1 < len(args) else Path(__file__).resolve().parents[1]
    if "--depot" in args:
        args.remove("--depot")
    print(assembler(depot, *args[:1]), "fragment(s) assemblé(s)")
