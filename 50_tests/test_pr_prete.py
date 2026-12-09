import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import changelog
import pr_prete


class PrEtJournal(unittest.TestCase):
    def test_verdict(self):
        ok = {"mergeable": "MERGEABLE", "statusCheckRollup": [{"name": "t", "conclusion": "SUCCESS"}]}
        self.assertEqual(pr_prete.verdict(ok), [])
        self.assertEqual(len(pr_prete.verdict({**ok, "mergeable": "CONFLICTING"})), 1)
        ko = {**ok, "statusCheckRollup": [{"name": "t", "conclusion": "FAILURE"}]}
        self.assertEqual(pr_prete.verdict(ko), ["t : FAILURE"])
        ko["statusCheckRollup"].append({"context": "ci-locale", "state": "SUCCESS"})
        self.assertEqual(pr_prete.verdict(ko), [])

    def test_assembler(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "CHANGELOG.md").write_text("# C\n\n## Non publié\n\n- ancien\n", encoding="utf-8")
            (racine / "changelog.d").mkdir()
            (racine / "changelog.d" / "a.md").write_text("- neuf\n", encoding="utf-8")
            self.assertEqual(changelog.assembler(racine), 1)
            self.assertIn("- neuf\n- ancien", (racine / "CHANGELOG.md").read_text(encoding="utf-8"))
            self.assertEqual(changelog.assembler(racine), 0)


if __name__ == "__main__":
    unittest.main()
