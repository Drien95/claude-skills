"""Tests du contrôle de modèle 3D (outils/modele3d/controle_modele.py).
Le verdict est testé en pur Python ; l'analyse d'un vrai fichier demande bpy (pip install bpy), sinon sautée."""
import importlib.util
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

OUTIL = Path(__file__).resolve().parents[1] / "plugins" / "builds-evo" / "outils" / "modele3d"
sys.path.insert(0, str(OUTIL))
import controle_modele as cm  # noqa: E402

BPY = importlib.util.find_spec("bpy") is not None


def objet(**k):
    o = {"triangles": 100, "morceaux": 1, "aretes_ouvertes": 0, "aretes_non_manifold": 0,
         "normales_incoherentes": 0, "volume": 1.0}
    o.update(k)
    return o


class Verdict(unittest.TestCase):
    def test_propre(self):
        total, err, att = cm.verdict({"objets": {"Peau": objet()}, "traversees": []}, {"budget_triangles": 5000})
        self.assertEqual((total, err, att), (100, [], []))

    def test_budget_total_et_par_objet(self):
        r = {"objets": {"Loup": objet(triangles=4000), "LOD": objet(triangles=1600)}, "traversees": []}
        _, err, _ = cm.verdict(r, {"budget_triangles": 5000, "budgets": {"LOD": 1500}})
        self.assertEqual(len(err), 2)

    def test_traversee_permise_ou_non(self):
        r = {"objets": {"Dent": objet(), "Peau": objet(), "Oeil": objet()},
             "traversees": [["Dent", "Peau", 12], ["Oeil", "Peau", 3]]}
        _, err, _ = cm.verdict(r, {"contacts_permis": [["Peau", "Oeil"]]})
        self.assertEqual(err, ["Dent traverse Peau : 12 paires de faces"])

    def test_normales(self):
        r = {"objets": {"A": objet(normales_incoherentes=4), "B": objet(volume=-2.0)}, "traversees": []}
        _, err, _ = cm.verdict(r, {})
        self.assertEqual(len(err), 2)

    def test_volume_negatif_ignore_si_ouvert(self):
        r = {"objets": {"A": objet(volume=-2.0, aretes_ouvertes=8)}, "traversees": []}
        _, err, att = cm.verdict(r, {})
        self.assertEqual(err, [])
        self.assertEqual(len(att), 1)

    def test_morceaux_selon_cible(self):
        r = {"objets": {"A": objet(morceaux=3)}, "traversees": []}
        self.assertEqual(len(cm.verdict(r, {})[2]), 1)
        self.assertEqual(len(cm.verdict(r, {"un_seul_maillage": True})[1]), 1)


@unittest.skipUnless(BPY, "bpy absent")
class Analyse(unittest.TestCase):
    def test_dent_qui_traverse_et_normales_retournees(self):
        with tempfile.TemporaryDirectory() as d:
            blend = Path(d) / "m.blend"
            fab = textwrap.dedent("""
                import bpy, sys
                bpy.ops.wm.read_factory_settings(use_empty=True)
                bpy.ops.mesh.primitive_cube_add(size=2); bpy.context.object.name = "Peau"
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(1, 0, 0)); bpy.context.object.name = "Dent"
                bpy.ops.mesh.primitive_ico_sphere_add(radius=0.3, location=(5, 0, 0)); bpy.context.object.name = "Inverse"
                bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")
                bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
            """)
            subprocess.run([sys.executable, "-c", fab, str(blend)], check=True, capture_output=True)
            r = cm.analyser(blend)
            self.assertEqual(r["objets"]["Peau"]["triangles"], 12)
            self.assertEqual([t[:2] for t in r["traversees"]], [["Dent", "Peau"]])
            _, err, _ = cm.verdict(r, {})
            self.assertTrue(any("Inverse" in e and "retournées" in e for e in err))



import charger3d  # noqa: E402

SMD = """version 1
nodes
0 "racine" -1
1 "bassin" 0
2 "tete" 1
end
skeleton
time 0
0 0 0 0 0 0 0
1 -10 0 30 0 0 0
2 25 0 10 0 0 1.5707963
time 1
0 0 0 99 0 0 0
end
triangles
peau
1 0 0 0 0 0 1 0.1 0.2 0
1 1 0 0 0 0 1 0.3 0.2 0
1 0 1 0 0 0 1 0.1 0.4 0
end
"""


class Smd(unittest.TestCase):
    def test_lecture_et_os(self):
        noeuds, pose, tris = charger3d.lire_smd(SMD)
        self.assertEqual(noeuds[2], ("tete", 1))
        self.assertEqual(pose[0][2], 0.0)  # l'image 1 n'écrase pas la pose de repos
        self.assertEqual(len(tris), 1)
        self.assertEqual(tris[0][0], "peau")
        self.assertEqual(tris[0][1][1], ((1.0, 0.0, 0.0), (0.3, 0.2)))
        pos = charger3d.positions_os(noeuds, pose)
        self.assertAlmostEqual(pos["tete"][0], 15.0)
        self.assertAlmostEqual(pos["tete"][2], 40.0)

    def test_rotation_du_parent_appliquee(self):
        noeuds = {0: ("a", -1), 1: ("b", 0)}
        pose = {0: (0, 0, 0, 0, 0, 1.5707963), 1: (10, 0, 0, 0, 0, 0)}
        b = charger3d.positions_os(noeuds, pose)["b"]
        self.assertAlmostEqual(b[0], 0.0, places=5)
        self.assertAlmostEqual(b[1], 10.0, places=5)


GEO = {"reperes": {"R_garrot": [0, -10, 40], "R_fesse": [0, 20, 35], "R_poitrail": [0, -14, 30]},
       "boites": {"Tete": [8, 12, 9]}, "boite": [18, 75, 60], "sol": 2.0}


class Proportions(unittest.TestCase):
    def test_expressions(self):
        self.assertAlmostEqual(cm.evaluer("R_garrot.h", GEO), 38.0)
        self.assertAlmostEqual(cm.evaluer("R_poitrail~R_fesse.y", GEO), 34.0)
        self.assertAlmostEqual(cm.evaluer("R_garrot~R_fesse", GEO), (30 ** 2 + 5 ** 2) ** 0.5)
        self.assertEqual(cm.evaluer("boite.y", GEO), 75)
        self.assertEqual(cm.evaluer("Tete:boite.z", GEO), 9)
        with self.assertRaises(ValueError):
            cm.evaluer("n'importe quoi", GEO)
        g = dict(GEO, sommets={"Corps": [(-7, -8, 30), (7, -8.5, 30), (9, -8, 20), (0, 5, 30)]})
        self.assertEqual(cm.evaluer("coupe(y=-8,z>25).x", g), 14)
        self.assertEqual(cm.evaluer("coupe(y=-8).x", g), 16)
        with self.assertRaises(ValueError):
            cm.evaluer("coupe(y=50).x", g)
        # section vraie par les arêtes : un carré coupé en son milieu, sans sommet dans la tranche
        g2 = dict(GEO, sommets={"C": [(-5, -10, 30), (5, -10, 30), (5, 10, 30), (-5, 10, 30)]},
                  aretes={"C": [(0, 1), (1, 2), (2, 3), (3, 0)]})
        self.assertAlmostEqual(cm.evaluer("coupe(y=0).x", g2), 10)

    def test_verdict_proportions(self):
        cible = {"proportions": [
            {"nom": "garrot/corps", "num": "R_garrot.h", "den": "R_poitrail~R_fesse.y", "valeur": 1.1, "tolerance": 0.05},
            {"nom": "tete", "num": "Tete:boite.y", "den": "boite.y", "valeur": 0.16},
            {"nom": "absent", "num": "R_oreille.h", "den": "boite.z", "valeur": 0.8},
            {"nom": "trop long", "num": "boite.y", "den": "boite.z", "valeur": 1.0, "tolerance": 0.1}]}
        r = {"objets": {}, "traversees": [], "geo": GEO}
        _, err, _ = cm.verdict(r, cible)
        # garrot/corps : 38/34 = 1,118, +1,6 % (dans les 5 %) ; tête : pile ; absent et trop long : erreurs
        self.assertEqual(len(err), 2)
        self.assertIn("mesure impossible", err[0])
        self.assertIn("+25 %", err[1])

if __name__ == "__main__":
    unittest.main()