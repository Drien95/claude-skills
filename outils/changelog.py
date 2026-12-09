#!/usr/bin/env python3
"""Assemble les fragments changelog.d/*.md dans CHANGELOG.md : python outils/changelog.py [VERSION]."""
import datetime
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


if __name__ == "__main__":
    print(assembler(Path(__file__).resolve().parents[1], *sys.argv[1:2]), "fragment(s) assemblé(s)")
