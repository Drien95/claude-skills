"""Hooks econome 0.5.0 : sources brutes, passation automatique, norme."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / "plugins" / "econome" / "hooks"
sys.path.insert(0, str(HOOKS))
import norme  # noqa: E402


def hook(nom, evenement, **env):
    r = subprocess.run([sys.executable, str(HOOKS / nom)], input=json.dumps(evenement).encode("utf-8"),
                       capture_output=True, env=dict(os.environ, **env))
    assert r.returncode == 0, r.stderr.decode(errors="replace")
    return json.loads(r.stdout.decode("utf-8")) if r.stdout.strip() else None


def bash(commande):
    return hook("garde_brut.py", {"tool_name": "Bash", "tool_input": {"command": commande}})


class Norme(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, ignore_errors=True)

    def test_brut_refuse_et_laisse_passer(self):
        self.assertTrue(hook("garde_brut.py", {"tool_name": "Read", "tool_input": {"file_path": "a.gltf", "limit": 5}}))
        self.assertTrue(bash("ls && head -3 'x y/a.obj'"))
        for libre in ("python mesure.py a.gltf", "grep -c v a.obj", "ls *.glb", "cat notes.md"):
            self.assertIsNone(bash(libre), libre)
        (self.t / "g.json").write_text("[" + "1," * 150000 + "1]")
        self.assertTrue(bash("cat %s" % (self.t / "g.json").as_posix()))

    def test_modele_de_passation(self):
        bon = "version: 1.0.0\nmaj: 2026-12-09\n" + "".join("## %s\n- x\n" % s for s in norme.SECTIONS)
        self.assertEqual(norme.verifier_passation(bon + "## Auto\n" + "y" * 9000), [])
        self.assertTrue(norme.verifier_passation("# rien"))
        self.assertEqual(norme.nom_propose("Été Final.PNG"), "ete_final.png")

    def test_stop_ecrit_versionne_puis_force_une_fois(self):
        subprocess.run(["git", "init", "-q", str(self.t)], check=True)
        reprise = self.t / "travail" / "rig" / "reprise.md"
        reprise.parent.mkdir(parents=True)
        reprise.write_text("# Reprise : rig\n", encoding="utf-8")
        journal = self.t / "j.jsonl"
        appel = {"message": {"usage": {"input_tokens": 290000}, "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "python demarrer.py rig"}}]}}
        journal.write_text(json.dumps(appel) + "\n", encoding="utf-8")
        ev = {"transcript_path": str(journal), "session_id": "s1"}
        env = {"DEMARRER_TRAVAIL": str(self.t / "travail"), "CLAUDE_CONFIG_DIR": str(self.t / "cfg"),
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.assertEqual(hook("passation.py", ev, **env)["decision"], "block")
        self.assertIsNone(hook("passation.py", ev, **env))
        self.assertIn("## Auto", reprise.read_text(encoding="utf-8"))
        r = subprocess.run(["git", "-C", str(self.t), "log", "--oneline", "refs/passations/rig"], capture_output=True)
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
