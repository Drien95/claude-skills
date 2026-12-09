import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "40_outils"))
import normaliser

SUIVIS = ["data/catalogue.json", "outils/a.py", "tools/b.py", "doc/x.md", "planches/p.png", "gamemodes/g.lua"]
RANGER = {"data": "20_donnees", "outils": "tools", "planches": "30_refs/planches"}


class Normaliser(unittest.TestCase):
    def setUp(self):
        self.r = normaliser.Reecriture(SUIVIS, RANGER, normaliser.plan(SUIVIS, RANGER))

    def test_chemins_existants_reecrits(self):
        self.assertEqual(self.r.texte('lire "data/catalogue.json" et data/*', "a.py"),
                         'lire "20_donnees/catalogue.json" et 20_donnees/*')
        self.assertEqual(self.r.texte("join(r, 'data', 'catalogue.json') ; R / 'outils'", "a.mjs"),
                         "join(r, '20_donnees', 'catalogue.json') ; R / 'tools'")

    def test_homonymes_epargnes(self):
        for texte in ('"garrysmod/data/x"', '"data/socle/etat.txt"', "les data de jeu", 'cle = "data"'):
            self.assertEqual(self.r.texte(texte, "a.lua"), texte)

    def test_liens_recalcules_et_lien_mort_repare(self):
        self.assertEqual(self.r.texte("![a](../planches/p.png) ![b](p.png)", "doc/x.md"),
                         "![a](../30_refs/planches/p.png) ![b](../30_refs/planches/p.png)")

    def test_collision_refusee(self):
        with self.assertRaises(SystemExit):
            normaliser.plan(["outils/b.py", "tools/b.py"], {"outils": "tools"})

    def test_structure(self):
        admis = normaliser.lire_gabarit()[1]
        decl = {"version": "1.0.0", "hors": {"vrac": "raison"}}
        suivis = ["yeux/LECONS.md", "vrac/a", "tools/a", "n_importe/a"]
        self.assertEqual(normaliser.hors_gabarit(suivis, decl, admis), [("hors gabarit", "n_importe")])
        self.assertEqual(normaliser.hors_gabarit([], {"version": "2.0.0"}, admis)[0][0], "gabarit")


if __name__ == "__main__":
    unittest.main()
