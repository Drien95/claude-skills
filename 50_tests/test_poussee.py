"""Tests du hook Stop de poussée automatique (plugin aiguilleur) : python -m unittest discover -s tests"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(RACINE, "plugins", "aiguilleur", "hooks", "poussee.py")
sys.path.insert(0, os.path.join(RACINE, "plugins", "aiguilleur", "hooks"))
import norme_git  # noqa: E402
import poussee  # noqa: E402


def supprimer(chemin):
    """rmtree qui passe sous Windows : les objets git sont en lecture seule."""
    def lever(fonction, c, _):
        os.chmod(c, stat.S_IWRITE)
        fonction(c)
    shutil.rmtree(chemin, onerror=lever)


class Poussee(unittest.TestCase):
    NOM = "castlevania-apprentissage"
    B = "fix/essai-poussee"

    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.env = dict(os.environ, AIGUILLEUR_ETAT=os.path.join(self.t, "etat"), GIT_AUTHOR_NAME="t",
                        GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        for v in ("AIGUILLEUR_OFF", "AIGUILLEUR_POUSSEE", "AIGUILLEUR_POUSSEE_DOSSIERS", "CLAUDE_PROJECT_DIR"):
            self.env.pop(v, None)
        self.env["AIGUILLEUR_POUSSEE_RACINES"] = ""  # jamais les vrais dépôts du PC pendant les tests
        self.origine = self.monter_origine(self.NOM)
        self.p = self.cloner(self.origine, "travail")
        self.git(self.p, "checkout", "-q", "-b", self.B)
        self.git(self.p, "push", "-q", "-u", "origin", self.B)

    def tearDown(self):
        shutil.rmtree(self.t, onerror=lambda f, c, e: (os.chmod(c, stat.S_IWRITE), f(c)))

    def git(self, depot, *a, ok=True):
        r = subprocess.run(["git", "-C", depot] + list(a), env=self.env, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def monter_origine(self, nom):
        """Origine nue avec un premier commit sur main."""
        nue = os.path.join(self.t, nom + ".git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", nue], check=True, env=self.env)
        graine = os.path.join(self.t, "graine_" + nom)
        subprocess.run(["git", "init", "-q", "-b", "main", graine], check=True, env=self.env)
        self.ecrire(graine, "a.txt", "1")
        self.git(graine, "add", "-A"); self.git(graine, "commit", "-q", "-m", "départ")
        self.git(graine, "push", "-q", nue, "main")
        return nue

    def cloner(self, origine, nom):
        d = os.path.join(self.t, nom)
        subprocess.run(["git", "clone", "-q", origine, d], check=True, env=self.env, capture_output=True)
        return d

    def ecrire(self, depot, rel, texte):
        with open(os.path.join(depot, rel), "w", encoding="utf-8") as f:
            f.write(texte)

    def commit(self, depot, rel="b.txt", texte="x", msg="fix(essai): étape"):
        self.ecrire(depot, rel, texte)
        self.git(depot, "add", "-A"); self.git(depot, "commit", "-q", "-m", msg)

    def lancer(self, depot=None, session="s1", **env):
        e = dict(self.env, **env)
        r = subprocess.run([sys.executable, HOOK], input=json.dumps({"session_id": session, "cwd": depot or self.p}),
                           capture_output=True, text=True, env=e, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def tete_origine(self, branche=None):
        return self.git(self.origine, "rev-parse", branche or self.B, ok=False)

    # --- cas normaux ---------------------------------------------------------------------------------

    def test_rien_en_avance_silence_et_sans_reseau(self):
        supprimer(self.origine)                      # même sans origine joignable : aucun accès réseau
        self.assertIsNone(self.lancer())

    def test_commits_en_avance_poussés(self):
        self.commit(self.p, msg="fix(essai): un"); self.commit(self.p, "c.txt", msg="fix(essai): deux")
        d = self.lancer()
        self.assertNotIn("decision", d)
        self.assertIn("2 commit(s) poussé(s) vers origin/" + self.B, d["systemMessage"])
        self.assertEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))
        self.assertIsNone(self.lancer(session="s2"))   # plus rien à pousser

    def test_mauvais_amont_corrige(self):
        self.git(self.p, "branch", "autre", self.B); self.git(self.p, "push", "-q", "origin", "autre")
        self.git(self.p, "branch", "--set-upstream-to=origin/autre", self.B)
        self.commit(self.p)
        self.lancer()
        self.assertEqual(self.git(self.p, "rev-parse", "--abbrev-ref", self.B + "@{u}"), "origin/" + self.B)
        self.assertEqual(self.tete_origine("autre"), self.git(self.p, "rev-parse", "autre"))  # l'autre branche intacte
        self.assertEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))

    def test_amont_corrige_meme_sans_commit_en_avance(self):
        self.git(self.p, "branch", "autre", self.B); self.git(self.p, "push", "-q", "origin", "autre")
        self.git(self.p, "branch", "--set-upstream-to=origin/autre", self.B)
        self.assertIsNone(self.lancer())
        self.assertEqual(self.git(self.p, "rev-parse", "--abbrev-ref", self.B + "@{u}"), "origin/" + self.B)

    def test_amont_absent_corrige(self):
        self.git(self.p, "branch", "--unset-upstream", self.B)
        self.commit(self.p)
        self.lancer()
        self.assertEqual(self.git(self.p, "rev-parse", "--abbrev-ref", self.B + "@{u}"), "origin/" + self.B)
        self.assertEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))

    def test_nouvelle_branche_poussee_avec_amont(self):
        self.git(self.p, "checkout", "-q", "-b", "claude/essai"); self.commit(self.p)
        d = self.lancer()
        self.assertIn("origin/claude/essai", d["systemMessage"])
        self.assertEqual(self.git(self.p, "rev-parse", "--abbrev-ref", "claude/essai@{u}"), "origin/claude/essai")
        self.assertEqual(self.tete_origine("claude/essai"), self.git(self.p, "rev-parse", "HEAD"))

    def test_nouvelle_branche_sans_commit_propre_pas_poussee(self):
        self.git(self.p, "checkout", "-q", "-b", "vide")
        self.assertIsNone(self.lancer())
        self.assertEqual(self.tete_origine("vide"), "vide")  # git rev-parse imprime le nom : absente

    def test_depot_du_projet_ou_dossier_supplementaire(self):
        ailleurs = os.path.join(self.t, "ailleurs"); os.makedirs(ailleurs)
        self.commit(self.p)
        self.assertIsNone(self.lancer(ailleurs))        # pas un dépôt, rien de listé
        self.assertNotEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))
        d = self.lancer(ailleurs, AIGUILLEUR_POUSSEE_DOSSIERS=self.p)
        self.assertIn("poussé", d["systemMessage"])
        self.assertEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))

    # --- avertir au lieu de pousser ------------------------------------------------------------------

    def test_clone_trouve_sous_une_racine_ou_qu_il_soit(self):
        racine, ailleurs = os.path.join(self.t, "racine"), os.path.join(self.t, "ailleurs")
        os.makedirs(ailleurs)
        range_ = self.cloner(self.origine, os.path.join("racine", "RECHERCHE", "depots", "nom-libre"))
        self.git(range_, "checkout", "-q", self.B)
        self.commit(range_)
        self.assertIn("1 commit(s) poussé(s)", self.lancer(ailleurs, AIGUILLEUR_POUSSEE_RACINES=racine)["systemMessage"])
        self.assertEqual(self.git(range_, "rev-list", "--count", "origin/%s..HEAD" % self.B), "0")

    def test_clone_trop_profond_ignore(self):
        racine, ailleurs = os.path.join(self.t, "racine"), os.path.join(self.t, "ailleurs")
        os.makedirs(ailleurs)
        loin = self.cloner(self.origine, os.path.join("racine", "a", "b", "c", "d"))
        self.commit(loin)
        self.assertIsNone(self.lancer(ailleurs, AIGUILLEUR_POUSSEE_RACINES=racine))

    def test_recherche_filtree_par_origine_et_bornee(self):
        autre = self.cloner(self.monter_origine("autre-depot"), "autre")
        clones, complet = poussee.chercher_clones([self.t], {self.NOM})
        self.assertTrue(complet)
        self.assertIn(os.path.normcase(self.p), [os.path.normcase(c) for c in clones])
        self.assertNotIn(os.path.normcase(autre), [os.path.normcase(c) for c in clones])
        self.assertFalse(poussee.chercher_clones([self.t], {self.NOM}, plafond=1)[1])

    def test_divergence_prevenue_pas_poussee_pas_forcee(self):
        autre = self.cloner(self.origine, "autre")
        self.git(autre, "checkout", "-q", self.B)
        self.commit(autre, "z.txt", msg="fix(essai): ailleurs"); self.git(autre, "push", "-q", "origin", self.B)
        avant = self.tete_origine()
        self.commit(self.p, msg="fix(essai): ici")
        d = self.lancer()
        self.assertEqual(d["decision"], "block")
        self.assertIn("divergé", d["reason"]); self.assertIn("1 commit(s) en avance, 1 en retard", d["reason"])
        self.assertEqual(self.tete_origine(), avant)     # origine intacte
        self.assertIsNone(self.lancer())                  # même état : une seule alerte
        self.commit(self.p, "d.txt", msg="fix(essai): encore")
        self.assertEqual(self.lancer()["decision"], "block")  # état changé : nouvelle alerte
        self.assertEqual(self.tete_origine(), avant)

    def test_main_jamais_pousse(self):
        for nom in ("claude-skills", "saintseiya_gmod"):
            origine = self.monter_origine(nom)
            p = self.cloner(origine, "clone_" + nom)
            self.commit(p)
            d = self.lancer(p, session=nom)
            self.assertEqual(d["decision"], "block"); self.assertIn("jamais de poussée sur main", d["reason"])
            self.assertEqual(self.git(origine, "rev-list", "--count", "main"), "1")
            self.git(p, "checkout", "-q", "-b", "skill/essai-x")   # les mêmes commits, sur une branche, partent
            d = self.lancer(p, session=nom + "2")
            self.assertIn("origin/skill/essai-x", d["systemMessage"]); self.assertNotIn("decision", d)
            self.assertEqual(self.git(origine, "rev-list", "--count", "main"), "1")

    def test_hors_norme_pousse_quand_meme_et_previent(self):
        self.commit(self.p, msg="bricolage")
        d = self.lancer()
        self.assertEqual(d["decision"], "block"); self.assertIn("hors norme git", d["reason"])
        self.assertEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))

    def test_norme(self):
        ok = ["lecons(yeux): planches jugées", "Merge branch 'main'", "fix(aiguilleur)!: chemin"]
        for branche in ("lecons/yeux-s11", "fix/aiguilleur-chemin", "release/1.2.0", "claude/project-thread-x1"):
            self.assertEqual(norme_git.defauts(branche, ok), [], branche)
        for branche in ("main", "yeux", "fix/chemin", "Fix/Aiguilleur-Chemin"):
            self.assertEqual(len(norme_git.defauts(branche, [])), 1, branche)
        for sujet in ("yeux: s10", "fix: sans sujet", "fix(a): " + "x" * 100):
            self.assertEqual(len(norme_git.defauts("fix/a-b", [sujet])), 1, sujet)

    def test_pr_ouverte_ou_mise_a_jour(self):
        def faux(reponses, appels):
            def lancer(_depot, *args):
                appels.append(args[1])
                return reponses.pop(0)
            return lancer
        url, appels = "https://github.com/Drien95/x.git", []
        r = poussee.ouvrir_pr(self.p, url, self.B, "x", faux([(0, "https://github.com/p/1", "")], appels))
        self.assertEqual((r[0][0], appels), ("ok", ["list"]))
        appels.clear()
        r = poussee.ouvrir_pr(self.p, url, self.B, "x", faux([(0, "", ""), (0, "https://github.com/p/2", "")], appels))
        self.assertEqual((r[0][0], appels), ("ok", ["list", "create"]))
        self.assertIn("/p/2", r[0][1])
        r = poussee.ouvrir_pr(self.p, url, self.B, "x", faux([(None, "", "gh absent")], []))
        self.assertEqual(r[0][0], "avert")
        self.assertEqual(poussee.ouvrir_pr(self.p, self.origine, self.B, "x", faux([], [])), [])

    def test_fetch_impossible_prevenu(self):
        self.commit(self.p)
        supprimer(self.origine)
        d = self.lancer()
        self.assertEqual(d["decision"], "block"); self.assertIn("fetch a échoué", d["reason"])

    def test_poussee_refusee_prevenue(self):
        self.commit(self.p)
        os.makedirs(os.path.join(self.origine, "hooks"), exist_ok=True)
        crochet = os.path.join(self.origine, "hooks", "pre-receive")
        with open(crochet, "w", newline="\n") as f:
            f.write("#!/bin/sh\necho refusé par le serveur >&2\nexit 1\n")
        os.chmod(crochet, 0o755)
        d = self.lancer()
        self.assertEqual(d["decision"], "block"); self.assertIn("la poussée a échoué", d["reason"])

    # --- ce qu'il ne doit pas faire ------------------------------------------------------------------

    def test_depot_hors_liste_ignore(self):
        origine = self.monter_origine("autre-depot")
        p = self.cloner(origine, "etranger")
        self.commit(p)
        self.assertIsNone(self.lancer(p))
        self.assertEqual(self.git(origine, "rev-list", "--count", "main"), "1")

    def test_coupe_et_hors_git(self):
        self.commit(self.p)
        self.assertIsNone(self.lancer(AIGUILLEUR_POUSSEE="0"))
        self.assertIsNone(self.lancer(AIGUILLEUR_OFF="1"))
        self.assertNotEqual(self.tete_origine(), self.git(self.p, "rev-parse", "HEAD"))
        self.assertIsNone(self.lancer(self.t))

    def test_tete_detachee_ignoree(self):
        self.commit(self.p)
        self.git(self.p, "checkout", "-q", "--detach")
        self.assertIsNone(self.lancer())

    def test_jamais_de_force_dans_le_code(self):
        with open(HOOK, encoding="utf-8") as f:
            source = f.read()
        for interdit in ("--force", "--mirror", "+refs", '"-f"'):
            self.assertNotIn(interdit, source.split('"""', 2)[2], interdit)

    def test_masque_les_identifiants(self):
        self.assertEqual(poussee.masquer("fatal: https://adrien:ghp_abc@github.com/x/y.git refusé"),
                         "fatal: https://***@github.com/x/y.git refusé")
        self.assertEqual(poussee.nom_depot("https://github.com/Drien95/SaintSeiya_GMod.git"), "saintseiya_gmod")
        self.assertEqual(poussee.nom_depot("git@github.com:Drien95/claude-skills.git"), "claude-skills")
        self.assertEqual(poussee.nom_depot("C:\\depots\\castlevania-apprentissage.git"), "castlevania-apprentissage")


if __name__ == "__main__":
    unittest.main()
