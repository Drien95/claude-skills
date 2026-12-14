"""Tests de outils/vfx/copie.py (copie d'une attaque image contre image) : fonctions pures, notes et atlas."""
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    Image = None

VFX = Path(__file__).resolve().parents[1] / "plugins" / "builds-evo" / "outils" / "vfx"
sys.path.insert(0, str(VFX))
import copie  # noqa: E402


class Carte(unittest.TestCase):
    def test_temps_source(self):
        carte = [[0, 0.0, "charge"], [1.17, 1.25, "envol"], [2.1, 3.75, "orbite"]]
        self.assertEqual(copie.temps_source(carte, 0.5), (0.5, "charge"))
        tv, nom = copie.temps_source(carte, 1.5)
        self.assertAlmostEqual(tv, 1.58)
        self.assertEqual(nom, "envol")
        self.assertEqual(copie.temps_source(carte, 2.1), (3.75, "orbite"))
        self.assertEqual(copie.temps_source([], 3.0), (3.0, ""))

    def test_images(self):
        self.assertEqual(copie.images(0, 1, 12), list(range(13)))
        self.assertEqual(copie.images(5.2, 5.5, 12)[0], 62)

    def test_pires_espacees(self):
        lignes = [{"n": i, "note": 0.1 if i in (10, 11, 12, 40) else 0.8, "passage": "x"} for i in range(60)]
        pp = copie.pires(lignes, 3)
        ns = [l["n"] for l in pp]
        self.assertIn(10, ns)
        self.assertIn(40, ns)
        self.assertNotIn(11, ns)

    def test_par_passage(self):
        lignes = [{"passage": "a", "note": 0.2}, {"passage": "a", "note": 0.4}, {"passage": "b", "note": 0.9}]
        self.assertEqual(copie.par_passage(lignes)[0], ("a", 0.3, 2))

    def test_atlas(self):
        self.assertEqual(copie.disposition_atlas(13, 8), (8, 2))
        self.assertEqual(copie.disposition_atlas(3, 8), (3, 1))


@unittest.skipUnless(Image, "Pillow absent")
class Notes(unittest.TestCase):
    def img(self, x, couleur):
        im = Image.new("RGB", (160, 90), "black")
        ImageDraw.Draw(im).ellipse([x, 20, x + 50, 70], fill=couleur)
        return im

    def test_meme_image_mieux_que_differente(self):
        a = self.img(30, "yellow")
        self.assertGreater(copie.noter(a, a)["note"], copie.noter(a, self.img(100, "blue"))["note"])

    def test_flipbook(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(5):
                self.img(i * 10, "red").save(Path(d) / ("a_%04d.png" % i))
            sortie = Path(d) / "atlas.png"
            copie.main(["flipbook", d, "--sortie", str(sortie), "--colonnes", "4", "--taille", "64"])
            self.assertEqual(Image.open(sortie).size, (256, 128))
            self.assertIn('"cases": 5', sortie.with_suffix(".json").read_text())


if __name__ == "__main__":
    unittest.main()
