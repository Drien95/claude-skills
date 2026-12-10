import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import ci_locale

REGLE = {"dossier": "tests", "motif": "test_{nom}.py", "neutres": ["changelog.d/*"], "toujours": ["test_base.py"]}


def git(racine, *args):
    subprocess.run(["git", "-C", str(racine), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


class Selection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)
        (self.racine / "tests").mkdir()
        for nom in ("test_audit.py", "test_base.py"):
            (self.racine / "tests" / nom).write_text("", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_fichier_mappe_et_test_modifie(self):
        choix = ci_locale.selectionner(self.racine, REGLE, ["outils/audit.py", "changelog.d/x.md"])
        self.assertEqual(choix, ["tests/test_audit.py", "tests/test_base.py"])

    def test_inconnu_rejoue_tout(self):
        self.assertIsNone(ci_locale.selectionner(self.racine, REGLE, ["plugins/econome/hooks/a.py"]))
        self.assertIsNone(ci_locale.selectionner(self.racine, REGLE, ["README.md"]))
        self.assertIsNone(ci_locale.selectionner(self.racine, REGLE, None))

    def test_rien_a_tester(self):
        self.assertEqual(ci_locale.selectionner(self.racine, REGLE, ["changelog.d/x.md"]), ["tests/test_base.py"])

    def test_changelog(self):
        etape = {"si_modifie": "plugins/", "exige": ["CHANGELOG.md", "changelog.d/"]}
        self.assertFalse(ci_locale.verifier_changelog(etape, ["plugins/a/x.md"])[0])
        self.assertTrue(ci_locale.verifier_changelog(etape, ["plugins/a/x.md", "changelog.d/p.md"])[0])
        self.assertTrue(ci_locale.verifier_changelog(etape, ["outils/a.py"])[0])


class Repartition(unittest.TestCase):
    def test_lots_de_poids_proches_et_complets(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            tailles = {"a": 100, "b": 90, "c": 10, "d": 10, "e": 5}
            for nom, t in tailles.items():
                (racine / nom).write_text("x" * t, encoding="utf-8")
            lots = ci_locale.repartir(racine, list(tailles), 2)
            self.assertEqual(sorted(f for lot in lots for f in lot), sorted(tailles))
            poids = sorted(sum(tailles[f] for f in lot) for lot in lots)
            self.assertLessEqual(poids[1] - poids[0], 15)

    def test_plus_de_lots_que_de_fichiers(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a").write_text("x", encoding="utf-8")
            self.assertEqual(ci_locale.repartir(Path(d), ["a"], 4), [["a"]])


class Parcours(unittest.TestCase):
    def lancer(self, racine, *options):
        sortie = io.StringIO()
        with redirect_stdout(sortie):
            code = ci_locale.main([str(racine), *options])
        return code, sortie.getvalue()

    def depot(self, toml):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        racine = Path(tmp.name)
        git(racine, "init", "-q", "-b", "main")
        (racine / "ci.toml").write_text(toml, encoding="utf-8")
        git(racine, "add", ".")
        git(racine, "commit", "-q", "-m", "init")
        return racine

    def test_vert_puis_tampon_saute_la_poussee(self):
        racine = self.depot('[[etape]]\nnom = "ok"\ncmd = ["python", "-c", "pass"]\n')
        code, sortie = self.lancer(racine)
        self.assertEqual(code, 0)
        self.assertIn("CI locale : OK", sortie)
        code, sortie = self.lancer(racine, "--poussee")
        self.assertIn("déjà verte", sortie)

    def test_fragment_non_commite_ne_compte_pas(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = Path(tmp)
            git(racine, "init", "-q", "-b", "main")
            (racine / "ci.toml").write_text("", encoding="utf-8")
            git(racine, "add", "-A")
            git(racine, "commit", "-q", "-m", "chore: base")
            git(racine, "branch", "base")
            (racine / "a.py").write_text("", encoding="utf-8")
            git(racine, "add", "a.py")
            git(racine, "commit", "-q", "-m", "feat: a")
            (racine / "changelog.d").mkdir()
            (racine / "changelog.d" / "a.md").write_text("- a", encoding="utf-8")
            etape = {"verif": "changelog", "si_modifie": ["*"], "exige": ["changelog.d/"], "_base": "base"}
            changes = ci_locale.modifies(racine, "base")
            statut, note, _ = ci_locale.lancer(etape, racine, changes, False)
            self.assertEqual(statut, "ECHEC")
            self.assertIn("non commité", note)
            git(racine, "add", "-A")
            git(racine, "commit", "-q", "-m", "docs: fragment")
            self.assertEqual(ci_locale.lancer(etape, racine, changes, False)[0], "OK")

    def test_echec_montre_la_fin_de_la_sortie(self):
        racine = self.depot('[[etape]]\nnom = "ko"\ncmd = ["python", "-c", "print(\'pourquoi\'); raise SystemExit(3)"]\n')
        code, sortie = self.lancer(racine)
        self.assertEqual(code, 1)
        self.assertIn("ECHEC ko", sortie)
        self.assertIn("pourquoi", sortie)
        self.assertFalse((racine / ".git" / "ci_locale_ok").exists())

    def test_outil_absent_est_saute_pas_vert_en_silence(self):
        racine = self.depot('[[etape]]\nnom = "x"\ncmd = ["outil-qui-nexiste-pas-xyz"]\n')
        code, sortie = self.lancer(racine)
        self.assertEqual(code, 0)
        self.assertIn("SAUTE x", sortie)
        self.assertIn("SAUTÉ", sortie)

    def test_sans_ci_toml(self):
        with tempfile.TemporaryDirectory() as d:
            code, _ = self.lancer(Path(d))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
