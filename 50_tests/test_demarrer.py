"""Tests de tools/demarrer.py : dépôts jetables, aucun accès réseau."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import demarrer as dm  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(d, *a):
    subprocess.run(["git", "-C", str(d)] + list(a), check=True, env=ENV, capture_output=True)


def supprimer(chemin):
    """rmtree qui passe sous Windows : les objets git sont en lecture seule."""
    def lever(fonction, c, _):
        os.chmod(c, stat.S_IWRITE)
        fonction(c)
    shutil.rmtree(chemin, onerror=lever)


class Demarrer(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.nue = self.t / "origine.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.nue)], check=True, env=ENV)
        self.graine = self.t / "graine"
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.graine)], check=True, env=ENV)
        (self.graine / "yeux").mkdir()
        (self.graine / "LIRE_EN_PREMIER.md").write_text("# entrée\nlire une fiche\n", encoding="utf-8")
        (self.graine / "yeux" / "LECONS.md").write_text("# yeux\n- R1 [OBS] é pupilles\n", encoding="utf-8")
        git(self.graine, "add", "-A"); git(self.graine, "commit", "-q", "-m", "départ")
        git(self.graine, "push", "-q", str(self.nue), "main")
        self.depot = self.t / "depot"
        subprocess.run(["git", "clone", "-q", str(self.nue), str(self.depot)], check=True, env=ENV, capture_output=True)
        self.travail = self.t / "travail"
        (self.travail / "yeux").mkdir(parents=True)
        (self.travail / "yeux" / "reprise.md").write_text("# reprise yeux\nprochaine étape : formes\n", encoding="utf-8")
        (self.travail / "yeux" / "vie.txt").write_text("\n".join("ligne %d" % i for i in range(1, 41)) + "\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.t, onerror=lambda f, c, e: (os.chmod(c, stat.S_IWRITE), f(c)))

    def lancer(self, sujet="yeux", **kw):
        return dm.demarrer(sujet, self.depot, self.travail, **kw)

    def test_tout_imprime_en_une_fois_dans_l_ordre(self):
        s = self.lancer()
        ordre = [s.index(x) for x in ("reprise.md (yeux)", "vie.txt (yeux)", "LIRE_EN_PREMIER.md ===", "yeux/LECONS.md ===")]
        self.assertEqual(ordre, sorted(ordre))
        for x in ("prochaine étape : formes", "lire une fiche", "R1 [OBS] é pupilles", "pull : déjà à jour", "jetons lus"):
            self.assertIn(x, s)

    def test_vie_quinze_dernieres_lignes(self):
        s = self.lancer()
        self.assertIn("ligne 40", s); self.assertIn("ligne 26", s); self.assertNotIn("ligne 25\n", s)
        self.assertIn("15 dernières lignes", s)
        self.assertIn("ligne 38", self.lancer(nb_vie=3)); self.assertNotIn("ligne 30\n", self.lancer(nb_vie=3))

    def test_pull_ramene_les_commits_distants(self):
        (self.graine / "yeux" / "LECONS.md").write_text("# yeux\n- R2 [OBS] nouveau\n", encoding="utf-8")
        git(self.graine, "add", "-A"); git(self.graine, "commit", "-q", "-m", "r2"); git(self.graine, "push", "-q", str(self.nue), "main")
        s = self.lancer()
        self.assertIn("pull : +1 commit(s)", s); self.assertIn("R2 [OBS] nouveau", s)

    def test_sans_pull(self):
        self.assertIn("sauté", self.lancer(pull=False))

    def test_pull_en_echec_la_lecture_continue(self):
        supprimer(self.nue)
        s = self.lancer()
        self.assertIn("pull : ÉCHEC", s); self.assertIn("R1 [OBS]", s); self.assertIn("prochaine étape", s)

    def test_commits_locaux_non_pousses_signales(self):
        (self.depot / "n.md").write_text("x"); git(self.depot, "add", "-A"); git(self.depot, "commit", "-q", "-m", "local")
        self.assertIn("1 commit(s) locaux non poussés", self.lancer())

    def test_pieces_absentes_dites_sans_arreter(self):
        s = self.lancer("cheveux")
        self.assertIn("ABSENT", s); self.assertIn("PAS DE FICHE pour « cheveux » (fiches existantes : yeux)", s)
        self.assertIn("lire une fiche", s)

    def test_depot_absent(self):
        s = dm.demarrer("yeux", self.t / "rien", self.travail)
        self.assertIn("dépôt absent", s); self.assertIn("prochaine étape", s)

    def test_sujet_invalide(self):
        for mauvais in ("..", "a/b", "a\\b", "", "x y"):
            with self.assertRaises(SystemExit):
                self.lancer(mauvais)

    def test_ligne_de_commande(self):
        r = subprocess.run([sys.executable, str(Path(dm.__file__)), "yeux", "--depot", str(self.depot),
                            "--travail", str(self.travail), "--sans-pull"], capture_output=True, env=ENV)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("é pupilles", r.stdout.decode("utf-8"))


class Effort(unittest.TestCase):
    def test_effort_par_sujet(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            reglages = Path(d) / ".claude" / "settings.local.json"
            reglages.parent.mkdir()
            reglages.write_text('{"effortLevel": "high"}', encoding="utf-8")
            self.assertIn("medium posé", dm.poser_effort("rangement", d))
            self.assertEqual(dm.poser_effort("rangement", d), "")
            self.assertIn("retiré", dm.poser_effort("yeux", d))
            self.assertNotIn("env", json.loads(reglages.read_text(encoding="utf-8")))  # pas forcé : aiguilleur:fort reste possible
            reglages.write_text('{"effortLevel": "xhigh"}', encoding="utf-8")
            self.assertNotIn("posé (était", dm.poser_effort("rangement", d))  # xhigh gardé

    def test_medium_tient_la_session(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            reglages = Path(d) / ".claude" / "settings.local.json"
            reglages.parent.mkdir()
            reglages.write_text('{"effortLevel": "high", "env": {"AUTRE": "1"}}', encoding="utf-8")
            lu = lambda: json.loads(reglages.read_text(encoding="utf-8"))  # noqa: E731
            self.assertIn("toute la session", dm.poser_effort("rangement", d))
            self.assertEqual(lu()["env"], {"AUTRE": "1", dm.ENV_EFFORT: "medium"})
            self.assertEqual(dm.poser_effort("rangement", d), "")  # déjà posé : rien de neuf
            self.assertIn("retiré", dm.poser_effort("rangement", d, libre=True))
            self.assertEqual(lu()["env"], {"AUTRE": "1"})
            dm.poser_effort("rangement", d)
            self.assertIn("retiré", dm.poser_effort("yeux", d))  # sujet high : plus de medium forcé
            self.assertEqual(lu()["env"], {"AUTRE": "1"})
            reglages.write_text('{"env": {"%s": "xhigh"}}' % dm.ENV_EFFORT, encoding="utf-8")
            dm.poser_effort("yeux", d)
            self.assertEqual(lu()["env"][dm.ENV_EFFORT], "xhigh")  # choix manuel respecté

    def test_fin_de_session_retire_le_medium_force(self):
        import json
        import tempfile
        sys.path.insert(0, str(dm.PROFILS.parent / "hooks"))
        import effort_fin
        with tempfile.TemporaryDirectory() as d:
            reglages = Path(d) / ".claude" / "settings.local.json"
            reglages.parent.mkdir()
            reglages.write_text('{"effortLevel": "high"}', encoding="utf-8")
            self.assertFalse(effort_fin.retirer(d))  # rien posé : rien à retirer
            dm.poser_effort("rangement", d)
            self.assertTrue(effort_fin.retirer(d))
            self.assertNotIn("env", json.loads(reglages.read_text(encoding="utf-8")))

    def test_ecart_avec_la_session(self):
        for session in ("high", None):  # None : PowerShell ne reçoit pas CLAUDE_EFFORT
            self.assertIn("aiguilleur:moyen", dm.ecart_effort("rangement", session))
        for sujet, session in (("rangement", "medium"), ("rangement", "xhigh"), ("yeux", "high"), ("yeux", None)):
            self.assertEqual(dm.ecart_effort(sujet, session), "", (sujet, session))

    def test_skill_moyen_porte_son_effort(self):
        skill = dm.PROFILS.parent / "skills" / "moyen" / "SKILL.md"
        self.assertIn("\neffort: medium\n", skill.read_text(encoding="utf-8"))

    def test_worktree_lu_dans_la_reprise(self):
        for texte, attendu in (("- Worktree C:/Project/_wt/a, dépôt x", "C:/Project/_wt/a"),
                               ("worktree de travail /tmp/b.", "/tmp/b"), ("un worktree neuf", None), (None, None)):
            self.assertEqual(dm.worktree_de(texte), attendu, texte)

    def test_point_d_etat_lance_puis_arrete_avec_la_session(self):
        sys.path.insert(0, str(dm.PROFILS.parent / "hooks"))
        import effort_fin
        d = Path(tempfile.mkdtemp())
        self.addCleanup(supprimer, d)
        wt, marques = d / "wt", d / "marques"
        (wt / "40_outils").mkdir(parents=True)
        # faux etat_session.py : garde ses arguments, répond comme le vrai
        (wt / "40_outils" / "etat_session.py").write_text(
            "import sys, pathlib\n"
            "p = pathlib.Path(__file__).with_name('appels.txt')\n"
            "p.open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            "print('boucle de fond PID 1' if '--fond' in sys.argv else 'ok')\n", encoding="utf-8")
        git(wt, "init", "-q", "-b", "main")
        git(wt, "commit", "-q", "--allow-empty", "-m", "a")
        self.assertIn("PAS lancé", dm.lancer_point("cheveux", str(wt), "s1", marques))  # sur main : refusé
        self.assertFalse((wt / "40_outils" / "appels.txt").exists())
        self.assertIn("PAS lancé", dm.lancer_point("cheveux", None, "s1", marques))
        git(wt, "checkout", "-q", "-b", "lecons/x")
        self.assertIn("boucle de fond PID 1", dm.lancer_point("cheveux", str(wt), "s1", marques))
        self.assertFalse(effort_fin.arreter_point("autre-session", str(marques)))  # la boucle d'une autre reste
        self.assertTrue(effort_fin.arreter_point("s1", str(marques)))
        self.assertFalse(effort_fin.arreter_point("s1", str(marques)))
        self.assertEqual((wt / "40_outils" / "appels.txt").read_text().splitlines(),
                         ["cheveux --fond --duree 240", "cheveux --arret"])


if __name__ == "__main__":
    unittest.main()
