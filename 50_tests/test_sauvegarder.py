"""Sauvegarde : le non poussé et le non commité arrivent à destination, le reste est ignoré."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "40_outils" / "sauvegarder.py"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


class Sauvegarde(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        racine = Path(self.tmp.name)
        self.source, self.dest = racine / "src", racine / "dest"
        self.depot = self.source / "claude-skills"
        git("init", "-q", str(self.depot))
        (self.depot / "a.txt").write_text("commité", encoding="utf-8")
        git("-C", str(self.depot), "add", "a.txt")
        git("-C", str(self.depot), "-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-qm", "a")
        (self.depot / "a.txt").write_text("mis de côté", encoding="utf-8")
        git("-C", str(self.depot), "-c", "user.name=t", "-c", "user.email=t@localhost", "stash", "-q")
        self.remise = git("-C", str(self.depot), "rev-parse", "refs/stash")
        (self.depot / "brouillon.py").write_text("non suivi", encoding="utf-8")
        (self.source / "atelier_tete").mkdir()
        (self.source / "atelier_tete" / "s.py").write_text("hors git", encoding="utf-8")
        (self.source / "autre_projet").mkdir()
        (self.source / "autre_projet" / "x.txt").write_text("privé", encoding="utf-8")
        env = dict(os.environ, SAUVEGARDE_SOURCE=str(self.source), SAUVEGARDE_DEST=str(self.dest),
                   SAUVEGARDE_CLAUDE=str(racine / "claude"))
        self.run_ = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True)

    def fichiers(self, depot):
        return git("--git-dir", str(self.dest / depot), "ls-tree", "-r", "--name-only", "HEAD").split()

    def test_historique_et_non_commite(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stdout)
        miroir = self.dest / "historique" / "claude-skills.git"
        self.assertIn("a", git("--git-dir", str(miroir), "log", "--all", "--format=%s").splitlines())
        self.assertEqual(git("--git-dir", str(miroir), "rev-parse", f"refs/sauvegarde/stash-{self.remise}"),
                         self.remise)
        self.assertIn("brouillon.py", self.fichiers("instantanes/claude-skills.git"))
        self.assertIn("s.py", self.fichiers("instantanes/atelier_tete.git"))
        self.assertEqual((self.dest / "copies" / "atelier_tete" / "s.py").read_text(encoding="utf-8"), "hors git")

    def test_hors_perimetre_et_sans_ecriture_a_la_source(self):
        self.assertEqual(list(self.dest.rglob("x.txt")), [])
        self.assertFalse((self.source / "atelier_tete" / ".git").exists())
        self.assertEqual(git("-C", str(self.depot), "status", "--porcelain"), "?? brouillon.py")


if __name__ == "__main__":
    unittest.main()
