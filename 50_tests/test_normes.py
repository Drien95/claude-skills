import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import audit
import changelog
import ci_locale
import commit_msg
import normaliser
import pr


def git(racine, *args):
    subprocess.run(["git", "-C", str(racine), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


class MessagesDeCommit(unittest.TestCase):
    def test_conformes(self):
        for sujet in ("feat(ci): CI locale", "fix(audit)!: casse", "Merge pull request #1 from x/y", "fixup! feat(a): b"):
            self.assertIsNone(commit_msg.defaut(sujet), sujet)

    def test_refuses(self):
        self.assertIn("forme attendue", commit_msg.defaut("chore: sans sujet"))
        self.assertIn("forme attendue", commit_msg.defaut("Ajout de trucs"))
        self.assertIn("caractères", commit_msg.defaut("feat(a): " + "x" * 100))

    def test_hook_lit_la_premiere_ligne_utile(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "MSG"
            f.write_text("# commentaire\nfeat(a): ok\n\ncorps\n", encoding="utf-8")
            self.assertEqual(commit_msg.main([str(f)]), 0)
            f.write_text("n'importe quoi\n", encoding="utf-8")
            self.assertEqual(commit_msg.main([str(f)]), 1)

    def test_plage(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            git(racine, "init", "-q", "-b", "main")
            (racine / "a").write_text("1", encoding="utf-8")
            git(racine, "add", ".")
            git(racine, "commit", "-q", "-m", "feat(a): base")
            (racine / "a").write_text("2", encoding="utf-8")
            git(racine, "commit", "-qam", "n'importe quoi")
            ecarts = commit_msg.controler_plage("HEAD~1..HEAD", racine)
            self.assertEqual(len(ecarts), 1)
            self.assertIn("n'importe quoi", ecarts[0])
            self.assertEqual(commit_msg.controler_plage("HEAD~1..HEAD~1", racine), [])


class Changelog(unittest.TestCase):
    ETAPE = {"si_modifie": ["*"], "sauf": ["journal/*"], "exige": ["CHANGELOG.md", "changelog.d/"]}

    def test_tout_changement_exige_un_fragment_sauf_exceptions(self):
        self.assertFalse(ci_locale.verifier_changelog(self.ETAPE, ["tools/a.py"])[0])
        self.assertTrue(ci_locale.verifier_changelog(self.ETAPE, ["tools/a.py", "changelog.d/x.md"])[0])
        self.assertTrue(ci_locale.verifier_changelog(self.ETAPE, ["journal/x.md"])[0])
        self.assertTrue(ci_locale.verifier_changelog(self.ETAPE, ["changelog.d/seul.md"])[0])
        self.assertTrue(ci_locale.verifier_changelog(self.ETAPE, [])[0])

    def test_fragment_nomme_d_apres_la_branche(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = changelog.fragment(Path(d), "claude/Project-Thread_X", "feat(a): titre")
            self.assertEqual(chemin.name, "project-thread-x.md")
            self.assertEqual(chemin.read_text(encoding="utf-8"), "- feat(a): titre\n")

    def test_pr_ajoute_le_fragment_manquant(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            git(racine, "init", "-q", "-b", "main")
            (racine / "ci.toml").write_text(
                '[[etape]]\nnom = "changelog"\nverif = "changelog"\nsi_modifie = ["*"]\nexige = ["changelog.d/"]\n', encoding="utf-8")
            (racine / "changelog.d").mkdir()
            (racine / "changelog.d" / ".gitkeep").write_text("", encoding="utf-8")
            git(racine, "add", ".")
            git(racine, "commit", "-q", "-m", "feat(a): base")
            git(racine, "update-ref", "refs/remotes/origin/main", "HEAD")
            git(racine, "checkout", "-q", "-b", "feat/x")
            (racine / "code.py").write_text("x", encoding="utf-8")
            self.assertEqual(pr.fragment_manquant(racine, "main", "feat/x", "feat(a): ajout"), "changelog.d/feat-x.md")
            self.assertIsNone(pr.fragment_manquant(racine, "main", "feat/x", "feat(a): ajout"))


class AvisAudit(unittest.TestCase):
    def test_json_gros_et_format_hors_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "20_donnees").mkdir()
            (racine / "20_donnees" / "gros.json").write_text("[" + "1," * 60000 + "1]", encoding="utf-8")
            (racine / "20_donnees" / "script.py").write_text("x", encoding="utf-8")
            (racine / "tools").mkdir()
            (racine / "tools" / "x.ps1").write_text("x", encoding="utf-8")
            liste = ["20_donnees/gros.json", "20_donnees/script.py", "tools/x.ps1"]
            genres = [g for g, _ in audit.avis_formats(liste, racine, {})]
            self.assertEqual(sorted(genres), ["format", "json gros"])
            self.assertEqual(audit.avis_formats(liste, racine, {"brut": [{"fichiers": ["20_donnees/*"]}]}), [])

    def test_formats_lus_dans_le_gabarit(self):
        formats = normaliser.formats_par_dossier()
        self.assertIn(".tsv", formats["20_donnees"])
        self.assertNotIn("tools", formats)  # nom imposé : non contrôlé
        self.assertIsNone(formats["90_archive"])


class Numerotation(unittest.TestCase):
    def test_anciens_noms_lus_dans_le_gabarit(self):
        anciens = normaliser.anciens_noms()
        self.assertEqual(anciens["tests"], "50_tests")
        self.assertEqual(anciens["docs"], "00_lire")
        self.assertNotIn("50_tests", anciens)
        self.assertIn(".py", normaliser.formats_par_dossier()["50_tests"])
        self.assertNotIn("tests", normaliser.formats_par_dossier())

    def test_avis_dossier_non_numerote_sauf_hors_ou_relais(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "tests").mkdir()
            (racine / "tests" / "a.py").write_text("x", encoding="utf-8")
            (racine / "tools").mkdir()
            (racine / "tools" / "b.py").write_text('"""Relais gabarit : ce script est maintenant dans 40_outils/b.py."""\n', encoding="utf-8")
            liste = ["tests/a.py", "tools/b.py"]
            avis = audit.avis_numerotation(liste, racine, {})
            self.assertEqual([m.split("/")[0] for _, m in avis], ["tests"])
            self.assertEqual(audit.avis_numerotation(liste, racine, {"gabarit": {"hors": {"tests": "pourquoi"}}}), [])

    def test_workflow_qui_cite_un_ancien_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / ".github" / "workflows").mkdir(parents=True)
            (racine / ".github" / "workflows" / "a.yml").write_text(
                "run: |\n  cmake -S natif -B build\n  cp x natif_ok\n  mkdir -p tools/x\n  cp y tools/x/\n"
                "  # scripts/ancien en commentaire\n  bash scripts/ci/x.sh\n", encoding="utf-8")
            decl = {"gabarit": {}}
            trous = audit.trous_workflows([".github/workflows/a.yml"], racine, decl)
            self.assertEqual(sorted(m.split(" : ")[1] for _, m in trous),
                             ["ancien dossier « natif » (gabarit %s)" % normaliser.lire_gabarit()[0],
                              "ancien dossier « scripts » (gabarit %s)" % normaliser.lire_gabarit()[0]])
            self.assertEqual(audit.trous_workflows([".github/workflows/a.yml"], racine, {}), [])

    def test_relais_laisses_aux_anciens_chemins(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "40_outils").mkdir()
            (racine / "40_outils" / "x.py").write_text("print('ok')\n", encoding="utf-8")
            (racine / "40_outils" / "y.md").write_text("y", encoding="utf-8")
            moves = {"tools/x.py": "40_outils/x.py", "tools/y.md": "40_outils/y.md"}
            crees = normaliser.ecrire_relais(racine, moves, ["tools/*.py"])
            self.assertEqual(crees, ["tools/x.py"])
            self.assertTrue(normaliser.est_relais(racine / "tools" / "x.py"))
            res = subprocess.run([sys.executable, str(racine / "tools" / "x.py")], capture_output=True, text=True, check=False)
            self.assertEqual(res.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
