import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "econome" / "hooks"))
import garde_repetition as garde  # noqa: E402


class TestRepetition(unittest.TestCase):
    def test_compte_les_fichiers_distincts_puis_se_tait(self):
        with tempfile.TemporaryDirectory() as tmp:
            noms = ["a", "a", "b", "c", "d", "e", "f"]
            self.assertEqual([garde.compter("s", n, tmp) for n in noms], [1, 0, 2, 3, 4, 5, 0])


if __name__ == "__main__":
    unittest.main()
