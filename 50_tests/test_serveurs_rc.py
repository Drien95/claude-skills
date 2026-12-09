"""Tests de tools/serveurs_rc.py : aucun vrai serveur, aucune vraie commande claude."""
import ntpath
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import serveurs_rc as sr  # noqa: E402


class Installer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "travail" / "RECHERCHE_GMOD").mkdir(parents=True)
        self.dossier = str(self.d / "travail" / "RECHERCHE_GMOD")
        self.demarrage = self.d / "Startup"

    def test_ecrit_un_cmd_par_dossier_existant(self):
        r = sr.installer([self.dossier, str(self.d / "absent")], 6, demarrage=self.demarrage, fs=sr.FsLocal())
        f = self.demarrage / "claude-rc-RECHERCHE_GMOD.cmd"
        self.assertTrue(f.exists())
        self.assertIn("absent, ignoré", r[1])
        txt = f.read_text()
        self.assertIn('lancer "%s" --capacite 6' % self.dossier, txt)
        self.assertIn("/min", txt)
        self.assertFalse((self.demarrage / "claude-rc-absent.cmd").exists())

    def test_maintenant_demarre_chaque_fichier(self):
        vus = []
        sr.installer([self.dossier], 4, maintenant=True, demarrage=self.demarrage, demarrer=vus.append, fs=sr.FsLocal())
        self.assertEqual([f.name for f in vus], ["claude-rc-RECHERCHE_GMOD.cmd"])

    def test_desinstaller_ne_retire_que_les_siens(self):
        sr.installer([self.dossier], 4, demarrage=self.demarrage, fs=sr.FsLocal())
        (self.demarrage / "autre.cmd").write_text("x")
        self.assertEqual(sr.desinstaller(self.demarrage, fs=sr.FsLocal()), ["claude-rc-RECHERCHE_GMOD.cmd"])
        self.assertTrue((self.demarrage / "autre.cmd").exists())

    def test_etat(self):
        self.assertEqual(sr.etat(self.demarrage, self.d / "j", fs=sr.FsLocal()), ["Aucun démarrage automatique installé."])
        sr.installer([self.dossier], 4, demarrage=self.demarrage, fs=sr.FsLocal())
        self.assertIn("arrêté", sr.etat(self.demarrage, self.d / "j", vivant=lambda p: False, fs=sr.FsLocal())[0])
        (self.d / "j").mkdir()
        (self.d / "j" / "RECHERCHE_GMOD.pid").write_text("123")
        self.assertIn("EN MARCHE", sr.etat(self.demarrage, self.d / "j", vivant=lambda p: True, fs=sr.FsLocal())[0])


class Claude(unittest.TestCase):
    def test_prefere_claude_exe(self):
        self.assertEqual(sr.trouver_claude(which=lambda n: r"C:\a\claude.exe" if n == "claude.exe" else None), r"C:\a\claude.exe")

    def test_depuis_claude_cmd_va_chercher_l_exe_natif(self):
        cmd = r"C:\Program Files\nodejs\claude.cmd"
        natif = ntpath.join(r"C:\Program Files\nodejs", "node_modules", "@anthropic-ai", "claude-code", "bin", "claude.exe")
        r = sr.trouver_claude(which=lambda n: cmd if n == "claude.cmd" else None, existe=lambda p: p == natif)
        self.assertEqual(r, natif)

    def test_sans_exe_natif_garde_le_cmd_et_sinon_claude(self):
        cmd = r"C:\x\claude.cmd"
        self.assertEqual(sr.trouver_claude(which=lambda n: cmd if n == "claude.cmd" else None, existe=lambda p: False), cmd)
        self.assertEqual(sr.trouver_claude(which=lambda n: None), "claude")

    def test_journaux_hors_appdata(self):
        self.assertNotIn("AppData", str(sr.dossier_journaux()))


class Boucle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.j = Path(self.tmp.name)

    def test_commande(self):
        c = sr.commande(r"C:\Project\SaintSeiya_GMod", 6, claude="X")
        self.assertEqual(c[:2], ["X", "remote-control"])
        self.assertIn("same-dir", c)
        self.assertEqual(c[-2:], ["--name", "SaintSeiya_GMod"])

    def test_relance_avec_attente_doublee_puis_remise_a_zero(self):
        t = [0]
        attentes, appels = [], []

        def run(cmd, cwd=None):
            appels.append(cwd)
            t[0] += 10 if len(appels) < 4 else 500   # 3 arrêts rapides, puis 1 long
            return 1

        sr.boucle(r"C:\x\dossier", 4, journaux=self.j, run=run, dormir=attentes.append,
                  horloge=lambda: t[0], vivant=lambda p: False, tours=4, pas=10**9, claude="c")
        self.assertEqual(attentes, [5, 10, 20])    # tours=4 : la 4e sortie s'arrête avant de dormir
        self.assertEqual(appels, [r"C:\x\dossier"] * 4)
        self.assertIn("arrêté après", (self.j / "dossier.log").read_text(encoding="utf-8"))

    def test_attente_plafonnee_et_remise_a_zero_apres_longue_marche(self):
        t = [0]
        attentes, n = [], [0]

        def run(cmd, cwd=None):
            n[0] += 1
            t[0] += 500 if n[0] == 8 else 1
            return 0

        sr.boucle("d", 4, journaux=self.j, run=run, dormir=attentes.append, horloge=lambda: t[0],
                  vivant=lambda p: False, tours=9, pas=10**9, claude="c")
        self.assertEqual(max(attentes), sr.ATTENTE_MAX)
        self.assertEqual(attentes[-1], sr.ATTENTE_MIN)

    def test_fichier_stop_arrete_apres_le_serveur_et_un_vieux_stop_est_ignore(self):
        (self.j / "dossier.stop").write_text("")      # reste d'une session précédente : effacé au démarrage
        appels = []

        def run(cmd, cwd=None):
            appels.append(1)
            (self.j / "dossier.stop").write_text("")   # demandé pendant la marche
            return 0

        sr.boucle(r"C:\x\dossier", 4, journaux=self.j, run=run, dormir=lambda s: None, vivant=lambda p: False, claude="c")
        self.assertEqual(appels, [1])
        self.assertIn("arrêt demandé", (self.j / "dossier.log").read_text(encoding="utf-8"))

    def test_stop_vu_pendant_l_attente(self):
        dormis = []

        def dormir(sec):
            dormis.append(sec)
            (self.j / "dossier.stop").write_text("")

        sr.boucle("dossier", 4, journaux=self.j, run=lambda *a, **k: 1, dormir=dormir, vivant=lambda p: False, claude="c")
        self.assertEqual(dormis, [5])      # pas 300 s : l'attente est coupée par tranches de 5 s
        self.assertIn("arrêt demandé", (self.j / "dossier.log").read_text(encoding="utf-8"))

    def test_un_seul_serveur_par_dossier(self):
        (self.j / "dossier.pid").write_text("999")
        appels = []
        r = sr.boucle(r"C:\x\dossier", 4, journaux=self.j, run=lambda *a, **k: appels.append(1),
                      vivant=lambda p: True, claude="c")
        self.assertEqual((r, appels), (0, []))

    def test_verrou_perime_repris(self):
        (self.j / "dossier.pid").write_text("999")
        self.assertTrue(sr.prendre_verrou(self.j / "dossier.pid", vivant=lambda p: False))

    def test_claude_introuvable_ne_plante_pas(self):
        def run(cmd, cwd=None):
            raise FileNotFoundError("claude")
        sr.boucle("d", 4, journaux=self.j, run=run, dormir=lambda s: None, vivant=lambda p: False, tours=2, claude="c")
        self.assertIn("erreur", (self.j / "d.log").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
