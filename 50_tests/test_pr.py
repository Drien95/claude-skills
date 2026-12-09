import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import pr


def git(racine, *args):
    subprocess.run(["git", "-C", str(racine), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


class Fonctions(unittest.TestCase):
    def test_depot(self):
        self.assertEqual(pr.depot("https://github.com/Drien95/claude-skills.git"), "Drien95/claude-skills")
        self.assertEqual(pr.depot("git@github.com:Drien95/castlevania-apprentissage"), "Drien95/castlevania-apprentissage")
        self.assertIsNone(pr.depot("/chemin/local"))

    def test_entete(self):
        self.assertEqual(pr.entete(None, "A", "u"), "")
        e = pr.entete("Drien95", "Adrien", "https://x")
        self.assertIn('"github_login":"Drien95"', e)
        self.assertIn("Requested by **Adrien** · [project thread](https://x)", e)

    def test_verdict(self):
        vert = {"name": "t", "status": "completed", "conclusion": "success"}
        self.assertEqual(pr.verdict([vert], [], "clean"), ("prete", []))
        self.assertEqual(pr.verdict([{**vert, "status": "in_progress"}], [], "clean")[0], "attente")
        self.assertEqual(pr.verdict([{**vert, "conclusion": "failure"}], [], "unstable"),
                         ("pas prete", ["t : failure"]))
        self.assertEqual(pr.verdict([vert], [{"context": "ci-locale", "state": "pending"}], "clean")[0], "attente")
        self.assertEqual(pr.verdict([vert], [], "behind"), ("pas prete", ["en retard sur main"]))


class Fusion(unittest.TestCase):
    def setUp(self):  # une CI n'a pas d'identité git : le commit de fusion de pr.py en a besoin
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)

    def monter(self, derives):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        git(base, "init", "-q", "--bare", "-b", "main", "origin.git")
        racine = base / "clone"
        subprocess.run(["git", "clone", "-q", str(base / "origin.git"), str(racine)], check=True, capture_output=True)
        git(racine, "checkout", "-q", "-b", "main")
        (racine / "ci.toml").write_text(
            '[fusion]\nderives = ["genere.txt"]\nregenerer = [["python", "-c", "open(\'genere.txt\',\'w\').write(\'regenere\')"]]\n',
            encoding="utf-8")
        (racine / "genere.txt").write_text("v0", encoding="utf-8")
        (racine / "source.txt").write_text("s0", encoding="utf-8")
        git(racine, "add", ".")
        git(racine, "commit", "-q", "-m", "init")
        git(racine, "push", "-q", "-u", "origin", "main")
        git(racine, "checkout", "-q", "-b", "travail")
        (racine / "genere.txt").write_text("v-travail", encoding="utf-8")
        (racine / derives).write_text("moi", encoding="utf-8")
        git(racine, "add", ".")
        git(racine, "commit", "-q", "-m", "travail")
        git(racine, "checkout", "-q", "main")
        (racine / "genere.txt").write_text("v-main", encoding="utf-8")
        (racine / derives).write_text("main", encoding="utf-8")
        git(racine, "add", ".")
        git(racine, "commit", "-q", "-m", "main avance")
        git(racine, "push", "-q", "origin", "main")
        git(racine, "checkout", "-q", "travail")
        return racine

    def test_conflit_sur_fichier_genere_regenere(self):
        racine = self.monter("genere.txt")
        ok, note = pr.fusionner(racine, "main")
        self.assertTrue(ok, note)
        self.assertEqual((racine / "genere.txt").read_text(encoding="utf-8"), "regenere")
        self.assertEqual(subprocess.run(["git", "-C", str(racine), "status", "--porcelain"], capture_output=True,
                                        text=True).stdout.strip(), "")

    def test_conflit_sur_une_source_arrete_sans_rien_deviner(self):
        racine = self.monter("source.txt")
        ok, note = pr.fusionner(racine, "main")
        self.assertFalse(ok)
        self.assertIn("source.txt", note)
        self.assertFalse((racine / ".git" / "MERGE_HEAD").exists())

    def test_deja_a_jour(self):
        racine = self.monter("genere.txt")
        self.assertTrue(pr.fusionner(racine, "main")[0])
        self.assertEqual(pr.fusionner(racine, "main"), (True, "à jour sur main"))


if __name__ == "__main__":
    unittest.main()
