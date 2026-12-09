"""Ligne d'état de l'aiguilleur : contenu, sous-agents incrémentaux, ligne d'avant gardée, installation et retrait."""
import json, os, shutil, subprocess, sys, tempfile, unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGNE = os.path.join(RACINE, "plugins", "aiguilleur", "statusline", "ligne.py")
INSTALLER = os.path.join(RACINE, "plugins", "aiguilleur", "statusline", "installer.py")


def agent(i):
    return json.dumps({"type": "assistant", "message": {"id": "m%d" % i, "content": [
        {"type": "tool_use", "name": "Agent", "input": {"prompt": "x"}}]}})


class Ligne(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.home = os.path.join(self.t, "home")
        self.cfg = os.path.join(self.home, ".claude-gmod")
        os.makedirs(os.path.join(self.cfg, "projects", "p"))
        os.makedirs(os.path.join(self.home, ".claude"))
        self.projet = os.path.join(self.t, "jeu"); os.makedirs(os.path.join(self.projet, ".claude"))
        with open(os.path.join(self.projet, ".claude", "settings.json"), "w") as f:
            json.dump({"advisorModel": "opus"}, f)
        self.tr = os.path.join(self.cfg, "projects", "p", "s.jsonl")
        with open(self.tr, "w") as f:
            f.write(agent(1) + "\n" + agent(2) + "\n")
        avant = os.path.join(self.t, "avant.py")
        with open(avant, "w", encoding="utf-8") as f:
            f.write("import sys; sys.stdin.read(); print('Lac noir · 218/400 posés')\n")
        with open(os.path.join(self.cfg, "settings.json"), "w") as f:
            json.dump({"statusLine": {"type": "command", "command": '"%s" "%s"' % (sys.executable, avant)}, "x": 1}, f)
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, CLAUDE_CONFIG_DIR=self.cfg,
                        AIGUILLEUR_ETAT=os.path.join(self.home, ".aiguilleur"), CLAUDE_CODE_ENTRYPOINT="cli",
                        PYTHONIOENCODING="cp1252")
        self.env.pop("CLAUDE_CODE_BRIDGE_SESSION_ID", None)

    def tearDown(self):
        shutil.rmtree(self.t)

    def lance(self, script, *args, entree=b""):
        r = subprocess.run([sys.executable, script] + list(args), input=entree, env=self.env, capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.stderr = r.stderr.decode("utf-8", "replace")
        return r.stdout.decode("utf-8")

    def entree(self):
        return json.dumps({"model": {"display_name": "Sonnet 5.5"}, "effort": {"level": "high"},
                           "workspace": {"project_dir": self.projet}, "transcript_path": self.tr,
                           "context_window": {"used_percentage": 34.4, "total_input_tokens": 68400},
                           "cost": {"total_cost_usd": 1.2},
                           "rate_limits": {"five_hour": {"used_percentage": 42}, "seven_day": {"used_percentage": 71}}}).encode()

    def test_installer_afficher_retirer(self):
        print(self.lance(INSTALLER, "--config", self.cfg))
        reg = json.load(open(os.path.join(self.cfg, "settings.json"), encoding="utf-8"))
        self.assertIn("ligne.py", reg["statusLine"]["command"]); self.assertEqual(reg["x"], 1)
        sortie = self.lance(LIGNE, entree=self.entree())
        self.assertEqual(len(sortie.split("\n")), 2, (sortie, self.stderr))
        avant, ligne = sortie.split("\n")
        self.assertEqual(avant, "Lac noir · 218/400 posés")
        for attendu in ("Sonnet 5.5", "high", "conseiller opus", "contexte 34 % (68k)", "~1,20 $ (≈1,03 €)",
                        "5 h 42 %", "semaine 71 % !", "sous-agents 2", "sessions 1", "cli .claude-gmod"):
            self.assertIn(attendu, ligne)
        # sous-agents : seule la fin du transcript est relue
        with open(self.tr, "a") as f:
            f.write(agent(3) + "\n")
        self.assertIn("sous-agents 3", self.lance(LIGNE, entree=self.entree()))
        # réinstaller ne double pas ; retirer remet la ligne d'avant
        self.assertIn("Déjà installée", self.lance(INSTALLER, "--config", self.cfg))
        self.lance(INSTALLER, "retirer", "--config", self.cfg)
        reg = json.load(open(os.path.join(self.cfg, "settings.json"), encoding="utf-8"))
        self.assertIn("avant.py", reg["statusLine"]["command"])

    def test_entree_vide_ne_plante_pas(self):
        self.assertIn("sous-agents 0", self.lance(LIGNE, entree=b"pas du json"))


if __name__ == "__main__":
    unittest.main()


class SansDoublons(unittest.TestCase):
    """Essai du 08/12 sur le PC : la ligne de builds-evo répétait modèle, contexte et coût."""
    def test_doublons_retires(self):
        sys.path.insert(0, os.path.dirname(LIGNE)); sys.path.insert(0, os.path.dirname(os.path.dirname(LIGNE)))
        import ligne as L
        e = {"model": {"display_name": "Sonnet 5.5"}}
        self.assertEqual(L.sans_doublons("Sonnet 5.5 · contexte 30 % · ~0,42 $ éq. API", e), "")
        self.assertEqual(L.sans_doublons("Lac noir · 218/400 posés · Sonnet 5.5 · contexte 30 %", e),
                         "Lac noir · 218/400 posés")
