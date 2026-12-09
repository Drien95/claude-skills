"""Tests de tools/maj_plugins.py avec un faux lanceur (aucune commande réelle)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import maj_plugins as mp  # noqa: E402


class Faux:
    """Joue les réponses de git et de claude ; garde les appels."""

    def __init__(self, branche="main", merge=(0, "Fast-forward"), versions=None, apres=None):
        self.appels = []
        self.branche, self.merge = branche, merge
        self.v = versions if versions is not None else {"builds-evo@drien95": "0.3.8", "autre@ailleurs": "1.0"}
        self.apres = apres if apres is not None else {"builds-evo@drien95": "0.3.14", "autre@ailleurs": "1.0"}
        self.maj = False

    def __call__(self, cmd, env=None):
        self.appels.append((cmd, (env or {}).get("CLAUDE_CONFIG_DIR")))
        if cmd[0] == "git":
            return {"rev-parse": (0, self.branche), "fetch": (0, ""), "merge": self.merge}[cmd[3]]
        if cmd[1:3] == ["plugin", "list"]:
            v = self.apres if self.maj else self.v
            return 0, json.dumps([{"id": k, "version": x} for k, x in v.items()])
        if cmd[1:3] == ["plugin", "update"]:
            self.maj = True
        return 0, "ok"


class Depot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / ".git").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_avance_sur_main(self):
        f = Faux()
        self.assertIn("mis à jour", mp.maj_depot(self.d, f))
        self.assertEqual(f.appels[-1][0][3:], ["merge", "--ff-only", "origin/main"])

    def test_hors_main_laisse(self):
        f = Faux(branche="feat/x")
        self.assertIn("laissé tel quel", mp.maj_depot(self.d, f))
        self.assertEqual(len(f.appels), 1)

    def test_fusion_refusee(self):
        self.assertIn("sans fusion", mp.maj_depot(self.d, Faux(merge=(128, "fatal"))))

    def test_absent(self):
        self.assertIn("absent", mp.maj_depot(self.d / "rien", Faux()))


class Installations(unittest.TestCase):
    def test_met_a_jour_seulement_le_catalogue(self):
        f = Faux()
        lignes = mp.maj_installation("x", {}, "claude", "drien95", f)
        cmds = [c for c, _ in f.appels]
        self.assertIn(["claude", "plugin", "marketplace", "update", "drien95"], cmds)
        self.assertIn(["claude", "plugin", "update", "builds-evo@drien95"], cmds)
        self.assertNotIn(["claude", "plugin", "update", "autre@ailleurs"], cmds)
        self.assertTrue(any("0.3.8 -> 0.3.14" in l for l in lignes))

    def test_liste_en_echec(self):
        lignes = mp.maj_installation("x", {}, "claude", "drien95", lambda c, env=None: (1, "unknown command"))
        self.assertIn("claude update", lignes[-1])

    def test_seconde_installation_si_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(mp.installations({"USERPROFILE": d, "CLAUDE_CONFIG_DIR": "z"})), 1)
            (Path(d) / ".claude-gmod").mkdir()
            inst = mp.installations({"USERPROFILE": d, "CLAUDE_CONFIG_DIR": "z"})
            self.assertEqual(len(inst), 2)
            self.assertNotIn("CLAUDE_CONFIG_DIR", inst[0][1])
            self.assertTrue(inst[1][1]["CLAUDE_CONFIG_DIR"].endswith(".claude-gmod"))

    def test_main_sans_git(self):
        f = Faux()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()) as sortie:
            mp.main(["--sans-git"], run=f, environ={"USERPROFILE": d, "PATH": ""})
        self.assertFalse(any(c[0] == "git" for c, _ in f.appels))
        self.assertIn("Redémarrer", sortie.getvalue())


class Relance(unittest.TestCase):
    def lancer_main(self, change):
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "maj_plugins.py"
            script.write_text("v1", encoding="utf-8")
            appels, relances = [], []

            def run(cmd, env=None, cwd=None):
                appels.append(cmd)
                if change and "merge" in cmd:
                    script.write_text("v2", encoding="utf-8")
                if "rev-parse" in cmd:
                    return 0, "main"
                return 0, "[]"

            def relancer(cmd, env=None):
                relances.append(cmd)
                return 7

            with redirect_stdout(io.StringIO()):
                code = mp.main([], run=run, environ={"HOME": d}, relancer=relancer, script=script)
            return code, relances, appels

    def test_script_change_relance_sans_git(self):
        code, relances, appels = self.lancer_main(True)
        self.assertEqual((code, len(relances)), (7, 1))
        self.assertEqual(relances[0][-1], "--sans-git")
        self.assertFalse([c for c in appels if "plugin" in c])  # l'ancienne version ne met rien à jour

    def test_script_inchange_continue(self):
        code, relances, appels = self.lancer_main(False)
        self.assertEqual((code, relances), (0, []))
        self.assertTrue([c for c in appels if "plugin" in c])


if __name__ == "__main__":
    unittest.main()
