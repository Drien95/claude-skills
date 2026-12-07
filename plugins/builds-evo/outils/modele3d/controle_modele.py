"""Contrôle automatique d'un modèle 3D, à chaque version, AVANT de le montrer (leçon du loup, 04/12/2026).

    python controle_modele.py modele.blend|.glb|.gltf|.obj|.fbx|.smd [--cible cible.json] [--avant +X] [--json]

Demande le module Blender `bpy` (pip install bpy, version de Python qu'il exige) ; sans interface.
Mesure par objet maillé (modificateurs appliqués, en coordonnées monde) : triangles, morceaux détachés,
arêtes ouvertes, arêtes à plus de deux faces, normales incohérentes ou retournées (volume négatif) ;
entre objets : faces qui se traversent (BVH, dents dans la lèvre, œil dans la peau).

`cible.json` (la cible fixée avant la v1, voir le skill modele-3d) :
    {"budget_triangles": 5000,                      # total, erreur au-delà
     "budgets": {"Loup_LOD1": 1500},                # par objet, optionnel
     "contacts_permis": [["Oeil_G", "Peau"]],       # paires qui ont le droit de se toucher
     "un_seul_maillage": true,                      # chaque objet = un seul morceau soudé
     "ferme": true,                                 # arêtes ouvertes = erreur (sinon attention)
     "proportions": [                               # rapports mesurés sur la géométrie, pas à l'œil
        {"nom": "garrot / longueur du corps", "num": "R_garrot.h", "den": "R_poitrail~R_fesse.y",
         "valeur": 0.85, "tolerance": 0.08}]}       # écart relatif admis (0.08 = 8 %)

Mesures des proportions : repères = objets vides nommés « R_... » (posés par le script du modèle) ou « os:... »
(os d'un .smd). « A.h » hauteur au-dessus du sol ; « A~B » distance ; « A~B.x » écart sur un axe (x, y, z) ;
« boite.x » taille du modèle entier sur un axe ; « Objet:boite.z » taille d'un objet ; « coupe(y=-8,z>27).x » étendue
sur x des sommets d'une tranche (épaisseurs : thorax, croupe, pattes ; = veut dire à moins de 1 près). Axes après orientation :
avant vers -Y (`--avant`, défaut +X pour un .smd), donc longueur = y, largeur = x, hauteur = z.
`--mesures` affiche tous les repères et leurs hauteurs, pour écrire la table de la cible depuis une réf.

Code de sortie : 0 rien à corriger, 1 erreurs, 2 fichier illisible ou bpy absent.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def mesurer_bmesh(bm):
    """Mesures d'un bmesh triangulé en coordonnées monde."""
    tris = len(bm.faces)
    ouvertes = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    non_manifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    # Normales incohérentes : sur une arête partagée par 2 faces, les deux faces la parcourent en sens inverse.
    incoherentes = 0
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        sens = []
        for f in e.link_faces:
            vs = [v.index for v in f.verts]
            i = vs.index(e.verts[0].index)
            sens.append(vs[(i + 1) % len(vs)] == e.verts[1].index)
        if sens[0] == sens[1]:
            incoherentes += 1
    # Morceaux détachés (composantes connexes par les arêtes).
    vus, morceaux = set(), 0
    for v in bm.verts:
        if v.index in vus:
            continue
        morceaux += 1
        pile = [v]
        vus.add(v.index)
        while pile:
            u = pile.pop()
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in vus:
                    vus.add(w.index)
                    pile.append(w)
    # Volume signé (faces triangulées) : négatif = normales tournées vers l'intérieur.
    volume = 0.0
    for f in bm.faces:
        a, b, c = (v.co for v in f.verts[:3])
        volume += a.dot(b.cross(c)) / 6.0
    return {"triangles": tris, "morceaux": morceaux, "aretes_ouvertes": ouvertes,
            "aretes_non_manifold": non_manifold, "normales_incoherentes": incoherentes,
            "volume": round(volume, 6)}


def evaluer(expr, geo):
    """Valeur d'une expression de mesure. geo : {"reperes": {nom: [x, y, z]}, "boites": {objet: [dx, dy, dz]},
    "boite": [dx, dy, dz], "sol": z}. Pur Python (testé sans bpy)."""
    expr = expr.strip()
    axes = {"x": 0, "y": 1, "z": 2}
    if expr.startswith("coupe(") and ")." in expr:
        # coupe(y=-8,z>27).x : étendue sur x des sommets à |y+8| < 1 et z > 27 (épaisseurs, pas seulement longueurs)
        conds, _, axe = expr[6:].rpartition(").")
        conds = [c.strip() for c in conds.split(",")]
        plan = next((c for c in conds if "=" in c), None)
        if plan and geo.get("aretes"):
            # vraie section : intersections des arêtes avec le plan (un maillage décimé a peu de sommets par tranche)
            a, _, v = plan.partition("=")
            i, v = axes[a.strip()], float(v)
            pts = []
            for nom, som in geo["sommets"].items():
                for e0, e1 in geo["aretes"].get(nom, []):
                    p, q = som[e0], som[e1]
                    if (p[i] - v) * (q[i] - v) <= 0 and p[i] != q[i]:
                        t = (v - p[i]) / (q[i] - p[i])
                        pts.append(tuple(p[k] + t * (q[k] - p[k]) for k in range(3)))
            conds = [c for c in conds if c is not plan]
        else:
            pts = [p for pts in geo.get("sommets", {}).values() for p in pts]
        for c in conds:
            c = c.strip()
            for op in ("=", ">", "<"):
                if op in c:
                    a, _, v = c.partition(op)
                    i, v = axes[a.strip()], float(v)
                    if op == "=":
                        pts = [p for p in pts if abs(p[i] - v) < 1.0]
                    elif op == ">":
                        pts = [p for p in pts if p[i] > v]
                    else:
                        pts = [p for p in pts if p[i] < v]
                    break
            else:
                raise ValueError("condition de coupe inconnue : %s" % c)
        if not pts:
            raise ValueError("coupe vide : %s" % expr)
        vals = [p[axes[axe]] for p in pts]
        return max(vals) - min(vals)
    if expr.startswith("boite."):
        return geo["boite"][axes[expr[-1]]]
    if ":boite." in expr:
        objet, _, axe = expr.rpartition(":boite.")
        return geo["boites"][objet][axes[axe]]
    if "~" in expr:
        a, _, b = expr.partition("~")
        axe = None
        if len(b) > 2 and b[-2] == "." and b[-1] in axes:
            b, axe = b[:-2], b[-1]
        pa, pb = geo["reperes"][a.strip()], geo["reperes"][b.strip()]
        if axe:
            return abs(pa[axes[axe]] - pb[axes[axe]])
        return math.dist(pa, pb)
    if expr.endswith(".h"):
        return geo["reperes"][expr[:-2]][2] - geo["sol"]
    raise ValueError("mesure inconnue : %s" % expr)


def proportions(geo, cible):
    """[(nom, mesuré, visé, écart relatif, ok)] ; une mesure impossible donne mesuré None."""
    lignes = []
    for p in cible.get("proportions", []):
        try:
            den = evaluer(p["den"], geo)
            mesure = evaluer(p["num"], geo) / den if den else None
        except (KeyError, ValueError):
            mesure = None
        vise = p.get("valeur")
        if mesure is None or not vise:
            lignes.append((p.get("nom", p["num"]), mesure, vise, None, False))
            continue
        ecart = mesure / vise - 1
        lignes.append((p.get("nom", p["num"]), mesure, vise, ecart, abs(ecart) <= p.get("tolerance", 0.1)))
    return lignes


def verdict(rapport, cible):
    """Erreurs et attentions d'après le rapport et la cible. Pur Python (testé sans bpy)."""
    erreurs, attentions = [], []
    objets = rapport["objets"]
    total = sum(o["triangles"] for o in objets.values())
    budget = cible.get("budget_triangles")
    if budget and total > budget:
        erreurs.append("budget : %d triangles pour %d prévus" % (total, budget))
    for nom, b in cible.get("budgets", {}).items():
        if nom in objets and objets[nom]["triangles"] > b:
            erreurs.append("budget %s : %d triangles pour %d prévus" % (nom, objets[nom]["triangles"], b))
    for nom, o in sorted(objets.items()):
        if o["normales_incoherentes"]:
            erreurs.append("%s : %d arêtes entre faces de sens opposés (triangles à l'envers, invisibles en jeu)" % (nom, o["normales_incoherentes"]))
        if o["aretes_ouvertes"] == 0 and o["volume"] < 0:
            erreurs.append("%s : normales retournées vers l'intérieur (volume négatif)" % nom)
        if o["aretes_non_manifold"]:
            erreurs.append("%s : %d arêtes à plus de deux faces" % (nom, o["aretes_non_manifold"]))
        if o["morceaux"] > 1:
            msg = "%s : %d morceaux détachés" % (nom, o["morceaux"])
            (erreurs if cible.get("un_seul_maillage") else attentions).append(msg)
        if o["aretes_ouvertes"]:
            msg = "%s : %d arêtes ouvertes (trou ou bord)" % (nom, o["aretes_ouvertes"])
            (erreurs if cible.get("ferme") else attentions).append(msg)
    permis = {frozenset(p) for p in cible.get("contacts_permis", [])}
    for a, b, n in rapport["traversees"]:
        if frozenset((a, b)) not in permis:
            erreurs.append("%s traverse %s : %d paires de faces" % (a, b, n))
    if rapport.get("geo"):
        for nom, mesure, vise, ecart, ok in proportions(rapport["geo"], cible):
            if mesure is None:
                erreurs.append("proportion « %s » : mesure impossible (repère ou objet absent)" % nom)
            elif not ok:
                erreurs.append("proportion « %s » : %.3f pour %.3f visé (%+.0f %%)" % (nom, mesure, vise, ecart * 100))
    return total, erreurs, attentions


def analyser(chemin, avant=None):
    import bpy  # avant bmesh et mathutils, qui viennent avec lui
    import bmesh
    from mathutils.bvhtree import BVHTree
    import charger3d
    charger3d.charger(bpy, chemin)
    charger3d.orienter(bpy, avant or charger3d.avant_par_defaut(chemin))
    objets = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    reperes = {o.name: list(o.matrix_world.translation) for o in bpy.context.scene.objects
               if o.type == "EMPTY" and (o.name.startswith("R_") or o.name.startswith("os:"))}
    dg = bpy.context.evaluated_depsgraph_get()
    mesures, arbres, boites, sommets, aretes = {}, {}, {}, {}, {}
    mini, maxi = [math.inf] * 3, [-math.inf] * 3
    for o in objets:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        ev.to_mesh_clear()
        bm.transform(o.matrix_world)
        cos = [v.co for v in bm.verts]
        sommets[o.name] = [(round(c.x, 3), round(c.y, 3), round(c.z, 3)) for c in cos]
        bm.verts.index_update()
        aretes[o.name] = [(e.verts[0].index, e.verts[1].index) for e in bm.edges]
        if cos:
            lo = [min(c[i] for c in cos) for i in range(3)]
            hi = [max(c[i] for c in cos) for i in range(3)]
            boites[o.name] = [hi[i] - lo[i] for i in range(3)]
            mini = [min(mini[i], lo[i]) for i in range(3)]
            maxi = [max(maxi[i], hi[i]) for i in range(3)]
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.verts.index_update()
        bm.faces.ensure_lookup_table()
        mesures[o.name] = mesurer_bmesh(bm)
        arbres[o.name] = BVHTree.FromBMesh(bm)
        bm.free()
    noms = sorted(arbres)
    traversees = []
    for i, a in enumerate(noms):
        for b in noms[i + 1:]:
            n = len(arbres[a].overlap(arbres[b]))
            if n:
                traversees.append([a, b, n])
    geo = {"reperes": reperes, "boites": boites, "sommets": sommets, "aretes": aretes, "sol": mini[2] if objets else 0.0,
           "boite": [maxi[i] - mini[i] for i in range(3)] if objets else [0, 0, 0]}
    return {"fichier": str(chemin), "objets": mesures, "traversees": traversees, "geo": geo}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("modele", type=Path)
    ap.add_argument("--cible", type=Path)
    ap.add_argument("--json", action="store_true", help="rapport complet en JSON")
    ap.add_argument("--avant", help="+X, -X, +Y ou -Y (défaut : -Y, +X pour un .smd)")
    ap.add_argument("--mesures", action="store_true", help="liste les repères (hauteur, position)")
    a = ap.parse_args(argv)
    try:
        rapport = analyser(a.modele, a.avant)
    except ImportError:
        print("bpy absent : pip install bpy (voir le skill modele-3d)")
        return 2
    except (ValueError, RuntimeError) as e:
        print("illisible : %s" % e)
        return 2
    cible = json.loads(a.cible.read_text(encoding="utf-8")) if a.cible else {}
    total, erreurs, attentions = verdict(rapport, cible)
    rapport.update(total_triangles=total, erreurs=erreurs, attentions=attentions)
    if a.json:
        rapport["geo"].pop("sommets", None)
        rapport["geo"].pop("aretes", None)
        print(json.dumps(rapport, ensure_ascii=False, indent=1))
    else:
        print("%s : %d objets, %d triangles" % (a.modele.name, len(rapport["objets"]), total))
        g = rapport["geo"]
        print("boîte : largeur x %.2f, longueur y %.2f, hauteur z %.2f" % tuple(g["boite"]))
        for nom, mesure, vise, ecart, ok in proportions(g, cible):
            if mesure is not None and vise:
                print("proportion %s : %.3f (visé %.3f, %+.0f %%)%s" % (nom, mesure, vise, ecart * 100, "" if ok else " HORS TOLÉRANCE"))
        if a.mesures:
            for nom, (x, y, z) in sorted(g["reperes"].items(), key=lambda kv: -kv[1][2]):
                print("repère %-22s h %7.2f   x %7.2f  y %7.2f" % (nom, z - g["sol"], x, y))
        for e in erreurs:
            print("ERREUR " + e)
        for t in attentions:
            print("attention " + t)
        if not erreurs:
            print("rien à corriger")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
