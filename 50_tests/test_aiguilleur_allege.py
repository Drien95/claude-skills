"""Profil leger : outils retirés puis repris, versions des plugins dans le bandeau."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "plugins" / "aiguilleur"))

import aiguilleur_lib as A  # noqa: E402


class Allege(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.projet = os.path.join(tmp.name, "jeu")
        self.config = os.path.join(tmp.name, "config")
        os.makedirs(os.path.join(self.projet, ".claude"))
        os.makedirs(os.path.join(self.config, "plugins"))
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.config})
        env.start()
        self.addCleanup(env.stop)
        self.ecrire(".claude/settings.json", {"permissions": {"deny": ["Read(./repos/**)"]}})
        self.conf = json.loads((RACINE / "plugins/aiguilleur/profils.json").read_text(encoding="utf-8"))

    def ecrire(self, relatif, donnees):
        Path(self.projet, relatif).write_text(json.dumps(donnees), encoding="utf-8")

    def refus(self):
        return A.lire_json(os.path.join(self.projet, ".claude", "settings.local.json"), {}).get(
            "permissions", {}).get("deny", [])

    def test_retire_repris_puis_restaure(self):
        etat = {}
        A.imposer(self.projet, ["leger"], etat, self.conf)
        self.assertIn("Artifact", self.refus())
        self.assertTrue(A.rendre_outil(self.projet, "Artifact", etat))
        A.imposer(self.projet, ["leger"], etat, self.conf)
        self.assertNotIn("Artifact", self.refus(), "un outil repris ne revient pas au démarrage suivant")
        self.assertFalse(A.rendre_outil(self.projet, "Artifact", etat))
        self.assertTrue(A.reprendre_outil(self.projet, "Artifact", etat))
        self.assertIn("Artifact", self.refus())
        A.retirer_reglages(self.projet, etat[A.cle(self.projet)])
        self.assertEqual(self.refus(), [])

    def test_refus_d_adrien_conserves(self):
        self.ecrire(".claude/settings.local.json", {"permissions": {"deny": ["Bash(rm:*)", "Workflow"]}})
        etat = {}
        A.imposer(self.projet, ["leger"], etat, self.conf)
        A.retirer_reglages(self.projet, etat[A.cle(self.projet)])
        self.assertEqual(self.refus(), ["Bash(rm:*)", "Workflow"])

    def test_versions_du_dossier_puis_utilisateur(self):
        entrees = {"econome@d": [{"scope": "user", "version": "0.6.0"}],
                   "aiguilleur@d": [{"scope": "user", "version": "0.5.0"},
                                    {"scope": "local", "version": "0.7.0", "projectPath": self.projet},
                                    {"scope": "local", "version": "0.1.0", "projectPath": self.projet + "_autre"}]}
        Path(self.config, "plugins", "installed_plugins.json").write_text(
            json.dumps({"plugins": entrees}), encoding="utf-8")
        self.ecrire(".claude/settings.local.json",
                    {"enabledPlugins": {"econome@d": True, "aiguilleur@d": True, "lua-lsp@x": True}})
        self.assertEqual(A.plugins_versionnes(self.projet), ["aiguilleur 0.7.0", "econome 0.6.0", "lua-lsp"])


if __name__ == "__main__":
    unittest.main()
