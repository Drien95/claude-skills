"""Tests de outils/planche.py (planche d'images ou de vidéo) et de outils/modele3d/vues_modele.py.
Pillow requis (sinon sautés) ; ffmpeg pour la vidéo ; bpy pour les vues de modèle."""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

OUTILS = Path(__file__).resolve().parents[1] / "plugins" / "builds-evo" / "outils"
sys.path.insert(0, str(OUTILS))
try:
    from PIL import Image
    import planche  # noqa: E402
except ImportError:  # pragma: no cover
    Image = None

BPY = importlib.util.find_spec("bpy") is not None
FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


@unittest.skipIf(Image is None, "Pillow absent")
class Planche(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def images(self, n, taille=(800, 600)):
        for i in range(n):
            Image.new("RGB", taille, (20 * i, 100, 200)).save(self.t / ("vue-%02d.png" % i))

    def test_grille_proche_du_carre(self):
        self.assertEqual(planche.grille(12, 16 / 9), (3, 4))
        self.assertEqual(planche.grille(1, 1.0), (1, 1))
        col, lig = planche.grille(7, 1.0)
        self.assertGreaterEqual(col * lig, 7)

    def test_dossier_ref_et_cote(self):
        self.images(12, (1920, 1080))
        ref = self.t / "ref" / "maitresse.png"
        ref.parent.mkdir()
        Image.new("RGB", (500, 700), (255, 0, 0)).save(ref)
        self.assertEqual(planche.main(["images", str(self.t), "--ref", str(ref), "--titre", "essai"]), 0)
        p = self.t / "planche.png"
        im = Image.open(p)
        self.assertLessEqual(max(im.size), 1568)
        # la réf est la 1re case : du rouge en haut à gauche
        r, g, b = im.convert("RGB").getpixel((im.width // 8, im.height // 8))
        self.assertGreater(r, 150)
        # une 2e planche n'avale pas la première
        self.assertEqual(planche.main(["images", str(self.t), "-o", str(self.t / "autre.png")]), 0)
        self.assertTrue((self.t / "planche-autre.png").exists())

    def test_contour_noir_de_silhouette(self):
        sys.path.insert(0, str(OUTILS / "modele3d"))
        import vues_modele
        im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        for x in range(15, 25):
            for y in range(15, 25):
                im.putpixel((x, y), (50, 120, 230, 255))
        f = self.t / "vue.png"
        im.save(f)
        self.assertTrue(vues_modele.contour_noir(f, 2))
        r = Image.open(f).convert("RGB")
        self.assertEqual(r.getpixel((20, 20)), (50, 120, 230))   # le modèle reste intact
        self.assertEqual(r.getpixel((13, 20)), (0, 0, 0))        # trait noir autour
        self.assertEqual(r.getpixel((2, 2)), (82, 82, 87))       # fond gris

    def test_rien_a_lire(self):
        with self.assertRaises(SystemExit):
            planche.main(["images", str(self.t)])

    def test_cote_respecte_avec_beaucoup_de_cases(self):
        self.images(30, (400, 900))
        planche.main(["images", str(self.t), "--cote", "1000"])
        self.assertLessEqual(max(Image.open(self.t / "planche.png").size), 1000)

    @unittest.skipUnless(FFMPEG, "ffmpeg absent")
    def test_video_horodatee(self):
        v = self.t / "essai.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=duration=4:size=320x240:rate=10",
                        str(v)], check=True)
        self.assertEqual(planche.main(["video", str(v), "--n", "6"]), 0)
        self.assertTrue((self.t / "planche-essai.png").exists())
        self.assertEqual(planche.horodatage(75.5), "01:15.50")
        with self.assertRaises(SystemExit):
            planche.main(["video", str(v), "--debut", "5"])


@unittest.skipUnless(BPY and Image is not None, "bpy ou Pillow absent")
class VuesModele(unittest.TestCase):
    def test_planche_de_vues(self):
        t = Path(tempfile.mkdtemp())
        try:
            script = ("import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
                      "bpy.ops.mesh.primitive_monkey_add()\nbpy.context.active_object.name='Tete'\n"
                      "bpy.ops.wm.save_as_mainfile(filepath=%r)\n" % str(t / "singe.blend"))
            subprocess.run([sys.executable, "-c", script], check=True, capture_output=True)
            r = subprocess.run([sys.executable, str(OUTILS / "modele3d" / "vues_modele.py"), str(t / "singe.blend"),
                                "--gros-plan", "Tete:profil", "--taille", "256"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            dossier = t / "vues-singe"
            self.assertEqual(len(list(dossier.glob("vue-*.png"))), 6)
            self.assertTrue((dossier / "planche-modele.png").exists())
            r = subprocess.run([sys.executable, str(OUTILS / "modele3d" / "vues_modele.py"), str(t / "singe.blend"),
                                "--vues", "face,arriere"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            # SMD de référence (source GMod) : maillage, repère d'os et gros plan sur l'os
            smd = t / "cube.smd"
            tris = []
            for a, b, c in [((0, 0, 0), (10, 0, 0), (0, 10, 0)), ((0, 0, 0), (0, 10, 0), (0, 0, 10)),
                            ((0, 0, 0), (0, 0, 10), (10, 0, 0)), ((10, 0, 0), (0, 0, 10), (0, 10, 0))]:
                tris.append("peau\n" + "\n".join("0 %d %d %d 0 0 1 0 0" % p for p in (a, b, c)))
            smd.write_text('version 1\nnodes\n0 "racine" -1\n1 "tete" 0\nend\nskeleton\ntime 0\n'
                           "0 0 0 0 0 0 0\n1 5 0 8 0 0 0\nend\ntriangles\n" + "\n".join(tris) + "\nend\n")
            r = subprocess.run([sys.executable, str(OUTILS / "modele3d" / "vues_modele.py"), str(smd), "--vues", "face",
                                "--gros-plan", "os:tete:profil", "--taille", "128"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run([sys.executable, str(OUTILS / "modele3d" / "controle_modele.py"), str(smd), "--mesures"],
                               capture_output=True, text=True)
            self.assertIn("repère os:tete", r.stdout)
            self.assertIn("h    8.00", r.stdout)
        finally:
            shutil.rmtree(t, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
