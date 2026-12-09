"""Tests des outils VFX (lib Lua vfx_evo, vfx.py) : python -m unittest discover -s tests
Les tests qui font tourner le Lua demandent le paquet lupa (pip install lupa) ; sans lui ils sont sautés."""
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1] / "plugins" / "builds-evo"
VFX = RACINE / "outils" / "vfx"
sys.path.insert(0, str(VFX))
sys.path.insert(0, str(RACINE / "hooks"))
LUPA = importlib.util.find_spec("lupa") is not None


def park_miller(graine, n):
    s = (graine % 2147483646) + 1
    out = []
    for _ in range(n):
        s = (s * 16807) % 2147483647
        out.append((s - 1) / 2147483646)
    return out


@unittest.skipUnless(LUPA, "lupa absent")
class Noyau(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import vfx
        cls.vfx = vfx
        cls.L = vfx.runtime()
        cls.N, cls.rec = vfx.charger_noyau(cls.L)

    def test_hasard_identique_a_python(self):
        f = self.N.alea(1234)
        self.assertEqual([f() for _ in range(5)], park_miller(1234, 5))

    def test_roches_faces_sortantes(self):
        for eclat, nb in ((False, 20), (True, 8)):
            F = self.vfx.en_python(self.N.roche(77, eclat))
            self.assertEqual(len(F["f"]), nb)
            for a, b, c in F["f"]:
                A, B, C = F["v"][a - 1], F["v"][b - 1], F["v"][c - 1]
                u = [B[i] - A[i] for i in range(3)]
                w = [C[i] - A[i] for i in range(3)]
                n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
                centre = [A[i] + B[i] + C[i] for i in range(3)]
                self.assertGreater(sum(n[i] * centre[i] for i in range(3)), 0)

    def test_cratere_solides_sains(self):
        """Cratère v4 : chaque plaque, dalle et caillou est fermé, cohérent, normales sortantes ; enterré avant l'explosion."""
        G = self.N.cratere(self.rec, 5)
        Fo = self.N.formes
        Gp = self.vfx.en_python(G)
        self.assertGreater(len([s for s in Gp["solides"] if s["sorte"] == "plaque"]), 20)
        self.assertEqual(len([s for s in Gp["solides"] if s["sorte"] == "dalle"]), self.rec["cratere"]["dalles"]["nombre"])
        for i in range(1, len(Gp["solides"]) + 1):
            b = self.vfx.en_python(Fo.bilan(G["solides"][i]))
            self.assertEqual(b["aretes_incoherentes"], 0, Gp["solides"][i - 1]["sorte"])
            self.assertGreater(b["volume"], 0)
        tE = self.rec["temps"]["anticipation"]
        avant = self.vfx.en_python(self.N.cratereEtat(self.rec, G, 0.1, tE, None))
        for s, (ang, dz) in zip(Gp["solides"], avant):
            self.assertLessEqual(dz, -s["profond"] + 0.5)          # rien ne dépasse du sol avant l'explosion
        pose = self.vfx.en_python(self.N.cratereEtat(self.rec, G, tE + 1.5, tE, None))
        dalles = [e for s, e in zip(Gp["solides"], pose) if s["sorte"] == "dalle"]
        self.assertTrue(all(abs(dz) < 0.01 and ang > 0 for ang, dz in dalles))   # sorties et penchées vers l'extérieur

    def test_formes_du_generateur(self):
        import argparse
        with tempfile.TemporaryDirectory() as d:
            for sorte in ("roche", "eclat", "dalle", "anneau", "lame", "plaques"):
                a = argparse.Namespace(sorte=sorte, graine=3, largeur=18, hauteur=60, pointe=[0.5, 0.8], nombre=10, rayon=60,
                                       longueur=30, epaisseur=6, courbe=20, sortie=str(Path(d) / (sorte + ".obj")))
                self.assertEqual(self.vfx.cmd_formes(a), 0, sorte)
                self.assertTrue((Path(d) / (sorte + ".obj")).read_text().startswith("# vfx_evo"))

    def test_phases_et_fin(self):
        T = self.vfx.en_python(self.rec["temps"])
        tFin = T["anticipation"] + T["explosion"] + 2
        avant = self.vfx.en_python(self.N.eveil(self.rec, 0.2, tFin, 5))
        self.assertEqual(avant["phase"], "anticipation")
        self.assertEqual(avant["pilier"]["hauteur"], 0)
        tenue = self.vfx.en_python(self.N.eveil(self.rec, 1.5, tFin, 5))
        self.assertEqual(tenue["phase"], "tenue")
        self.assertGreater(tenue["pilier"]["hauteur"], 400)
        self.assertEqual(len(tenue["roches"]), self.rec["roches"]["nombre"])
        self.assertIsNone(self.N.eveil(self.rec, tFin + T["fin"] + 0.01, tFin, 5))

    def test_aucun_nan_sur_la_duree(self):
        T = self.vfx.en_python(self.rec["temps"])
        tFin = T["anticipation"] + T["explosion"] + 1
        t = 0.0
        while t < tFin + T["fin"]:
            S = self.vfx.en_python(self.N.eveil(self.rec, t, tFin, 9))
            txt = json.dumps(S)
            self.assertNotIn("NaN", txt)
            self.assertNotIn("Infinity", txt)
            t += 1 / 30

    def test_peinture_dans_la_toile(self):
        tex = self.rec["texture"]
        tris = self.vfx.en_python(self.N.peindrePilier(tex, self.L.table(255, 40, 36)))
        self.assertGreater(len(tris), 100)
        for t in tris:
            self.assertTrue(all(0 <= c <= 255 for c in t[6:10]))


@unittest.skipUnless(LUPA, "lupa absent")
class Controle(unittest.TestCase):
    def lancer(self, dossier):
        r = subprocess.run([sys.executable, str(VFX / "vfx.py"), "controler", "--lua", str(dossier), "--json"], capture_output=True, timeout=120)
        return r.returncode, json.loads(r.stdout.decode("utf-8"))

    def test_lib_livree_passe(self):
        code, rep = self.lancer(VFX / "lua")
        self.assertEqual(code, 0, rep["fautes"])
        self.assertEqual(len(rep["scenarios"]), 6)
        for s in rep["scenarios"]:
            self.assertLessEqual(s["dessins_max"], 40)
            self.assertEqual(s["hooks_fin"], 0)

    def copie(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        shutil.copytree(VFX / "lua", d / "lua")
        return d / "lua"

    def test_maillage_faux_detecte(self):
        lua = self.copie()
        f = lua / "vfx_evo" / "cl_vfx_evo.lua"
        f.write_text(f.read_text(encoding="utf-8").replace("mesh.Begin(quads and MATERIAL_QUADS or MATERIAL_TRIANGLES, n)",
                                                           "mesh.Begin(quads and MATERIAL_QUADS or MATERIAL_TRIANGLES, n + 1)"), encoding="utf-8")
        code, rep = self.lancer(lua)
        self.assertEqual(code, 1)
        self.assertTrue(any("sommets annoncés" in x for x in rep["fautes"]))

    def test_pochoir_oublie_detecte(self):
        lua = self.copie()
        f = lua / "vfx_evo" / "cl_vfx_evo.lua"
        f.write_text(f.read_text(encoding="utf-8").replace("  render.SetStencilEnable(false)\nend", "end"), encoding="utf-8")
        code, rep = self.lancer(lua)
        self.assertEqual(code, 1)
        self.assertTrue(any("pochoir" in x for x in rep["fautes"]))

    def test_materiau_sans_version_refuse(self):
        lua = self.copie()
        f = lua / "vfx_evo" / "cl_vfx_evo.lua"
        f.write_text(f.read_text(encoding="utf-8").replace('"vfx_evo_add_v1"', '"vfx_evo_add"'), encoding="utf-8")
        code, rep = self.lancer(lua)
        self.assertEqual(code, 1)
        self.assertTrue(any("sans version" in x for x in rep["fautes"]))

    def test_apercu_genere(self):
        import vfx
        D = vfx.donnees_apercu("violet", 1.0, 42)
        self.assertEqual(D["couleur"], [170, 70, 255])
        self.assertGreater(len(D["images"]), 30)
        self.assertTrue(D["texPilier"].startswith("data:image/png;base64,"))
        self.assertIn("/*DONNEES*/null", (VFX / "apercu_modele.html").read_text(encoding="utf-8"))


class HookVfx(unittest.TestCase):
    def test_avertissements(self):
        import garde_lua
        self.assertTrue(garde_lua.avertissements_vfx('local m = CreateMaterial("aura", "UnlitGeneric", {})'))
        self.assertFalse(garde_lua.avertissements_vfx('local m = CreateMaterial("aura_v3", "UnlitGeneric", {})'))
        self.assertTrue(garde_lua.avertissements_vfx('GetRenderTargetEx("rt_aura", 256, 256)'))
        self.assertTrue(garde_lua.avertissements_vfx('m:SetFloat("$alphatestreference", x)'))
        self.assertTrue(garde_lua.avertissements_vfx('halo.Add({ply}, Color(255,0,0))'))
        self.assertFalse(garde_lua.avertissements_vfx('-- halo.Add est trop cher'))


if __name__ == "__main__":
    unittest.main()
