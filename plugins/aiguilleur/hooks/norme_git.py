"""Norme git d'Adrien (branches et commits), décrite par le skill econome:norme-git.

    python norme_git.py [dépôt]    contrôle la branche courante et ses commits absents d'origin/main
Sortie 0 si conforme, 1 sinon (un défaut par ligne).
"""
import re
import subprocess
import sys

TYPES = ("feat", "fix", "docs", "lecon", "lecons", "skill", "hook", "journal", "release", "chore", "refactor",
         "test", "perf", "ci", "build", "revert")
BRANCHE = re.compile(r"^(?:(?:%s)/[a-z0-9]+(?:[._-][a-z0-9]+)+|claude/[A-Za-z0-9._/-]+)$" % "|".join(TYPES))
COMMIT = re.compile(r"^(?:%s)\([a-z0-9._-]+\)!?: \S.*$" % "|".join(TYPES))
AUTOMATIQUES = ("Merge ", "Revert ")
MAX_SUJET = 100


def defauts(branche, sujets):
    """Liste des écarts à la norme (vide si conforme)."""
    trouves = []
    if not BRANCHE.match(branche):
        trouves.append("branche « %s » (attendu type/sujet-objet)" % branche)
    mauvais = [s for s in sujets
               if not s.startswith(AUTOMATIQUES) and (len(s) > MAX_SUJET or not COMMIT.match(s))]
    if mauvais:
        trouves.append("%d commit(s) hors forme type(sujet): résumé, dont « %s »" % (len(mauvais), mauvais[0][:60]))
    return trouves


def main(depot="."):
    def git(*args):
        return subprocess.run(["git", "-C", depot] + list(args), capture_output=True, encoding="utf-8",
                              errors="replace", timeout=20, check=True).stdout.strip()
    sujets = git("log", "--no-merges", "-n", "50", "--format=%s", "origin/main..HEAD").splitlines()
    ecarts = defauts(git("symbolic-ref", "--short", "HEAD"), sujets)
    print("\n".join(ecarts) or "conforme")
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
