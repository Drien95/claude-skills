"""Contrôle automatique d'un modèle 3D, à chaque version, AVANT de le montrer (leçon du loup, 04/12/2026).

    python controle_modele.py modele.blend|.glb|.gltf|.obj|.fbx [--cible cible.json] [--json]

Demande le module Blender `bpy` (pip install bpy, version de Python qu'il exige) ; sans interface.
Mesure par objet maillé (modificateurs appliqués, en coordonnées monde) : triangles, morceaux détachés,
arêtes ouvertes, arêtes à plus de deux faces, normales incohérentes ou retournées (volume négatif) ;
entre objets : faces qui se traversent (BVH, dents dans la lèvre, œil dans la peau).

`cible.json` (la cible fixée avant la v1, voir le skill modele-3d) :
    {"budget_triangles": 5000,                      # total, erreur au-delà
     "budgets": {"Loup_LOD1": 1500},                # par objet, optionnel
     "contacts_permis": [["Oeil_G", "Peau"]],       # paires qui ont le droit de se toucher
     "un_seul_maillage": true,                      # chaque objet = un seul morceau soudé
     "ferme": true}                                 # arêtes ouvertes = erreur (sinon attention)

Code de sortie : 0 rien à corriger, 1 erreurs, 2 fichier illisible ou bpy absent.
"""
import argparse
import json
import sys
from pathlib import Path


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
    return total, erreurs, attentions


def charger(chemin):
    import bpy
    ext = chemin.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(chemin))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(chemin))
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=str(chemin))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(chemin))
        else:
            raise ValueError("format non lu : %s" % ext)
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def analyser(chemin):
    import bpy  # avant bmesh et mathutils, qui viennent avec lui
    import bmesh
    from mathutils.bvhtree import BVHTree
    objets = charger(chemin)
    dg = bpy.context.evaluated_depsgraph_get()
    mesures, arbres = {}, {}
    for o in objets:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        ev.to_mesh_clear()
        bm.transform(o.matrix_world)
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
    return {"fichier": str(chemin), "objets": mesures, "traversees": traversees}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("modele", type=Path)
    ap.add_argument("--cible", type=Path)
    ap.add_argument("--json", action="store_true", help="rapport complet en JSON")
    a = ap.parse_args(argv)
    try:
        rapport = analyser(a.modele)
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
        print(json.dumps(rapport, ensure_ascii=False, indent=1))
    else:
        print("%s : %d objets, %d triangles" % (a.modele.name, len(rapport["objets"]), total))
        for e in erreurs:
            print("ERREUR " + e)
        for t in attentions:
            print("attention " + t)
        if not erreurs:
            print("rien à corriger")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
