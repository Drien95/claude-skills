import json, os, subprocess, sys, tempfile, unittest, shutil
"""Tests de l'aiguilleur (hook, skill outils, allègement et restauration) avec un faux claude."""
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAUX = os.path.join(RACINE, "tests", "faux", "claude_aiguilleur.py")

PLUGINS = [
    {"id": "builds-evo@drien95", "scope": "user", "enabled": True},
    {"id": "superpowers@claude-plugins-official", "scope": "user", "enabled": True},
    {"id": "code-review@claude-plugins-official", "scope": "user", "enabled": True},
    {"id": "lua-lsp@claude-plugins-official", "scope": "user", "enabled": True},
    {"id": "cc-plugin-verbs@builtin", "scope": "user", "enabled": True},
    {"id": "cc-plugin-you-should-know@builtin", "scope": "user", "enabled": False},
]
MCP = {"vroid": {"type": "stdio", "command": "C:\\VRoid\\python.exe", "args": ["-X", "utf8", "C:\\VRoid\\vroid mcp.py"], "env": {}},
       "blender": {"type": "stdio", "command": "uvx", "args": ["mcp-for-blender"], "env": {"A": "1"}}}


class Banc(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.home = os.path.join(self.t, "home"); os.makedirs(self.home)
        self.racine = os.path.join(self.t, "Project"); os.makedirs(self.racine)
        self.cj = os.path.join(self.home, ".claude.json")
        json.dump({"mcpServers": json.loads(json.dumps(MCP)), "autre": 1}, open(self.cj, "w"))
        self.faux = os.path.join(self.t, "faux.json")
        json.dump({"plugins": json.loads(json.dumps(PLUGINS)), "mcp": {"user": json.loads(json.dumps(MCP))},
                   "appels": [], "claude_json": self.cj}, open(self.faux, "w"))
        # copie de l'aiguilleur et des scripts de config, avec une racine de test
        self.depot = os.path.join(self.t, "depot")
        ign = shutil.ignore_patterns("__pycache__")
        shutil.copytree(os.path.join(RACINE, "plugins", "aiguilleur"), os.path.join(self.depot, "plugins", "aiguilleur"), ignore=ign)
        shutil.copytree(os.path.join(RACINE, "outils", "config"), os.path.join(self.depot, "outils", "config"), ignore=ign)
        conf = json.load(open(os.path.join(self.depot, "plugins/aiguilleur/profils.json"), encoding="utf-8"))
        conf["racines"] = [self.racine]
        conf["dossiers"] = {"jeu": ["gmod", "assets"], "site": ["web"]}
        json.dump(conf, open(os.path.join(self.depot, "plugins/aiguilleur/profils.json"), "w", encoding="utf-8"))
        for d in ("jeu", "site", "neuf", "vide"):
            os.makedirs(os.path.join(self.racine, d))
        open(os.path.join(self.racine, "neuf", "init.lua"), "w").write("print(1)")
        os.makedirs(os.path.join(self.racine, "jeu", ".claude"))
        json.dump({"permissions": {"allow": ["Bash(ls)"]}, "enabledPlugins": {"superpowers@claude-plugins-official": True}},
                  open(os.path.join(self.racine, "jeu", ".claude", "settings.local.json"), "w"))
        os.makedirs(os.path.join(self.racine, "jeu", ".git", "info"))
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, AIGUILLEUR_ETAT=os.path.join(self.home, ".aiguilleur"),
                        AIGUILLEUR_CLAUDE=FAUX, FAUX_ETAT=self.faux, AIGUILLEUR_TEST="1")
        self.env.pop("CLAUDE_CONFIG_DIR", None)

    def tearDown(self):
        shutil.rmtree(self.t)

    def lance(self, script, *args, cwd=None, entree=""):
        return subprocess.run([sys.executable, os.path.join(self.depot, script)] + list(args), env=self.env,
                              cwd=cwd or self.t, input=entree, capture_output=True, text=True, encoding="utf-8")

    def faux_etat(self):
        return json.load(open(self.faux))

    def reglages(self, d):
        return json.load(open(os.path.join(self.racine, d, ".claude", "settings.local.json"), encoding="utf-8"))

    def test_aller_retour_exact(self):
        avant_jeu = open(os.path.join(self.racine, "jeu", ".claude", "settings.local.json")).read()
        r = self.lance("outils/config/alleger.py"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        e = self.faux_etat()
        actifs = {p["id"]: p["enabled"] for p in e["plugins"]}
        self.assertFalse(actifs["builds-evo@drien95"]); self.assertFalse(actifs["superpowers@claude-plugins-official"])
        self.assertTrue(actifs["code-review@claude-plugins-official"]); self.assertTrue(actifs["cc-plugin-verbs@builtin"])
        self.assertTrue(actifs["aiguilleur@drien95"])
        self.assertFalse(actifs["econome@drien95"])  # installé, coupé par défaut
        self.assertEqual(self.reglages("jeu").get("effortLevel"), "high")
        self.assertEqual(self.reglages("jeu")["env"], {"AGENTS_MAX": "3"})
        self.assertTrue(self.reglages("jeu")["enabledPlugins"]["econome@drien95"])
        self.assertEqual(e["mcp"]["user"], {})
        jeu = self.reglages("jeu")
        self.assertTrue(jeu["enabledPlugins"]["builds-evo@drien95"])
        self.assertTrue(jeu["enabledPlugins"]["superpowers@claude-plugins-official"])  # réglage d'Adrien gardé
        self.assertEqual(jeu["permissions"], {"allow": ["Bash(ls)"]})
        local = e["mcp"]["local:" + os.path.join(self.racine, "jeu")]
        self.assertEqual(local["vroid"]["args"], MCP["vroid"]["args"])
        self.assertEqual(local["blender"]["env"], {"A": "1"})
        self.assertIn(".claude/settings.local.json", open(os.path.join(self.racine, "jeu", ".git", "info", "exclude")).read())
        # deuxième passage refusé
        self.assertEqual(self.lance("outils/config/alleger.py").returncode, 1)
        # retour
        r = self.lance("outils/config/restaurer.py"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        e = self.faux_etat()
        actifs = {p["id"]: p["enabled"] for p in e["plugins"]}
        for p in PLUGINS:
            self.assertEqual(actifs[p["id"]], p["enabled"], p["id"])
        self.assertNotIn("aiguilleur@drien95", actifs)
        self.assertNotIn("econome@drien95", actifs)
        norm = lambda m: {k: (v["command"], v["args"], v.get("env") or {}) for k, v in m.items()}
        self.assertEqual(norm(e["mcp"]["user"]), norm(MCP))
        self.assertEqual(e["mcp"]["local:" + os.path.join(self.racine, "jeu")], {})
        self.assertEqual(json.loads(avant_jeu), self.reglages("jeu"))
        self.assertEqual(json.load(open(self.cj))["autre"], 1)

    def test_hook_dossier_nouveau_puis_silence(self):
        self.lance("outils/config/alleger.py")
        neuf = os.path.join(self.racine, "neuf")
        entree = json.dumps({"source": "startup", "cwd": neuf})
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=neuf, entree=entree)
        self.assertEqual(r.returncode, 0)
        msg = json.loads(r.stdout)["systemMessage"]
        self.assertIn("lua", msg); self.assertIn("/reload-plugins", msg)
        self.assertTrue(self.reglages("neuf")["enabledPlugins"]["lua-lsp@claude-plugins-official"])
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=neuf, entree=entree)
        self.assertEqual(r.stdout.strip(), "")
        # dossier sans rien : silencieux, aucun fichier
        vide = os.path.join(self.racine, "vide")
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=vide, entree=json.dumps({"source": "startup", "cwd": vide}))
        self.assertEqual(r.stdout.strip(), ""); self.assertFalse(os.path.exists(os.path.join(vide, ".claude")))
        # dossier perso : jamais touché
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=self.home, entree=json.dumps({"source": "startup", "cwd": self.home}))
        self.assertEqual(r.stdout.strip(), ""); self.assertFalse(os.path.exists(os.path.join(self.home, ".claude")))
        # reprise de session : pas d'action
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=neuf, entree=json.dumps({"source": "resume", "cwd": neuf}))
        self.assertEqual(r.stdout.strip(), "")

    def test_hook_profil_web_propose_mcp_sans_lancer_claude(self):
        self.lance("outils/config/alleger.py")
        p = os.path.join(self.racine, "web2"); os.makedirs(p); open(os.path.join(p, "package.json"), "w").write("{}")
        n = len(self.faux_etat()["appels"])
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=p, entree=json.dumps({"source": "startup", "cwd": p}))
        msg = json.loads(r.stdout)["systemMessage"]
        self.assertIn("open-design", msg); self.assertIn("frontend-design", msg)
        self.assertEqual(len(self.faux_etat()["appels"]), n)

    def test_reglage_existant_jamais_ecrase(self):
        os.makedirs(os.path.join(self.racine, "site", ".claude"))
        json.dump({"effortLevel": "medium"}, open(os.path.join(self.racine, "site", ".claude", "settings.json"), "w"))
        self.lance("outils/config/alleger.py")
        self.assertNotIn("effortLevel", self.reglages("site"))
        self.assertTrue(self.reglages("site")["enabledPlugins"]["frontend-design@claude-plugins-official"])

    def test_rappel_conseiller(self):
        os.makedirs(os.path.join(self.home, ".claude"))
        json.dump({"advisorModel": "opus"}, open(os.path.join(self.home, ".claude", "settings.json"), "w"))
        vide = os.path.join(self.racine, "vide")
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=vide, entree=json.dumps({"source": "startup", "cwd": vide}))
        self.assertIn("/advisor off", json.loads(r.stdout)["systemMessage"])
        json.dump({"advisorModel": "off"}, open(os.path.join(self.home, ".claude", "settings.json"), "w"))
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=vide, entree=json.dumps({"source": "startup", "cwd": vide}))
        self.assertEqual(r.stdout.strip(), "")

    def test_hook_ne_bloque_jamais(self):
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", entree="pas du json")
        self.assertEqual(r.returncode, 0)

    def test_outils_activer_couper(self):
        self.lance("outils/config/alleger.py")
        site = os.path.join(self.racine, "site")
        o = "plugins/aiguilleur/skills/outils/outils.py"
        r = self.lance(o, "activer", "builds-evo", "blender", cwd=site); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("/reload-plugins", r.stdout); self.assertIn("mcp:blender", r.stdout)
        self.assertTrue(self.reglages("site")["enabledPlugins"]["builds-evo@drien95"])
        self.assertIn("blender", self.faux_etat()["mcp"]["local:" + site])
        r = self.lance(o, "activer", "builds-evo", cwd=site); self.assertIn("Rien à faire", r.stdout)
        r = self.lance(o, "couper", "builds-evo", "blender", "code-review", cwd=site); self.assertEqual(r.returncode, 0, r.stderr)
        rg = self.reglages("site")["enabledPlugins"]
        self.assertNotIn("builds-evo@drien95", rg); self.assertFalse(rg["code-review@claude-plugins-official"])
        self.assertNotIn("blender", self.faux_etat()["mcp"]["local:" + site])
        r = self.lance(o, "liste", cwd=site); self.assertIn("| builds-evo |", r.stdout)
        r = self.lance(o, "activer", "inconnu", cwd=site); self.assertNotEqual(r.returncode, 0)
        # restaurer retire aussi ces ajouts
        self.lance("outils/config/restaurer.py")
        self.assertFalse(os.path.exists(os.path.join(site, ".claude")))  # créé par l'aiguilleur, retiré

    def test_simulation_ne_change_rien(self):
        r = self.lance("outils/config/alleger.py", "--simulation"); self.assertEqual(r.returncode, 0, r.stderr)
        e = self.faux_etat()
        self.assertTrue(all(p["enabled"] == q["enabled"] for p, q in zip(e["plugins"], PLUGINS)))
        self.assertEqual(e["mcp"]["user"], MCP)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".aiguilleur", "etat-avant.json")))


if __name__ == "__main__":
    unittest.main()
