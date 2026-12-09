#!/usr/bin/env python3
"""Norme des messages de commit (skill econome:norme-git, G3 et G4) : `type(sujet): résumé`, 100 caractères au plus.

  python 40_outils/commit_msg.py FICHIER_MESSAGE     hook commit-msg : refuse le commit hors norme
  python 40_outils/commit_msg.py --plage BASE..HEAD  CI : contrôle les commits de la plage (fusions exclues)
Contourner une fois : git commit --no-verify. Les fusions (Merge ...), reverts automatiques et fixup! passent."""
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "aiguilleur" / "hooks"))
import norme_git  # noqa: E402  (une seule définition de la norme : celle de l'aiguilleur)

AUTOMATIQUES = norme_git.AUTOMATIQUES + ("fixup! ", "squash! ")


def defaut(sujet: str) -> str | None:
    """Raison du refus, None si le sujet respecte la norme."""
    if sujet.startswith(AUTOMATIQUES):
        return None
    if len(sujet) > norme_git.MAX_SUJET:
        return f"{len(sujet)} caractères (max {norme_git.MAX_SUJET})"
    if not norme_git.COMMIT.match(sujet):
        return "forme attendue `type(sujet): résumé`, type parmi " + ", ".join(norme_git.TYPES)
    return None


def sujet_du_fichier(fichier: Path) -> str:
    for ligne in fichier.read_text(encoding="utf-8", errors="replace").splitlines():
        if ligne.strip() and not ligne.startswith("#"):
            return ligne.rstrip()
    return ""


def controler_plage(plage: str, racine: Path = Path(".")) -> list[str]:
    r = subprocess.run(["git", "-C", str(racine), "log", "--no-merges", "--format=%h %s", plage],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if r.returncode:
        return [f"plage illisible : {plage}"]
    ecarts = []
    for ligne in r.stdout.splitlines():
        sha, _, sujet = ligne.partition(" ")
        raison = defaut(sujet)
        if raison:
            ecarts.append(f"{sha} « {sujet[:70]} » : {raison}")
    return ecarts


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) == 2 and argv[0] == "--plage":
        ecarts = controler_plage(argv[1])
    elif len(argv) == 1 and not argv[0].startswith("--"):
        sujet = sujet_du_fichier(Path(argv[0]))
        raison = defaut(sujet)
        ecarts = [f"« {sujet[:70]} » : {raison}"] if raison else []
    else:
        print(__doc__)
        return 2
    for e in ecarts:
        print("message de commit refusé : " + e, file=sys.stderr)
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
