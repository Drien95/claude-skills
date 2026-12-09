import json, os, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins", "aiguilleur"))
import tableau

SID = "700b293c-d33d-4039-b89f-ec3d4af3633a"
MAINTENANT = 1_800_000_000.0


def usage(entree=1, ecrit=10, lu=100, sortie=5, iterations=None):
    u = {"input_tokens": entree, "cache_creation_input_tokens": ecrit, "cache_read_input_tokens": lu,
         "output_tokens": sortie}
    if iterations is not None:
        u["iterations"] = iterations
    return u


def reponse(ident, u=None, modele="claude-sonnet-5-5", effort="high", **autres):
    return dict({"type": "assistant", "effort": effort, "timestamp": "2027-01-15T08:00:00.000Z",
                 "message": {"id": ident, "model": modele, "usage": u or usage()}}, **autres)


def ecrire(chemin, lignes, mode="w", fin="\n"):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, mode, encoding="utf-8", newline="") as f:
        f.write("\n".join(json.dumps(l) for l in lignes) + fin)


class Base(unittest.TestCase):
    def setUp(self):
        self.config = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.config, True)
        self.journal = os.path.join(self.config, "projects", "C--Jeu", SID + ".jsonl")

    def fiche(self, pid=42, **champs):
        d = dict({"pid": pid, "sessionId": SID, "cwd": "C:\\Jeu", "name": "jeu-19", "nameSource": "derived",
                  "status": "busy", "statusUpdatedAt": MAINTENANT * 1000, "procStart": "7"}, **champs)
        ecrire(os.path.join(self.config, "sessions", "%d.json" % pid), [d])

    def releve(self, vivant=lambda pid, debut: True, maintenant=MAINTENANT):
        return tableau.Tableau([self.config], vivant).releve(maintenant)


class Compte(Base):
    def test_un_message_sur_plusieurs_lignes_compte_une_fois(self):
        ecrire(self.journal, [reponse("a"), reponse("a"), reponse("b")])
        c = tableau.Compteur(self.journal)
        c.lire()
        self.assertEqual((c.neuf, c.relu, c.sortie), (22, 200, 10))

    def test_conseiller_ajoute_et_contexte_du_dernier_passage(self):
        passages = [{"type": "message", "input_tokens": 1, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 40},
                    {"type": "advisor_message", "model": "claude-opus-5-5", "input_tokens": 1000, "output_tokens": 30},
                    {"type": "message", "input_tokens": 1, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 60}]
        ecrire(self.journal, [reponse("a", usage(2, 10, 100, 5, passages), advisorModel="claude-opus-5-5")])
        c = tableau.Compteur(self.journal)
        c.lire()
        self.assertEqual((c.neuf, c.relu, c.sortie, c.contexte), (1012, 100, 35, 66))
        self.assertEqual(c.conseiller, "claude-opus-5-5")

    def test_lecture_suivie_et_ligne_inachevee(self):
        ecrire(self.journal, [reponse("a")])
        c = tableau.Compteur(self.journal)
        c.lire()
        ligne = json.dumps(reponse("b", modele="claude-opus-5-5", effort="xhigh"))
        with open(self.journal, "a", encoding="utf-8", newline="") as f:
            f.write(ligne[:20])
        c.lire()
        self.assertEqual(c.sortie, 5)
        with open(self.journal, "a", encoding="utf-8", newline="") as f:
            f.write(ligne[20:] + "\n")
        c.lire()
        c.lire()
        self.assertEqual((c.sortie, c.modele, c.effort), (10, "claude-opus-5-5", "xhigh"))

    def test_lignes_abimees_et_synthetiques_ignorees(self):
        ecrire(self.journal, [reponse("a"), reponse("s", usage(0, 0, 0, 0), modele="<synthetic>"),
                              {"type": "assistant", "message": "pas un objet"}])
        with open(self.journal, "a", encoding="utf-8") as f:
            f.write('{"type":"assistant" cassé\n')
        c = tableau.Compteur(self.journal)
        c.lire()
        self.assertEqual((c.sortie, c.modele), (5, "claude-sonnet-5-5"))


class Releve(Base):
    def test_ligne_de_session(self):
        self.fiche(bridgeSessionId="session_x")
        ecrire(self.journal, [reponse("a", usage(500, 1000, 8_200_000, 1500))])
        (ligne,) = self.releve()["lignes"]
        self.assertEqual(ligne["titre"], "Jeu")
        self.assertEqual((ligne["modele"], ligne["effort"]), ("Sonnet 5.5", "high"))
        self.assertEqual(ligne["jetons"], "8,2 M")
        self.assertIn("1,5 k écrits", ligne["detail"])
        self.assertTrue(ligne["remote"])
        self.assertTrue(ligne["travaille"])

    def test_processus_mort_et_fiche_abimee_exclus(self):
        self.fiche(pid=1)
        with open(os.path.join(self.config, "sessions", "2.json"), "w") as f:
            f.write("{abîmé")
        r = self.releve(vivant=lambda pid, debut: False)
        self.assertEqual(r["lignes"], [])

    def test_session_sans_journal_ne_montre_pas_de_zeros(self):
        self.fiche(name="Résumé", nameSource=None, status="idle")
        (ligne,) = self.releve()["lignes"]
        self.assertEqual((ligne["titre"], ligne["modele"], ligne["jetons"]), ("Résumé", "pas encore de réponse", "—"))
        self.assertFalse(ligne["travaille"])
        self.assertFalse(ligne["remote"])

    def test_identifiant_douteux_ne_cherche_pas_de_journal(self):
        self.fiche(sessionId="..\\*")
        self.assertEqual(self.releve()["lignes"][0]["jetons"], "—")

    def agent(self, nom, meta, sortie=7, age=5):
        base = os.path.join(self.config, "projects", "C--Jeu", SID, "subagents", "agent-" + nom)
        ecrire(base + ".jsonl", [reponse(nom, usage(0, 0, 0, sortie), modele="claude-haiku-5-5")])
        ecrire(base + ".meta.json", [meta])
        os.utime(base + ".jsonl", (MAINTENANT - age, MAINTENANT - age))

    def test_agents_comptes_et_jetons_ajoutes(self):
        self.fiche()
        ecrire(self.journal, [reponse("a")])
        self.agent("1", {"agentType": "relecteur", "finished": True})
        self.agent("2", {"agentType": "lecteur"})
        self.agent("3", {"agentType": "vieux"}, age=3600)
        self.agent("4", {"agentType": "arrêté", "stoppedByUser": True})
        (ligne,) = self.releve()["lignes"]
        self.assertEqual(ligne["agents"], "4 agents, 1 en cours : lecteur (Haiku 5.5)")
        self.assertIn("33 écrits", ligne["detail"])

    def test_dossiers_de_config(self):
        racine = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, racine, True)
        for nom in (".claude", ".claude-gmod", ".claude-sans-session"):
            os.makedirs(os.path.join(racine, nom, "sessions" if "sans" not in nom else "autre"))
        trouves = tableau.dossiers_config({}, racine)
        self.assertEqual([os.path.basename(d) for d in trouves], [".claude", ".claude-gmod"])


class Robustesse(Base):
    def test_fiches_mortes_ne_cachent_pas_une_session_vivante(self):
        for pid in range(1000, 1000 + tableau.MAX_SESSIONS):
            self.fiche(pid=pid)
        self.fiche(pid=9000)
        self.assertEqual(len(self.releve(vivant=lambda pid, debut: pid == 9000)["lignes"]), 1)

    def test_usage_inattendu_ne_casse_pas(self):
        self.fiche()
        ecrire(self.journal, [reponse("a", usage(iterations=1)), reponse("b")])
        self.assertIn("10 écrits", self.releve()["lignes"][0]["detail"])

    def test_un_releve_en_erreur_n_arrete_pas_le_flux(self):
        ecrits, releves = [], iter([FileNotFoundError("journal parti"), {"n": 2}])

        def releve():
            r = next(releves)
            if isinstance(r, Exception):
                raise r
            return r

        def ecrit(texte):
            ecrits.append(json.loads(texte))
            if "n" in ecrits[-1]:
                raise OSError("tuyau fermé")

        self.assertEqual(tableau.flux(0, releve, ecrit), 0)
        self.assertIn("journal parti", ecrits[0]["erreur"])
        self.assertEqual(ecrits[1], {"n": 2})

    def test_les_scripts_powershell_n_ont_pas_de_caractere_de_controle(self):
        for nom in ("carte.ps1", "tableau.ps1"):
            with open(os.path.join(os.path.dirname(tableau.SCRIPT), nom), encoding="utf-8-sig") as f:
                texte = f.read()
            self.assertNotIn(chr(9), texte, nom)  # une barre oblique avalée donne une tabulation : lien mort sans message
        with open(os.path.join(os.path.dirname(tableau.SCRIPT), "carte.ps1"), encoding="utf-8-sig") as f:
            self.assertIn("$PSScriptRoot" + chr(92) + "tableau.ps1", f.read())


class Formats(unittest.TestCase):
    def test_nombres_modeles_durees(self):
        self.assertEqual([tableau.court(n) for n in (0, 999, 1500, 180_000, 1_000_000)],
                         ["0", "999", "1,5 k", "180 k", "1 M"])
        self.assertEqual(tableau.joli_modele("claude-haiku-5-5-20260101"), "Haiku 5.5")
        self.assertEqual(tableau.joli_modele("claude-opus-5-5[1m]"), "Opus 5.5")
        self.assertEqual([tableau.il_y_a(s) for s in (10, 250, 7300, 200_000)],
                         ["à l'instant", "il y a 4 min", "il y a 2 h", "il y a 2 j"])


class Lancement(unittest.TestCase):
    def test_lance_la_fenetre_sans_attendre(self):
        appels = []
        ok = tableau.ouvrir({}, "nt", lambda c, **o: appels.append((c, o)))
        self.assertEqual(ok, (True, ""))
        self.assertTrue(os.path.exists(appels[0][0][-1]))
        self.assertEqual(appels[0][1]["env"]["AIGUILLEUR_PYTHON"], sys.executable)

    def test_refus_dit_pourquoi(self):
        self.assertEqual(tableau.ouvrir({}, "posix", None), (False, "hors Windows"))


if __name__ == "__main__":
    unittest.main()
