import json, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins", "aiguilleur"))
import carte

DONNEES = {"titre": "JEU", "modele": "sonnet", "effort": "high", "detail": "", "puces": [], "ecarts": []}


class Carte(unittest.TestCase):
    def setUp(self):
        self.appels = []

    def lancer(self, commande, **options):
        self.appels.append((commande, options))

    def test_lance_powershell_sans_attendre(self):
        self.assertEqual(carte.montrer(DONNEES, {}, "nt", self.lancer), (True, ""))
        commande, options = self.appels[0]
        self.assertEqual(commande[-1], carte.SCRIPT)
        self.assertTrue(os.path.exists(carte.SCRIPT))
        self.assertEqual(json.loads(options["env"]["AIGUILLEUR_CARTE_DONNEES"]), DONNEES)

    def test_refus(self):
        for donnees, env, systeme in ((None, {}, "nt"), (DONNEES, {}, "posix"),
                                      (DONNEES, {"AIGUILLEUR_CARTE": "0"}, "nt"), (DONNEES, {"AIGUILLEUR_TEST": "1"}, "nt")):
            ok, raison = carte.montrer(donnees, env, systeme, self.lancer)
            self.assertFalse(ok)
            self.assertTrue(raison)
        self.assertEqual(self.appels, [])

    def test_echec_de_lancement_dit(self):
        def casse(*a, **k):
            raise OSError("introuvable")
        self.assertEqual(carte.montrer(DONNEES, {}, "nt", casse), (False, "introuvable"))


if __name__ == "__main__":
    unittest.main()
