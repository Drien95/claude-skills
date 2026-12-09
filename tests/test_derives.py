"""Dérivés à jour : marketplace.json et README suivent les plugin.json."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))

import derives  # noqa: E402


class Derives(unittest.TestCase):
    def test_depot_a_jour(self):
        self.assertEqual(derives.perimes(), [], "lancer : python outils/derives.py")

    def test_perime_signale_puis_regenere(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = Path(tmp)
            (racine / "plugins/a/.claude-plugin").mkdir(parents=True)
            (racine / "plugins/a/.claude-plugin/plugin.json").write_text(
                json.dumps({"name": "a", "version": "1.2.0"}), encoding="utf-8")
            (racine / ".claude-plugin").mkdir()
            marche = '{"plugins": [\n {"name": "a",\n  "version": "1.0.0"}]}\n'
            (racine / derives.MARCHE).write_bytes(marche.encode())
            (racine / "README.md").write_bytes("| `a` | texte | 1.0.0 |\r\n| `b` | x | prévu |\r\n".encode())
            self.assertEqual(derives.perimes(racine), [derives.MARCHE, "README.md"])
            derives.perimes(racine, ecrire=True)
            self.assertEqual(derives.perimes(racine), [])
            lu = (racine / "README.md").read_bytes().decode()
            self.assertEqual(lu, "| `a` | texte | 1.2.0 |\r\n| `b` | x | prévu |\r\n")
            self.assertIn('"version": "1.2.0"', (racine / derives.MARCHE).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
