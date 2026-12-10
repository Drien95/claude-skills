"""Lanceur savoir.py d'econome 0.11.0 : retrouve le dépôt castlevania-apprentissage, appelle ses crochets, ne bloque jamais."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
HOOKS = RACINE / "plugins" / "econome" / "hooks"
LANCEUR = HOOKS / "savoir.py"
ECHAFAUDAGE = '''import json, sys
def main(argv):
    ev = json.loads(sys.stdin.read() or "{}")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev.get("hook_event_name"), "additionalContext": "vu " + ev.get("prompt", "")}}))
    return 0
'''


def lancer(entree, env_plus, projet=None):
    env = {k: v for k, v in os.environ.items() if k not in ("SAVOIR_DEPOT", "SAVOIR_HOOK", "CLAUDE_PROJECT_DIR")}
    env.update(env_plus)
    return subprocess.run([sys.executable, str(LANCEUR)], input=json.dumps(entree), text=True, capture_output=True, env=env,
                          cwd=projet, check=False)


class Lanceur(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, ignore_errors=True)
        self.depot = self.t / "castlevania-apprentissage"
        (self.depot / "40_outils").mkdir(parents=True)
        (self.depot / "40_outils" / "savoir_hook.py").write_text(ECHAFAUDAGE, encoding="utf-8")
        self.ev = {"hook_event_name": "UserPromptSubmit", "prompt": "bonjour"}

    def test_appelle_le_depot_indique(self):
        r = lancer(self.ev, {"SAVOIR_DEPOT": str(self.depot)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], "vu bonjour")

    def test_trouve_le_depot_sous_le_dossier_du_projet(self):
        projet = self.t / "projet"
        (projet / "depots").mkdir(parents=True)
        shutil.copytree(self.depot, projet / "depots" / "castlevania-apprentissage")
        r = lancer(self.ev, {"CLAUDE_PROJECT_DIR": str(projet)})
        self.assertIn("vu bonjour", r.stdout)

    def test_depot_introuvable_se_tait(self):
        vide = self.t / "vide"
        vide.mkdir()
        r = lancer(self.ev, {"CLAUDE_PROJECT_DIR": str(vide), "HOME": str(vide), "USERPROFILE": str(vide)}, projet=vide)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_coupure_par_variable(self):
        r = lancer(self.ev, {"SAVOIR_DEPOT": str(self.depot), "SAVOIR_HOOK": "0"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_depot_qui_plante_ne_bloque_pas(self):
        (self.depot / "40_outils" / "savoir_hook.py").write_text("raise RuntimeError('cassé')\n", encoding="utf-8")
        r = lancer(self.ev, {"SAVOIR_DEPOT": str(self.depot)})
        self.assertEqual((r.returncode, r.stdout), (0, ""))


class Branchement(unittest.TestCase):
    def setUp(self):
        self.h = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    def test_les_cinq_evenements_appellent_le_lanceur(self):
        for evenement in ("SessionStart", "UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "Stop"):
            commandes = [x["command"] for g in self.h[evenement] for x in g["hooks"]]
            self.assertTrue(any("hooks/savoir.py" in c for c in commandes), evenement)

    def test_le_crochet_du_savoir_ne_bloque_jamais(self):
        for groupes in self.h.values():
            for g in groupes:
                for x in g["hooks"]:
                    if "savoir.py" in x["command"]:
                        self.assertNotIn("onFailure", x)
                        self.assertLessEqual(x["timeout"], 10)

    def test_les_sorties_d_outils_ne_sont_lues_que_pour_les_outils_utiles(self):
        for evenement in ("PostToolUse", "PostToolUseFailure"):
            groupes = [g for g in self.h[evenement] if "savoir.py" in json.dumps(g)]
            attendu = "Bash|PowerShell|Agent|Task" + ("|Write|SendUserFile" if evenement == "PostToolUse" else "")
            self.assertEqual([g["matcher"] for g in groupes], [attendu])


@unittest.skipUnless((RACINE.parent / "castlevania-apprentissage" / "40_outils" / "savoir_hook.py").is_file(),
                     "dépôt castlevania-apprentissage absent à côté de claude-skills")
class DeBoutEnBout(unittest.TestCase):
    """Le vrai crochet du dépôt voisin, lancé par le lanceur du plugin, sur le vrai savoir."""
    def test_symptome_connu_donne_une_regle_et_une_ligne_de_journal(self):
        depot = RACINE.parent / "castlevania-apprentissage"
        with tempfile.TemporaryDirectory() as tmp:
            r = lancer({"hook_event_name": "UserPromptSubmit", "session_id": "e2e",
                        "prompt": "les mèches sont plates comme du papier, aucun volume"},
                       {"SAVOIR_DEPOT": str(depot), "SAVOIR_ETAT": tmp, "SAVOIR_USAGE": str(Path(tmp) / "u.tsv")})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("SAV-cheveux-0001", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
            self.assertIn("proposee", (Path(tmp) / "u.tsv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
