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


if __name__ == "__main__":
    unittest.main()
