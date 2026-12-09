"""Tests de outils/controle_collision.py (collision = visible, aucun écart)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugins", "builds-evo", "outils"))
import controle_collision as cc  # noqa: E402


def sol(z_de=lambda x, y: 0.0, n=4, taille=256.0):
    """Grille n x n de quads coupés en triangles, hauteur z_de(x, y)."""
    v, f = [], []
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = i * taille / n, j * taille / n
            v.append((x, y, z_de(x, y)))
    for i in range(n):
        for j in range(n):
            a, b, c, d = i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1
            f += [(a, b, c), (a, c, d)]
    return v, f


class TestControleCollision(unittest.TestCase):
    def test_identiques_ok(self):
        m = sol(lambda x, y: 0.1 * x)
        r = cc.controler(m, m)
        self.assertTrue(r["ok"])
        self.assertEqual(r["visible_vers_collision"]["ecart_max"], 0.0)

    def test_collision_plus_haute_refusee(self):
        r = cc.controler(sol(), sol(lambda x, y: 4.0))
        self.assertFalse(r["ok"])
        self.assertAlmostEqual(r["visible_vers_collision"]["ecart_max"], 4.0, places=3)

    def test_bosse_visible_sans_collision(self):
        # le visible a une bosse que la collision (plate) ne suit pas : le joueur s'y enfoncerait
        bosse = sol(lambda x, y: 20.0 if (x, y) == (128.0, 128.0) else 0.0)
        r = cc.controler(bosse, sol())
        self.assertFalse(r["ok"])
        self.assertGreater(r["visible_vers_collision"]["en_defaut"], 0)

    def test_collision_sans_visible(self):
        # une collision plus grande que le visible = sol invisible
        r = cc.controler(sol(taille=128.0), sol(taille=256.0))
        self.assertFalse(r["ok"])
        self.assertGreater(r["collision_vers_visible"]["sans_rien"], 0)
        self.assertEqual(r["visible_vers_collision"]["en_defaut"], 0)

    def test_lecture_obj_et_json_et_main(self):
        v, f = sol(lambda x, y: 2.0)
        with tempfile.TemporaryDirectory() as d:
            obj = os.path.join(d, "vis.obj")
            with open(obj, "w", encoding="utf-8") as fh:
                fh.write("".join(f"v {x} {y} {z}\n" for x, y, z in v))
                fh.write("".join(f"f {a+1} {b+1} {c+1}\n" for a, b, c in f))
            js = os.path.join(d, "col.json")
            with open(js, "w", encoding="utf-8") as fh:
                json.dump({"v": v, "f": f}, fh)
            rap = os.path.join(d, "r.json")
            self.assertEqual(cc.main([obj, js, "--json", rap]), 0)
            self.assertTrue(json.load(open(rap, encoding="utf-8"))["ok"])
            js2 = os.path.join(d, "col2.json")
            with open(js2, "w", encoding="utf-8") as fh:
                json.dump({"v": [(x, y, z + 3) for x, y, z in v], "f": f}, fh)
            self.assertEqual(cc.main([obj, js2]), 1)


if __name__ == "__main__":
    unittest.main()
