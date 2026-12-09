import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import audit  # noqa: E402


class TestAudit(unittest.TestCase):
    def depot(self, tmp, fichiers):
        racine = Path(tmp)
        subprocess.run(["git", "init", "-q", tmp], check=True)
        for nom, texte in fichiers.items():
            (racine / nom).parent.mkdir(parents=True, exist_ok=True)
            (racine / nom).write_text(texte, encoding="utf-8")
        subprocess.run(["git", "-C", tmp, "add", "-A"], check=True)
        return audit.auditer(racine)

    def genres(self, resultat):
        return sorted(g for g, _ in resultat["trous"])

    def test_signale_invalide_lien_mort_chemin_et_branchement(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"CI": ""}):
            a = self.depot(tmp, {"a.json": "{", "b.md": "[x](absent.md)", "c.py": "P = 'C:/Project/x'",
                                 "d.tsv": "a\tb\n1\t2\t3\n"})
            self.assertEqual(self.genres(a), ["chemin en dur", "ci", "invalide", "invalide", "lien mort",
                                              "pre-commit", "pre-commit"])

    def test_clone_de_ci_sans_hook(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"CI": "true"}):
            a = self.depot(tmp, {"a.md": "x"})
            self.assertEqual(self.genres(a), ["ci", "pre-commit"])

    def test_derive_sans_automatisme_ni_verification(self):
        decl = '[[genere]]\nfichiers = ["x.tsv"]\npar = "g.py"\n[[manuel]]\netape = "e"\n'
        with tempfile.TemporaryDirectory() as tmp:
            genres = self.genres(self.depot(tmp, {"audit.toml": decl, "x.tsv": "a\n"}))
            self.assertEqual(genres.count("dérivé"), 2)
            self.assertIn("étape manuelle", genres)

    def test_nom_avec_espace_ou_accent(self):
        with tempfile.TemporaryDirectory() as tmp:
            decl = '[gabarit]\nversion = "1.0.0"\n'
            a = self.depot(tmp, {"audit.toml": decl, "a b.md": "x", "é.md": "x", "ok_1.md": "x"})
            self.assertEqual(self.genres(a).count("nom"), 2)

    def test_depot_complet_sans_trou(self):
        decl = ('ci = "ci.sh"\nclone_jetable = true\n[[genere]]\nfichiers = ["x.tsv"]\npar = "g.py"\n'
                'auto = "pre-commit"\nverifier = "git --version"\n'
                '[[manuel]]\netape = "fusion"\naccepte = "décision humaine"\n')
        with tempfile.TemporaryDirectory() as tmp:
            a = self.depot(tmp, {"audit.toml": decl, "x.tsv": "a\n", "ci.sh": "audit\n",
                                 ".githooks/pre-commit": "audit\n"})
            self.assertEqual(a["trous"], [])
            self.assertEqual(len(a["acceptees"]), 1)

    def test_dossier_sans_git_non_bloquant(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.json").write_text("{", encoding="utf-8")
            self.assertEqual(audit.main([tmp]), 0)


if __name__ == "__main__":
    unittest.main()
