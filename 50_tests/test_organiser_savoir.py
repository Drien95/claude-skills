"""Tests de l'outil de lecture économe (plugins/econome/skills/organiser-savoir/outils/lecture.py)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

CHEMIN = Path(__file__).resolve().parents[1] / "plugins" / "econome" / "skills" / "organiser-savoir" / "outils" / "lecture.py"
spec = importlib.util.spec_from_file_location("lecture", CHEMIN)
lecture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lecture)


class TestLecture(unittest.TestCase):
    def test_jetons_croissent_avec_le_texte(self):
        self.assertGreater(lecture.jetons("un deux trois quatre cinq six"), lecture.jetons("un deux"))
        self.assertEqual(lecture.jetons(""), 0)

    def test_tsv_est_plus_court_que_le_json_et_sans_perte_de_cles(self):
        d = {"seg": {f"a{i}": {"x": i, "y": [1, 2], "z": {"w": 0.5}} for i in range(30)}}
        tsv = lecture.en_tsv(d)
        lignes = tsv.splitlines()
        self.assertEqual(lignes[0], "## seg")
        self.assertEqual(lignes[1].split("\t"), ["id", "x", "y", "z.w"])
        self.assertEqual(len(lignes), 2 + 30)
        self.assertLess(lecture.jetons(tsv), lecture.jetons(json.dumps(d)))

    def test_quoi_derive_du_fichier(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "a.py").write_text('"""Mesure les tranches.\n\nDétail."""\nx = 1\n', encoding="utf-8")
            (t / "b.md").write_text("# Titre de la note\ntexte\n", encoding="utf-8")
            (t / "c.tsv").write_text("a\tb\n1\t2\n", encoding="utf-8")
            (t / "d.json").write_text('{"k1": 1, "k2": 2}', encoding="utf-8")
            self.assertEqual(lecture.quoi(t / "a.py"), "Mesure les tranches.")
            self.assertEqual(lecture.quoi(t / "b.md"), "Titre de la note")
            self.assertEqual(lecture.quoi(t / "c.tsv"), "colonnes : a, b")
            self.assertEqual(lecture.quoi(t / "d.json"), "clés : k1, k2")

    def test_fiche_hors_budget_ou_sans_entete_echoue(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "LECONS.md"
            f.write_text("---\nsujet: x\nversion: 1.0.0\nmaj: 2026-12-09\njetons_max: 2000\nportee: test\n---\n- R1 [OBS] un fait\n", encoding="utf-8")
            self.assertEqual(lecture.cmd_fiche(str(f)), 0)
            f.write_text("- R1 [OBS] sans en-tête\n", encoding="utf-8")
            self.assertEqual(lecture.cmd_fiche(str(f)), 1)
            f.write_text("---\nsujet: x\nversion: 1\nmaj: 1\njetons_max: 2000\nportee: t\n---\n" + "- R1 [OBS] mot suivant\n" * 400, encoding="utf-8")
            self.assertEqual(lecture.cmd_fiche(str(f)), 1)


if __name__ == "__main__":
    unittest.main()
