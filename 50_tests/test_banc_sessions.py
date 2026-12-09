"""banc_sessions.py sur un journal fabriqué : départ, appel mesuré, compactage, refus sans session."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import banc_sessions  # noqa: E402


def reponse(heure, taille, contenu=()):
    return {"type": "assistant", "timestamp": heure, "effort": "medium",
            "message": {"model": "m", "usage": {"input_tokens": taille}, "content": list(contenu)}}


JOURNAL = [
    reponse("2026-12-09T01:00:00.000Z", 1000, [{"type": "tool_use", "id": "a", "name": "Bash",
                                                "input": {"command": "python tools/demarrer.py yeux"}}]),
    {"type": "user", "timestamp": "2026-12-09T01:00:02.000Z",
     "message": {"content": [{"type": "tool_result", "tool_use_id": "a", "content": "x" * 320}]}},
    reponse("2026-12-09T01:00:05.000Z", 1400),
    {"type": "system", "subtype": "compact_boundary", "timestamp": "2026-12-09T02:00:00.000Z",
     "compactMetadata": {"trigger": "auto", "preTokens": 9, "postTokens": 1, "durationMs": 1500}},
]


class BancSessions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.racine = Path(self.tmp.name)
        dossier = self.racine / banc_sessions.DOSSIERS[0]
        dossier.mkdir()
        texte = "\n".join(json.dumps(ligne) for ligne in JOURNAL) + "\nligne cassée\n"
        (dossier / "abcdefgh-1.jsonl").write_text(texte, encoding="utf-8")

    def lignes(self, nom):
        return (self.racine / "s" / nom).read_text(encoding="utf-8").splitlines()[1:]

    def test_mesures(self):
        code = banc_sessions.main([str(self.racine / "s"), "--projets", str(self.racine)])
        self.assertEqual(code, 0)
        self.assertEqual(self.lignes("sessions.tsv"),
                         ["2026-12-09T01:00:00\tRECHERCHE-GMOD\tabcdefgh\tm\tmedium\t1000\t1400\t2\t2400\t0"])
        self.assertEqual(self.lignes("appels.tsv"), ["2026-12-09T01:00:00\tabcdefgh\tdemarrer\tyeux\t2.0\t100\t400"])
        self.assertEqual(self.lignes("compactages.tsv"), ["2026-12-09T02:00:00\tabcdefgh\tauto\t9\t1\t1.5"])

    def test_refus_sans_session(self):
        code = banc_sessions.main([str(self.racine / "s"), "--projets", str(self.racine), "--depuis", "2027"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
