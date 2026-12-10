"""Tests de la règle (outils/modele3d/regle_ref.py) et du recouvrement (recouvrement.py), sur des silhouettes dessinées."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

OUTIL = Path(__file__).resolve().parents[1] / "plugins" / "builds-evo" / "outils" / "modele3d"
sys.path.insert(0, str(OUTIL))
import recouvrement as rc  # noqa: E402
import regle_ref as rr  # noqa: E402


def bonhomme(chemin, haut=360, large=1.0, echelle=1.0, fond=(120, 120, 120), alpha=False):
    """Tête, torse, deux jambes ; `large` élargit le torse, `echelle` change la taille de l'image entière."""
    w, h = 400, 460
    im = Image.new("RGBA" if alpha else "RGB", (w, h), (0, 0, 0, 0) if alpha else fond)
    d = ImageDraw.Draw(im)
    col = (230, 230, 230, 255) if alpha else (230, 230, 230)
    sol = 430
    d.ellipse([180, sol - haut, 220, sol - haut + 40], fill=col)  # tête : 40 px
    tw = int(60 * large)
    d.rectangle([200 - tw, sol - haut + 45, 200 + tw, sol - haut + 200], fill=col)  # torse
    d.rectangle([165, sol - haut + 200, 195, sol], fill=col)  # jambes
    d.rectangle([205, sol - haut + 200, 235, sol], fill=col)
    if echelle != 1.0:
        im = im.resize((int(w * echelle), int(h * echelle)), Image.Resampling.NEAREST)
    im.save(chemin)
    return chemin


class Regle(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = Path(self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def test_echelle_et_repere(self):
        ref = bonhomme(self.p / "r.png")
        # la tête commence à y = 70 et le sol est à 430 : 360 px = 1,80 m, soit 5 mm par pixel
        res = rr.mesurer(ref, 1.8, tete_m=0.2, reperes={"torse": (200, 250)}, sortie=self.p / "regle.png")
        self.assertAlmostEqual(res["echelle_m_par_px"], 0.005, places=3)
        t = res["reperes"][0]
        self.assertAlmostEqual(t["hauteur_m"], 0.9, delta=0.02)  # (430 - 250) px
        self.assertAlmostEqual(t["hauteur_tetes"], 4.5, delta=0.1)
        self.assertAlmostEqual(t["ecart_axe_m"], 0.0, delta=0.02)
        self.assertEqual(res["hauteur_en_tetes"], 9.0)
        self.assertTrue((self.p / "regle.png").exists())

    def test_alpha_et_fond(self):
        a = rr.mesurer(bonhomme(self.p / "a.png", alpha=True), 1.8)
        b = rr.mesurer(bonhomme(self.p / "b.png"), 1.8)
        self.assertEqual(a["boite_px"], b["boite_px"])

    def test_rogner_decale_les_reperes(self):
        ref = bonhomme(self.p / "r.png")
        res = rr.mesurer(ref, 1.8, reperes={"torse": (200, 250)}, rogner=(100, 20, 300, 450))
        self.assertAlmostEqual(res["reperes"][0]["hauteur_m"], 0.9, delta=0.02)
        self.assertEqual(res["boite_px"][1], 70)

    def test_sujet_introuvable(self):
        Image.new("RGB", (50, 50), (10, 10, 10)).save(self.p / "vide.png")
        with self.assertRaises(ValueError):
            rr.mesurer(self.p / "vide.png", 1.8)
        self.assertEqual(rr.main([str(self.p / "vide.png"), "--hauteur-m", "1.8", "--sortie", str(self.p / "x.png")]), 2)

    def test_tableau_markdown(self):
        res = rr.mesurer(bonhomme(self.p / "r.png"), 1.8, reperes={"torse": (200, 250)}, bandes=4)
        t = rr.tableau(res)
        self.assertIn("| torse |", t)
        self.assertEqual(len(res["bandes"]), 4)


class Recouvrement(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = Path(self.d.name)
        self.ref = bonhomme(self.p / "ref.png")

    def tearDown(self):
        self.d.cleanup()

    def test_identique(self):
        r = rc.comparer(self.ref, bonhomme(self.p / "m.png"), sortie=self.p / "diff.png")
        self.assertGreater(r["iou"], 0.99)
        self.assertTrue(r["ok"], r["erreurs"])
        self.assertTrue((self.p / "diff.png").exists())

    def test_autre_echelle_et_cadrage_ok(self):
        # même sujet rendu plus petit, plus bas dans l'image : le recalage par boîte le retrouve
        r = rc.comparer(self.ref, bonhomme(self.p / "m.png", echelle=0.5))
        self.assertTrue(r["ok"], r["erreurs"])

    def test_torse_trop_large_est_dit(self):
        r = rc.comparer(self.ref, bonhomme(self.p / "m.png", large=1.8))
        self.assertFalse(r["ok"])
        txt = " ".join(r["erreurs"])
        self.assertIn("trop de matière", txt)
        self.assertIn("trop large", txt)

    def test_niveau_formes_plus_severe(self):
        # torse 6 % trop large : passe en blockout, refusé en formes
        m = bonhomme(self.p / "m.png", large=1.06)
        self.assertTrue(rc.comparer(self.ref, m, "blockout")["ok"])
        self.assertFalse(rc.comparer(self.ref, m, "formes")["ok"])

    def test_code_de_sortie(self):
        bonne = bonhomme(self.p / "bonne.png")
        mauvaise = bonhomme(self.p / "mauvaise.png", large=1.8)
        d = str(self.p / "d.png")
        rap = self.p / "recouvrement.json"
        self.assertEqual(rc.main([str(self.ref), str(bonne), "--sortie", d, "--rapport", str(rap)]), 0)
        self.assertTrue(json.loads(rap.read_text(encoding="utf-8"))["ok"])
        self.assertEqual(rc.main([str(self.ref), str(mauvaise), "--sortie", d, "--rapport", str(rap)]), 1)
        rec = json.loads(rap.read_text(encoding="utf-8"))
        self.assertFalse(rec["ok"])
        self.assertEqual(rec["ref"], str(self.ref))

    def test_silhouette_absente(self):
        Image.new("RGB", (50, 50), (10, 10, 10)).save(self.p / "vide.png")
        self.assertEqual(rc.main([str(self.ref), str(self.p / "vide.png"), "--sortie", str(self.p / "d.png"), "--rapport", ""]), 2)


if __name__ == "__main__":
    unittest.main()
