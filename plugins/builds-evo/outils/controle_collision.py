"""Contrôle collision = visible (règle d'Adrien, 05/12/2026 puis 06/12/2026, aucun écart toléré).

Compare le maillage qu'on VOIT et le maillage de collision d'un décor (sol, chemin, parois basses), axe Z vers le haut
(unités GMod). Deux sens :
  1. depuis le visible : en chaque point échantillonné du dessus visible, la collision doit être à la même hauteur
     (sinon le joueur flotte au-dessus ou s'enfonce dans ce qu'il voit) ;
  2. depuis la collision : en chaque point de la collision, il doit y avoir du visible à la même hauteur
     (sinon mur ou marche invisibles).
Entrée : deux fichiers OBJ (`v x y z` / `f a b c ...`) ou JSON `{"v": [[x,y,z],...], "f": [[i,j,k],...]}` (indices 0).
Usage : python controle_collision.py visible.obj collision.obj [--pas 16] [--tolerance 0.5] [--json rapport.json]
Sortie : écart maximal, part des points en défaut, 10 pires points ; code 1 si un seul point dépasse la tolérance.
La tolérance par défaut (0,5 u) n'est que l'arrondi numérique : ce n'est pas un écart permis.
Bibliothèque standard seulement.
"""
import argparse
import json
import math
import sys


def lire_maillage(chemin):
    """Renvoie (sommets, triangles) depuis un OBJ ou un JSON."""
    with open(chemin, encoding="utf-8") as f:
        texte = f.read()
    if chemin.lower().endswith(".json"):
        d = json.loads(texte)
        v = [tuple(float(c) for c in p) for p in d["v"]]
        faces = [list(map(int, x)) for x in d["f"]]
    else:
        v, faces = [], []
        for ligne in texte.splitlines():
            m = ligne.split()
            if not m:
                continue
            if m[0] == "v":
                v.append((float(m[1]), float(m[2]), float(m[3])))
            elif m[0] == "f":
                faces.append([int(x.split("/")[0]) - 1 for x in m[1:]])
    tris = []
    for f in faces:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
    return v, tris


class Grille:
    """Index 2D (x, y) des triangles pour trouver vite ceux qui couvrent un point."""

    def __init__(self, v, tris, cellule=64.0):
        self.v, self.tris, self.c, self.cases = v, tris, cellule, {}
        for t in tris:
            xs = [v[i][0] for i in t]
            ys = [v[i][1] for i in t]
            for gx in range(int(math.floor(min(xs) / cellule)), int(math.floor(max(xs) / cellule)) + 1):
                for gy in range(int(math.floor(min(ys) / cellule)), int(math.floor(max(ys) / cellule)) + 1):
                    self.cases.setdefault((gx, gy), []).append(t)

    def hauteurs(self, x, y):
        """Toutes les hauteurs z des triangles non verticaux au-dessus ou au-dessous de (x, y)."""
        out = []
        for t in self.cases.get((int(math.floor(x / self.c)), int(math.floor(y / self.c))), ()):
            a, b, c = (self.v[i] for i in t)
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-9:
                continue  # triangle vertical : pas un dessus
            l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
            l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-7:
                out.append(l1 * a[2] + l2 * b[2] + l3 * c[2])
        return out


def dessus(v, tris):
    """Triangles tournés vers le haut (normale z > 0,2) : ce sur quoi on marche."""
    garde = []
    for t in tris:
        a, b, c = (v[i] for i in t)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        wx, wy, wz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
        n = math.sqrt(nx * nx + ny * ny + nz * nz)
        if n > 1e-9 and nz / n > 0.2:
            garde.append(t)
    return garde


def echantillons(v, tris, pas):
    """Points répartis sur les triangles, à peu près un tous les `pas` unités, plus les sommets."""
    pts = []
    for t in tris:
        a, b, c = (v[i] for i in t)
        cote = max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
        n = max(1, int(math.ceil(cote / pas)))
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, w = i / n, j / n
                s = 1 - u - w
                pts.append((s * a[0] + u * b[0] + w * c[0], s * a[1] + u * b[1] + w * c[1], s * a[2] + u * b[2] + w * c[2]))
    return pts


def ecarts(source_v, source_t, cible, pas):
    """Pour chaque point du dessus de la source : écart à la hauteur la plus proche de la cible (inf si rien)."""
    res = []
    for p in echantillons(source_v, dessus(source_v, source_t), pas):
        hs = cible.hauteurs(p[0], p[1])
        e = min((abs(h - p[2]) for h in hs), default=math.inf)
        res.append((e, p))
    return res


def controler(visible, collision, pas=16.0, tolerance=0.5):
    vv, vt = visible
    cv, ct = collision
    gc = Grille(cv, dessus(cv, ct))
    gv = Grille(vv, dessus(vv, vt))
    rapport = {}
    for nom, src, cible in (("visible_vers_collision", (vv, vt), gc), ("collision_vers_visible", (cv, ct), gv)):
        e = ecarts(src[0], src[1], cible, pas)
        mauvais = [x for x in e if x[0] > tolerance]
        finis = [x[0] for x in e if math.isfinite(x[0])]
        rapport[nom] = {
            "points": len(e),
            "en_defaut": len(mauvais),
            "part_en_defaut": round(len(mauvais) / len(e), 4) if e else 0.0,
            "sans_rien": sum(1 for x in e if not math.isfinite(x[0])),
            "ecart_max": round(max(finis), 2) if finis else None,
            "pires": [{"ecart": (round(x[0], 2) if math.isfinite(x[0]) else "rien"), "x": round(x[1][0], 1),
                       "y": round(x[1][1], 1), "z": round(x[1][2], 1)}
                      for x in sorted(mauvais, key=lambda x: -x[0] if math.isfinite(x[0]) else -1e18)[:10]],
        }
    rapport["ok"] = all(rapport[k]["en_defaut"] == 0 for k in ("visible_vers_collision", "collision_vers_visible"))
    rapport["tolerance"] = tolerance
    return rapport


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("visible")
    ap.add_argument("collision")
    ap.add_argument("--pas", type=float, default=16.0, help="espacement des points de contrôle (u)")
    ap.add_argument("--tolerance", type=float, default=0.5, help="arrondi numérique (u), pas un écart permis")
    ap.add_argument("--json", help="écrire le rapport complet ici")
    a = ap.parse_args(argv)
    r = controler(lire_maillage(a.visible), lire_maillage(a.collision), a.pas, a.tolerance)
    for k in ("visible_vers_collision", "collision_vers_visible"):
        s = r[k]
        print(f"{k} : {s['en_defaut']}/{s['points']} points en défaut ({s['part_en_defaut']*100:.1f} %), "
              f"écart max {s['ecart_max']} u, {s['sans_rien']} sans rien en face")
        for p in s["pires"][:5]:
            print(f"   écart {p['ecart']} à ({p['x']}, {p['y']}, {p['z']})")
    print("OK : la collision suit exactement le visible" if r["ok"] else "REFUS : collision et visible diffèrent")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
