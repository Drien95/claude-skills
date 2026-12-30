import json, os, subprocess, sys, tempfile, unittest, shutil
"""Tests de l'aiguilleur (hook, skill outils, allègement et restauration) avec un faux claude."""
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAUX = os.path.join(RACINE, "50_tests", "faux", "claude_aiguilleur.py")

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
        shutil.copytree(os.path.join(RACINE, "40_outils", "config"), os.path.join(self.depot, "tools", "config"), ignore=ign)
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
        # rien de la session Claude qui lance les tests (Remote Control, effort, modèle)
        propre = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
        self.env = dict(propre, HOME=self.home, USERPROFILE=self.home, AIGUILLEUR_ETAT=os.path.join(self.home, ".aiguilleur"),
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
        r = self.lance("tools/config/alleger.py"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        e = self.faux_etat()
        actifs = {p["id"]: p["enabled"] for p in e["plugins"]}
        self.assertFalse(actifs["builds-evo@drien95"]); self.assertFalse(actifs["superpowers@claude-plugins-official"])
        self.assertTrue(actifs["code-review@claude-plugins-official"]); self.assertTrue(actifs["cc-plugin-verbs@builtin"])
        self.assertTrue(actifs["aiguilleur@drien95"])
        self.assertFalse(actifs["econome@drien95"])  # installé, coupé par défaut
        self.assertEqual(self.reglages("jeu").get("effortLevel"), "medium")
        self.assertEqual(self.reglages("jeu")["env"], {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "450000", "AGENTS_MAX": "3"})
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
        self.assertEqual(self.lance("tools/config/alleger.py").returncode, 1)
        # retour
        r = self.lance("tools/config/restaurer.py"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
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
        self.lance("tools/config/alleger.py")
        neuf = os.path.join(self.racine, "neuf")
        entree = json.dumps({"source": "startup", "cwd": neuf})
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=neuf, entree=entree)
        self.assertEqual(r.returncode, 0)
        msg = json.loads(r.stdout)["systemMessage"]
        self.assertIn("lua", msg); self.assertIn("/reload-plugins", msg)
        self.assertTrue(self.reglages("neuf")["enabledPlugins"]["lua-lsp@claude-plugins-official"])
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=neuf, entree=entree)
        # dossier connu : plus rien posé, seulement le bandeau (modèle, effort, plugins, config)
        msg = json.loads(r.stdout)["systemMessage"]
        self.assertNotIn("/reload-plugins", msg)
        self.assertIn("effort medium (réglage local)", msg); self.assertIn("plugins : lua-lsp", msg)
        self.assertNotIn("hookSpecificOutput", json.loads(r.stdout))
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
        self.lance("tools/config/alleger.py")
        p = os.path.join(self.racine, "web2"); os.makedirs(p); open(os.path.join(p, "package.json"), "w").write("{}")
        n = len(self.faux_etat()["appels"])
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=p, entree=json.dumps({"source": "startup", "cwd": p}))
        msg = json.loads(r.stdout)["systemMessage"]
        self.assertIn("open-design", msg); self.assertIn("frontend-design", msg)
        self.assertEqual(len(self.faux_etat()["appels"]), n)

    def test_ancienne_fenetre_de_compactage_remplacee(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("al", os.path.join(self.depot, "plugins/aiguilleur/aiguilleur_lib.py"))
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        cle = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
        anciennes = {cle: ["262144"]}
        for d, avant, apres in (("vieux", "262144", "450000"), ("choisi", "300000", "300000")):
            projet = os.path.join(self.racine, d)
            os.makedirs(os.path.join(projet, ".claude"))
            chemin = os.path.join(projet, ".claude", "settings.local.json")
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump({"env": {cle: avant}}, f)
            A.poser_reglages(projet, {"env": {cle: "450000"}}, {}, anciennes)
            self.assertEqual(self.reglages(d)["env"][cle], apres)

    def test_high_pose_par_l_aiguilleur_passe_a_medium_une_fois(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("al", os.path.join(self.depot, "plugins/aiguilleur/aiguilleur_lib.py"))
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        projet = os.path.join(self.racine, "avant")
        os.makedirs(projet)
        etat, anciennes = {}, {"effortLevel": ["high"]}
        A.poser_reglages(projet, {"effortLevel": "high"}, etat)
        A.poser_reglages(projet, {"effortLevel": "medium"}, etat, anciennes)
        self.assertEqual(self.reglages("avant")["effortLevel"], "medium")
        chemin = os.path.join(projet, ".claude", "settings.local.json")
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump({"effortLevel": "high"}, f)  # remis à la main : gardé
        A.poser_reglages(projet, {"effortLevel": "medium"}, etat, anciennes)
        self.assertEqual(self.reglages("avant")["effortLevel"], "high")

    def test_reglage_existant_jamais_ecrase(self):
        os.makedirs(os.path.join(self.racine, "site", ".claude"))
        json.dump({"effortLevel": "high", "model": "opus"}, open(os.path.join(self.racine, "site", ".claude", "settings.json"), "w"))
        self.lance("tools/config/alleger.py")
        # le modèle du projet est respecté ; l'effort est posé en local (il passe avant settings.json : RECHERCHE_GMOD)
        self.assertNotIn("model", self.reglages("site"))
        self.assertEqual(self.reglages("site")["effortLevel"], "medium")
        partage = json.load(open(os.path.join(self.racine, "site", ".claude", "settings.json")))
        self.assertEqual(partage["effortLevel"], "high")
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

    def hook(self, d, **entree):
        p = os.path.join(self.racine, d)
        entree = dict({"source": "startup", "cwd": p}, **entree)
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", cwd=p, entree=json.dumps(entree))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def test_modele_et_effort_imposes(self):
        # 1re ouverture d'un dossier gmod : Sonnet et high posés, valables dès la session suivante
        r = self.hook("jeu")
        self.assertEqual(self.reglages("jeu")["model"], "sonnet")
        self.assertEqual(self.reglages("jeu")["effortLevel"], "medium")
        self.assertIn("prochaine session", r["systemMessage"])
        # la session en cours a démarré sans ces réglages : le bandeau dit le vrai (défaut du compte)
        self.assertIn("modèle par défaut du compte", r["systemMessage"]); self.assertIn("/model sonnet", r["systemMessage"])
        # session suivante sur le bon modèle : bandeau seul, rien dans le contexte du modèle
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("modèle claude-sonnet-5-5 (session), effort medium (réglage local)", r["systemMessage"])
        self.assertIn("builds-evo", r["systemMessage"]); self.assertIn("config .claude", r["systemMessage"])
        self.assertNotIn("ÉCART", r["systemMessage"]); self.assertNotIn("hookSpecificOutput", r)
        # banc du 06/12 : par défaut Sonnet high sans conseiller ; le bandeau dit le mode et comment basculer
        self.assertIn("conseiller aucun", r["systemMessage"]); self.assertIn("Mode courant", r["systemMessage"])
        self.assertIn("profil gmod+assets", r["systemMessage"]); self.assertIn("MCP : blender, vroid", r["systemMessage"])
        self.assertIn("/advisor opus", r["systemMessage"]); self.assertIn("/effort xhigh", r["systemMessage"])
        self.assertNotIn("advisorModel", self.reglages("jeu"))
        # conseiller mis pour une longue tâche : mode affiché, pas un écart
        json.dump({"advisorModel": "opus"}, open(os.path.join(self.racine, "jeu", ".claude", "settings.json"), "w"))
        m = self.hook("jeu", model="claude-sonnet-5-5")["systemMessage"]
        self.assertIn("Mode grande tâche (conseiller opus)", m); self.assertNotIn("ÉCART", m)
        os.remove(os.path.join(self.racine, "jeu", ".claude", "settings.json"))
        self.hook("jeu", model="claude-sonnet-5-5")
        # session lancée sur Opus (ex. Remote Control sur la config par défaut) : écart signalé à Adrien ET au modèle
        r = self.hook("jeu", model={"id": "claude-opus-5-5", "display_name": "Opus 5.5"})
        self.assertIn("ÉCART", r["systemMessage"]); self.assertIn("/model sonnet", r["systemMessage"])
        self.assertIn("/model sonnet", r["hookSpecificOutput"]["additionalContext"])

    def test_reglage_retire_repose_puis_restaure(self):
        self.lance("tools/config/alleger.py")
        self.assertEqual(self.reglages("jeu")["model"], "sonnet")
        # réglage retiré à la main : reposé au démarrage suivant (dossier déjà connu)
        loc = self.reglages("jeu"); loc.pop("model"); loc.pop("effortLevel")
        json.dump(loc, open(os.path.join(self.racine, "jeu", ".claude", "settings.local.json"), "w"))
        self.hook("jeu", model="claude-sonnet-5-5")
        self.assertEqual(self.reglages("jeu")["model"], "sonnet"); self.assertEqual(self.reglages("jeu")["effortLevel"], "medium")
        # restaurer retire aussi ce qui a été reposé
        self.assertEqual(self.lance("tools/config/restaurer.py").returncode, 0)
        self.assertNotIn("model", self.reglages("jeu")); self.assertNotIn("effortLevel", self.reglages("jeu"))

    def test_profil_change_dans_profils_json(self):
        self.hook("jeu")
        conf_p = os.path.join(self.depot, "plugins/aiguilleur/profils.json")
        conf = json.load(open(conf_p, encoding="utf-8")); conf["dossiers"]["jeu"] = ["gmod", "web"]
        json.dump(conf, open(conf_p, "w", encoding="utf-8"))
        self.hook("jeu", model="claude-sonnet-5-5")
        etat = json.load(open(os.path.join(self.home, ".aiguilleur", "etat.json"), encoding="utf-8"))
        self.assertEqual(list(etat.values())[0]["profils"], ["gmod", "web"])
        self.assertTrue(self.reglages("jeu")["enabledPlugins"]["frontend-design@claude-plugins-official"])

    def test_hors_profil_coupe_puis_active(self):
        # essai du 08/12 sur le PC : plugins utilisateur (figma, superpowers...) et serveurs MCP utilisateur (vroid,
        # atelier) chargés partout ; disabledMcpjsonServers ne coupe pas un serveur utilisateur
        os.makedirs(os.path.join(self.home, ".claude"))
        json.dump({"enabledPlugins": {"figma@claude-plugins-official": True, "builds-evo@drien95": True,
                                      "code-review@claude-plugins-official": True}},
                  open(os.path.join(self.home, ".claude", "settings.json"), "w"))
        conf_p = os.path.join(self.depot, "plugins/aiguilleur/profils.json")
        conf = json.load(open(conf_p, encoding="utf-8")); conf["dossiers"]["jeu"] = ["gmod", "blender"]
        json.dump(conf, open(conf_p, "w", encoding="utf-8"))
        jeu = os.path.join(self.racine, "jeu")
        r = self.hook("jeu")
        self.assertIn("coupé pour ce dossier dès la prochaine session : figma, mcp:vroid", r["systemMessage"])
        self.assertNotIn("coupé:", r["systemMessage"])
        self.assertFalse(self.reglages("jeu")["enabledPlugins"]["figma@claude-plugins-official"])
        self.assertNotIn("code-review@claude-plugins-official", self.reglages("jeu")["enabledPlugins"])  # socle
        cj = json.load(open(self.cj))
        fiche = [f for k, f in cj["projects"].items() if os.path.normcase(os.path.normpath(k)) == os.path.normcase(jeu)][0]
        self.assertEqual(fiche["disabledMcpServers"], ["vroid"])  # blender est dans le profil
        self.assertEqual(cj["autre"], 1)
        # « active vroid » : rallumé et gardé, le démarrage suivant ne le recoupe pas
        r = self.lance("plugins/aiguilleur/skills/outils/outils.py", "activer", "vroid", cwd=jeu)
        self.assertIn("mcp:vroid", r.stdout, r.stderr)
        self.hook("jeu", model="claude-sonnet-5-5")
        fiche = [f for k, f in json.load(open(self.cj))["projects"].items() if os.path.normcase(os.path.normpath(k)) == os.path.normcase(jeu)][0]
        self.assertNotIn("vroid", fiche["disabledMcpServers"])
        # couper par son nom, sans catalogue
        r = self.lance("plugins/aiguilleur/skills/outils/outils.py", "couper", "vroid", cwd=jeu)
        self.assertIn("mcp:vroid", r.stdout, r.stderr)

    def test_appli_de_bureau_recoit_le_bandeau_par_le_modele(self):
        # essai du 08/12 : le bandeau (systemMessage) s'affiche dans le terminal, pas dans l'app de bureau
        self.hook("jeu")
        self.env["CLAUDE_CODE_ENTRYPOINT"] = "claude-desktop"
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("Dis cette ligne à Adrien", r["hookSpecificOutput"]["additionalContext"])
        self.env["CLAUDE_CODE_ENTRYPOINT"] = "cli"
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertNotIn("hookSpecificOutput", r)

    def test_serveur_terminal_recoit_le_bandeau_par_le_modele(self):
        # 08/12 : sessions lancées par `claude remote-control` (entrypoint sdk-cli, sans pont) : bandeau jamais montré
        self.hook("jeu")
        self.env["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("Remote Control", r["systemMessage"])
        self.assertIn("Dis cette ligne à Adrien", r["hookSpecificOutput"]["additionalContext"])

    def test_profil_leger_coupe_le_socle_et_les_connecteurs(self):
        # 08/12 : SaintSeiya_GMod garde builds-evo, econome, aiguilleur, lua-lsp ; socle et connecteurs claude.ai coupés
        os.makedirs(os.path.join(self.home, ".claude"))
        json.dump({"enabledPlugins": {"code-review@claude-plugins-official": True, "builds-evo@drien95": True,
                                      "security-guidance@claude-plugins-official": True}},
                  open(os.path.join(self.home, ".claude", "settings.json"), "w"))
        conf_p = os.path.join(self.depot, "plugins/aiguilleur/profils.json")
        conf = json.load(open(conf_p, encoding="utf-8")); conf["dossiers"]["jeu"] = ["gmod", "blender", "leger"]
        json.dump(conf, open(conf_p, "w", encoding="utf-8"))
        r = self.hook("jeu")
        loc = self.reglages("jeu")
        self.assertFalse(loc["enabledPlugins"]["code-review@claude-plugins-official"])
        self.assertFalse(loc["enabledPlugins"]["security-guidance@claude-plugins-official"])
        self.assertNotEqual(loc["enabledPlugins"].get("builds-evo@drien95"), False)
        self.assertIs(loc["disableClaudeAiConnectors"], True)
        # 08/12 : skills claude.ai coupés (skillOverrides, mesuré -3 150 jetons) sauf passation-saint-seiya
        ov = loc["skillOverrides"]
        self.assertEqual(ov["anthropic-skills:pdf"], "off")
        self.assertNotIn("anthropic-skills:passation-saint-seiya", ov)
        self.assertNotIn("passation-saint-seiya", ov)
        self.assertIn("code-review", r["systemMessage"])
        self.assertIn("connecteurs claude.ai", r["systemMessage"])

    def test_choix_du_projet_respecte_mais_ecart_affiche(self):
        json.dump({"model": "opus", "effortLevel": "xhigh"}, open(os.path.join(self.racine, "jeu", ".claude", "settings.json"), "w"))
        r = self.hook("jeu")
        self.assertNotIn("model", self.reglages("jeu")); self.assertEqual(self.reglages("jeu")["effortLevel"], "medium")
        # la session en cours a démarré avant la pose : le bandeau dit l'effort du projet, le local vaut dès la suivante
        self.assertIn("modèle opus (réglage projet), effort xhigh (réglage projet)", r["systemMessage"])
        self.assertIn("/model sonnet", r["systemMessage"]); self.assertIn("/effort medium", r["systemMessage"])
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("effort medium (réglage local)", r["systemMessage"])

    def test_effort_estime_dit_dans_le_bandeau(self):
        self.hook("jeu")
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("Effort estimé d'après les réglages", r["systemMessage"])

    def test_effort_variable_et_reglage_utilisateur(self):
        self.hook("jeu")
        # effortLevel utilisateur ignoré pour les modèles 5.5 ; modelSettings utilisateur compte
        os.makedirs(os.path.join(self.home, ".claude"))
        json.dump({"effortLevel": "low", "modelSettings": {"claude-sonnet-5-5": {"effortLevel": "medium"}}},
                  open(os.path.join(self.home, ".claude", "settings.json"), "w"))
        loc = self.reglages("jeu"); loc.pop("effortLevel")
        json.dump(loc, open(os.path.join(self.racine, "jeu", ".claude", "settings.local.json"), "w"))
        self.env["AIGUILLEUR_OFF"] = ""
        import importlib.util
        spec = importlib.util.spec_from_file_location("al", os.path.join(self.depot, "plugins/aiguilleur/aiguilleur_lib.py"))
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        ancien = dict(os.environ)
        try:
            os.environ.update(HOME=self.home, USERPROFILE=self.home); os.environ.pop("CLAUDE_CONFIG_DIR", None)
            os.environ.pop("CLAUDE_CODE_EFFORT_LEVEL", None); os.environ.pop("ANTHROPIC_MODEL", None)
            jeu = os.path.join(self.racine, "jeu")
            self.assertEqual(A.modele_effort(jeu, {"model": "claude-sonnet-5-5"})[2:], ("medium", "réglage utilisateur (par modèle)"))
            os.environ["CLAUDE_CODE_EFFORT_LEVEL"] = "max"
            self.assertEqual(A.modele_effort(jeu, {})[2], "max")
            os.environ["ANTHROPIC_MODEL"] = "haiku"
            self.assertEqual(A.modele_effort(jeu, {})[:2], ("haiku", "ANTHROPIC_MODEL"))
        finally:
            os.environ.clear(); os.environ.update(ancien)

    def test_remote_control_ligne_dans_le_contexte(self):
        self.hook("jeu")
        self.env["CLAUDE_CODE_BRIDGE_SESSION_ID"] = "x"
        self.env["CLAUDE_CONFIG_DIR"] = os.path.join(self.home, ".claude-gmod")
        r = self.hook("jeu", model="claude-sonnet-5-5")
        self.assertIn("Remote Control", r["systemMessage"]); self.assertIn("config .claude-gmod", r["systemMessage"])
        self.assertIn("première réponse", r["hookSpecificOutput"]["additionalContext"])

    def test_journal_de_session(self):
        jeu = os.path.join(self.racine, "jeu")
        tr = os.path.join(self.t, "t.jsonl")
        def msg(i, mid, modele, ecrit, lu, sortie, outils=()):
            return json.dumps({"type": "assistant", "timestamp": "2026-12-08T01:%02d:00Z" % i, "message": {
                "id": mid, "model": modele, "usage": {"input_tokens": 3, "cache_creation_input_tokens": ecrit,
                                                      "cache_read_input_tokens": lu, "output_tokens": sortie},
                "content": [{"type": "tool_use", "name": n, "input": inp} for n, inp in outils]}})
        lignes = [json.dumps({"type": "user", "timestamp": "2026-12-08T01:00:00Z", "message": {"content": "go"}}),
                  msg(1, "a", "claude-sonnet-5-5", 30000, 0, 200),
                  msg(1, "a", "claude-sonnet-5-5", 30000, 0, 200),   # doublon : compté une fois
                  msg(30, "b", "claude-opus-5-5", 2000, 30000, 500,
                      [("Skill", {"skill": "anthropic-skills:passation-saint-seiya"})])]
        # appel au conseiller : bloc server_tool_use « advisor », jetons dans usage.iterations
        conseil = json.loads(msg(31, "c", "claude-sonnet-5-5", 0, 32000, 100))
        conseil["message"]["content"] = [{"type": "server_tool_use", "id": "srv1", "name": "advisor", "input": {}}]
        conseil["message"]["usage"]["iterations"] = [
            {"type": "message", "input_tokens": 3, "output_tokens": 50},
            {"type": "advisor_message", "model": "claude-opus-5-5", "input_tokens": 32000, "output_tokens": 900}]
        lignes.append(json.dumps(conseil))
        lignes.append(msg(32, "d", "claude-sonnet-5-5", 0, 33000, 10, [("Bash", {"command": 'python "C:/x/outils.py" activer blender'})]))
        lignes.append(msg(40, "e", "claude-sonnet-5-5", 0, 33000, 10, [("Bash", {"command": 'python "C:/x/outils.py" couper blender && echo ok'})]))
        open(tr, "w").write("\n".join(lignes) + "\n")
        self.env["CLAUDE_PROJECT_DIR"] = jeu
        r = self.lance("plugins/aiguilleur/hooks/journal.py", cwd=jeu,
                       entree=json.dumps({"session_id": "s1", "transcript_path": tr, "cwd": jeu, "reason": "prompt_input_exit"}))
        self.assertEqual(r.returncode, 0, r.stderr)
        j = [json.loads(l) for l in open(os.path.join(self.home, ".aiguilleur", "journal.jsonl"), encoding="utf-8")]
        self.assertEqual(len(j), 1); j = j[0]
        self.assertEqual(j["appels"], 5); self.assertEqual(j["modeles"], {"sonnet": 4, "opus": 1})
        self.assertEqual(j["jetons"], {"entree": 15, "cache_ecrit": 32000, "cache_lu": 128000, "sortie": 820})
        self.assertEqual(j["outils"], ["activer blender", "couper blender"])
        self.assertEqual(j["conseiller"], {"appels": 1, "jetons": 32900, "modeles": {"opus": 1}})
        self.assertEqual(j["contexte_debut"], 30003)
        self.assertEqual(j["duree_min"], 40.0); self.assertTrue(j["passation"]); self.assertEqual(j["fin_par"], "prompt_input_exit")
        self.assertEqual(j["contexte_fin"], 33003)
        self.assertTrue(os.path.exists(os.path.join(jeu, ".claude", "aiguilleur", "sessions.jsonl")))
        self.assertIn(".claude/aiguilleur/", open(os.path.join(jeu, ".git", "info", "exclude")).read())
        # session sans passation ni transcript : ligne quand même, passation à NON dans le tableau
        self.lance("plugins/aiguilleur/hooks/journal.py", cwd=jeu, entree=json.dumps({"session_id": "s2", "cwd": jeu, "reason": "other"}))
        r = self.lance("plugins/aiguilleur/skills/journal/journal.py", "--projet", "jeu")
        self.assertIn("| oui |", r.stdout); self.assertIn("| NON |", r.stdout); self.assertIn("sonnet 4, opus 1", r.stdout); self.assertIn("activer blender; couper blender", r.stdout); self.assertIn("1 appels, 33k", r.stdout)
        # entrée illisible : ne bloque jamais
        self.assertEqual(self.lance("plugins/aiguilleur/hooks/journal.py", entree="x").returncode, 0)

    def test_hook_ne_bloque_jamais(self):
        r = self.lance("plugins/aiguilleur/hooks/aiguiller.py", entree="pas du json")
        self.assertEqual(r.returncode, 0)

    def test_outils_activer_couper(self):
        self.lance("tools/config/alleger.py")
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
        self.lance("tools/config/restaurer.py")
        self.assertFalse(os.path.exists(os.path.join(site, ".claude")))  # créé par l'aiguilleur, retiré

    def test_simulation_ne_change_rien(self):
        r = self.lance("tools/config/alleger.py", "--simulation"); self.assertEqual(r.returncode, 0, r.stderr)
        e = self.faux_etat()
        self.assertTrue(all(p["enabled"] == q["enabled"] for p, q in zip(e["plugins"], PLUGINS)))
        self.assertEqual(e["mcp"]["user"], MCP)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".aiguilleur", "etat-avant.json")))


if __name__ == "__main__":
    unittest.main()


class ContexteDepart(unittest.TestCase):
    def test_premier_message_avec_conseiller(self):
        # essai du 08/12 : le 1er message additionnait ses passages Sonnet (128 736 au lieu d'environ 64 000)
        import importlib.util
        spec = importlib.util.spec_from_file_location("al", os.path.join(RACINE, "plugins/aiguilleur/aiguilleur_lib.py"))
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        with tempfile.TemporaryDirectory() as d:
            tr = os.path.join(d, "t.jsonl")
            with open(tr, "w") as f:
                f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-08T01:18:00Z", "message": {
                    "id": "a", "model": "claude-sonnet-5-5",
                    "usage": {"input_tokens": 6, "cache_creation_input_tokens": 64000, "cache_read_input_tokens": 64730,
                              "output_tokens": 200, "iterations": [
                                  {"type": "message", "input_tokens": 3, "cache_creation_input_tokens": 64000,
                                   "cache_read_input_tokens": 0, "output_tokens": 50},
                                  {"type": "advisor_message", "model": "claude-opus-5-5", "input_tokens": 65624, "output_tokens": 940},
                                  {"type": "message", "input_tokens": 3, "cache_read_input_tokens": 64730, "output_tokens": 150}]}}}) + "\n")
            j = A.journal_session({"transcript_path": tr})
        self.assertEqual(j["contexte_debut"], 64003)
        self.assertEqual(j["conseiller"]["jetons"], 66564)


class PassationAuto(unittest.TestCase):
    """Hook Stop : la passation est demandée une fois après un commit qui ne la met pas à jour."""
    HOOK = os.path.join(RACINE, "plugins", "aiguilleur", "hooks", "passation.py")

    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.p = os.path.join(self.t, "projet")
        os.makedirs(os.path.join(self.p, "docs"))
        self.env = dict(os.environ, AIGUILLEUR_ETAT=os.path.join(self.t, "etat"), CLAUDE_PROJECT_DIR=self.p,
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.env.pop("AIGUILLEUR_OFF", None); self.env.pop("AIGUILLEUR_PASSATION", None)
        self.git("init", "-q")
        self.ecrire("docs/passation.md", "# Passation 07/12\n")
        self.commit("passation")

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def git(self, *a):
        subprocess.run(["git", "-C", self.p] + list(a), check=True, env=self.env, capture_output=True)

    def ecrire(self, rel, texte):
        with open(os.path.join(self.p, rel), "w", encoding="utf-8") as f:
            f.write(texte)

    def commit(self, msg):
        self.git("add", "-A"); self.git("commit", "-q", "-m", msg)

    def lancer(self, session="s1", actif=False, **env):
        r = subprocess.run([sys.executable, self.HOOK], input=json.dumps({"session_id": session, "cwd": self.p,
                           "stop_hook_active": actif}), capture_output=True, text=True, env=dict(self.env, **env))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def test_a_jour_rien(self):
        self.assertIsNone(self.lancer())

    def test_commit_sans_passation_demande_une_fois(self):
        self.ecrire("code.lua", "print(1)"); self.commit("étape 1")
        d = self.lancer()
        self.assertEqual(d["decision"], "block")
        self.assertIn("docs/passation.md", d["reason"]); self.assertIn("étape 1", d["reason"])
        self.assertIsNone(self.lancer())                      # même session, même HEAD : pas de boucle
        self.assertIsNone(self.lancer(session="s2", actif=True))  # relance du hook Stop : jamais
        self.ecrire("code.lua", "print(2)"); self.commit("étape 2")
        self.assertEqual(self.lancer()["decision"], "block")  # nouvelle étape : nouvelle demande
        self.ecrire("docs/passation.md", "# Passation 08/12\n"); self.commit("passation")
        self.assertIsNone(self.lancer(session="s3"))

    def test_passation_trop_grosse_a_condenser(self):
        self.ecrire("docs/passation.md", "# Passation\n" + "ligne\n" * 600); self.commit("passation grosse")
        self.ecrire("code.lua", "print(1)"); self.commit("étape 1")
        self.assertIn("condense-la", self.lancer()["reason"])

    def test_passation_modifiee_non_committee(self):
        self.ecrire("code.lua", "print(1)"); self.commit("étape 1")
        self.ecrire("docs/passation.md", "# Passation 08/12\n")
        self.assertIn("pas committée", self.lancer()["reason"])

    def test_coupee_ou_absente(self):
        self.ecrire("code.lua", "print(1)"); self.commit("étape 1")
        self.assertIsNone(self.lancer(AIGUILLEUR_PASSATION="0"))
        self.assertIsNone(self.lancer(AIGUILLEUR_OFF="1"))
        os.remove(os.path.join(self.p, "docs", "passation.md")); self.commit("retrait")
        self.assertIsNone(self.lancer(session="s9"))

    def test_bandeau_et_journal_signalent_le_retard(self):
        sys.path.insert(0, os.path.join(RACINE, "plugins", "aiguilleur"))
        import aiguilleur_lib as A
        self.ecrire("code.lua", "print(1)"); self.commit("étape 1")
        rel, commits, sale = A.retard_passation(self.p)
        self.assertEqual((rel, len(commits), sale), ("docs/passation.md", 1, False))
        self.assertEqual(A._retard_nb(self.p), 1)
        self.assertIsNone(A._retard_nb(self.t))  # pas un dépôt
