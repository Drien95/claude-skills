"""Texture en aplats du loup d'essai (DA manga des loups d'Iker) + export.

    python texture.py loup_v06.blend [--taille 1024]

1. Couleur par face, d'après la pièce, la normale (lumière cuite en 3 tons nets, pas de dégradé) et des masques
   (lignes de flamme du dos qui se divisent en trois, chaussettes vives, sourcils, gueule, yeux, crocs).
2. Toutes les pièces réunies en UN maillage « loup », UV dépliées (projection intelligente), faces peintes
   dans l'image (une couleur pleine par face : facettes franches comme la réf).
3. Sorties : <nom>_tex.blend (texturé), <nom>.glb, <nom>_couleur.png, <nom>_lod.glb (≤ 1 500 triangles).
Palette : note OPTIMUS « DA manga des loups d'Iker » (bleus encre, nuit, moyen, vif, liseré ; yeux rouges).
"""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ENCRE = (3, 6, 18)
NUIT = (10, 40, 122)
MOYEN = (26, 112, 232)
VIF = (74, 188, 255)
LISERE = (205, 244, 255)
ROUGE_OEIL = (230, 32, 40)
GUEULE = (110, 18, 34)
DENT = (236, 240, 246)
LUMIERE = Vector((0.42, -0.3, 0.86)).normalized()   # clé : haut, côté profil (+x), un peu devant : 3 tons lisibles


def ton(n, clair=VIF, moyen=MOYEN, ombre=NUIT, seuils=(0.8, 0.12)):
    d = n.dot(LUMIERE)
    return clair if d > seuils[0] else (moyen if d > seuils[1] else ombre)


def trait(dist, fin=0.45, large=1.0):
    """Trait de flamme : coeur clair, bord vif."""
    if dist < fin:
        return LISERE
    if dist < large:
        return VIF
    return None


def flamme_dos(c, n):
    """Lignes claires du dos : échine fine qui se divise en trois vers les épaules (trident), anneau sur la croupe,
    traits qui descendent sur l'épaule et la cuisse (comme les lignes de flamme de la réf)."""
    import math
    if n.z > 0.3 and c.z > 33:
        if -7 <= c.y <= 19:
            t = trait(abs(c.x))
            if t:
                return t
        if -16 <= c.y < -7:
            for centre in (0.0, 1.0, -1.0):
                t = trait(abs(c.x - centre * (-7 - c.y) * 0.6))
                if t:
                    return t
        r = math.hypot(c.x, c.y - 13.0)               # anneau sur la croupe
        t = trait(abs(r - 3.8), 0.35, 0.8)
        if t:
            return t
    if abs(n.x) > 0.45 and 20 < c.z < 36:            # traits courbes sur l'épaule et la cuisse
        cote = abs(c.x)
        for cy, cz, rr in ((-13.0, 31.0, 4.2), (14.5, 30.0, 5.0)):
            d = abs(math.hypot(c.y - cy, (c.z - cz) * 1.2) - rr)
            if cote > 3.0:
                t = trait(d, 0.3, 0.75)
                if t:
                    return t
    return None


NOMS = ["Corps", "Tete", "Machoire", "Queue", "Oreilles", "Yeux", "Nez", "Crocs", "Griffes", "Collerette"]


def traits_pixels(piece, P, n):
    """Traits de flamme calculés au pixel (numpy) : (masque, couleurs) ou None. Base = aplat de la face."""
    import numpy as np
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    if piece == "Tete":
        # yeux peints sous l'arcade : amande rouge sans pupille cerclée d'encre, sourcil d'encre au-dessus
        col = np.zeros(P.shape)
        masque = np.zeros(x.shape, dtype=bool)
        cote = np.abs(x) > 1.8
        # amande étroite et inclinée (regard mauvais), pas un rond de dessin animé
        d = np.hypot((y + 29.1) / 1.6, (z - 45.35 - (y + 29.1) * 0.22) / 0.5)
        sourcil = cote & (np.abs(z - (46.45 + (y + 29.0) * 0.18)) < 0.32) & (y > -30.6) & (y < -27.2)
        anneau = cote & (d < 1.3)
        oeil = cote & (d < 1.0)
        for m, c in ((sourcil, ENCRE), (anneau, ENCRE), (oeil, ROUGE_OEIL)):
            col[m] = c
            masque |= m
        return (masque, col) if masque.any() else None
    if piece != "Corps":
        return None
    dist = np.full(x.shape, 99.0)
    if n.z > -0.05:
        dos = (z > 32.5) & ((n.z > 0.2) | (np.abs(x) < 3.2))   # visible de profil et de dos
        d = np.where(dos & (y >= -19) & (y <= 9), np.abs(x), 99.0)          # échine continue, de la nuque aux reins
        for centre in (0.0, 1.0, -1.0):                                       # se divise en trois sur la croupe
            d = np.minimum(d, np.where(dos & (y > 9) & (y <= 20), np.abs(x - centre * (y - 9) * 0.55), 99.0))
        d = np.minimum(d, np.where(dos, np.abs(np.hypot(x, (y + 9.0) * 0.9) - 3.0), 99.0))   # anneau au garrot
        dist = np.minimum(dist, d)
    if abs(n.x) > 0.35:                                                       # une ligne par flanc, épaule à cuisse
        flanc = (np.abs(x) > 3.0) & (y > -16) & (y < 18)
        zl = 34.5 + 1.6 * np.sin((y + 16) / 34 * 3.1416)                     # suit la ligne du dos
        d = np.where(flanc, np.abs(z - zl), 99.0)
        dist = np.minimum(dist, d)
        # traits qui descendent devant les pattes avant et derrière les pattes arrière
        av = (y < -5) & (z < 26) & (z > 8)
        d = np.where(av & (n.y < -0.25), np.abs(x - np.sign(x) * 4.4), 99.0)
        ar = (y > 5) & (z < 24) & (z > 8)
        d = np.minimum(d, np.where(ar & (n.y > 0.25), np.abs(x - np.sign(x) * 4.2), 99.0))
        dist = np.minimum(dist, d)
    masque = dist < 1.5
    if not masque.any():
        return None
    col = np.where((dist < 0.75)[..., None], np.array(LISERE), np.array(VIF)).astype(float)
    return masque, col


def couleur(piece, c, n):
    if piece == "Yeux":
        return ROUGE_OEIL
    if piece == "Crocs":
        return DENT
    if piece in ("Griffes", "Nez"):
        return ENCRE
    if piece == "Collerette":
        return ton(n, clair=NUIT, moyen=NUIT, ombre=ENCRE)
    if piece == "Machoire":
        return GUEULE if n.z > 0.25 else ton(n)
    if piece == "Tete":
        if n.z < -0.4 and c.y < -27 and c.z > 39:      # palais visible gueule ouverte
            return GUEULE
        if c.y < -37.2 and c.z > 41.4:
            return ENCRE                                  # truffe
        return ton(n)
    if piece == "Oreilles":
        return NUIT if n.y < -0.45 else ton(n)
    if piece == "Queue":                               # flamme : bleu en bas, vif, pointes blanc bleuté
        if c.z > 57 or (c.y > 32.5 and c.z > 48):
            return LISERE
        if c.z > 47 or c.y > 30:
            return VIF
        return ton(n)
    # Corps (les traits de flamme sont peints au pixel)
    if c.z < 7.5:
        return VIF if n.dot(LUMIERE) > -0.1 else MOYEN    # chaussettes vives
    if n.z < -0.55:
        return NUIT                                       # ventre et dessous en ombre franche
    return ton(n)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("modele")
    ap.add_argument("--taille", type=int, default=1024)
    x = ap.parse_args(argv)
    from PIL import Image
    src = Path(x.modele).resolve()
    nom = src.stem
    bpy.ops.wm.open_mainfile(filepath=str(src))
    pieces = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    # 1. couleur par face, gardée dans un attribut (survit à la jointure)
    for o in pieces:
        me = o.data
        att = me.attributes.new("couleur_face", "BYTE_COLOR", "FACE")
        pf = me.attributes.new("piece_face", "INT", "FACE")
        for p in me.polygons:
            pf.data[p.index].value = NOMS.index(o.name) if o.name in NOMS else 0
        mw = o.matrix_world
        rot = mw.to_3x3()
        for p in me.polygons:
            c = mw @ p.center
            n = (rot @ p.normal).normalized()
            r, g, b = couleur(o.name, c, n)
            att.data[p.index].color = (r / 255, g / 255, b / 255, 1.0)
    # 2. un seul maillage, UV dépliées
    for o in pieces:
        o.select_set(True)
    corps = bpy.data.objects["Corps"]
    bpy.context.view_layer.objects.active = corps
    bpy.ops.object.join()
    loup = bpy.context.active_object
    loup.name = loup.data.name = "loup"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = loup.data
    uv = me.uv_layers.active.data
    att = me.attributes["couleur_face"]
    T = x.taille
    import numpy as np
    img = np.zeros((T, T, 3), dtype=np.uint8)
    img[:] = MOYEN
    pieces_face = me.attributes["piece_face"].data if "piece_face" in me.attributes else None
    for p in me.polygons:
        boucles = list(p.loop_indices)
        base = np.array(att.data[p.index].color[:3]) * 255
        piece = NOMS[pieces_face[p.index].value] if pieces_face else "Corps"
        n = p.normal
        for k in range(1, len(boucles) - 1):          # éventail de triangles
            ids = (boucles[0], boucles[k], boucles[k + 1])
            uvs = np.array([[uv[i].uv.x * T, (1 - uv[i].uv.y) * T] for i in ids])
            pts = np.array([list(me.vertices[me.loops[i].vertex_index].co) for i in ids])
            x0, y0 = np.floor(uvs.min(0)).astype(int) - 1
            x1, y1 = np.ceil(uvs.max(0)).astype(int) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, T - 1), min(y1, T - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a, b, c = uvs
            m = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
            if abs(np.linalg.det(m)) < 1e-9:
                continue
            inv = np.linalg.inv(m)
            d = np.stack([gx - a[0], gy - a[1]], -1) @ inv.T
            l1, l2 = d[..., 0], d[..., 1]
            l0 = 1 - l1 - l2
            dedans = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)   # un peu de bavure aux coutures
            if not dedans.any():
                continue
            P = l0[..., None] * pts[0] + l1[..., None] * pts[1] + l2[..., None] * pts[2]
            couleurs = np.broadcast_to(base, P.shape).copy()
            traits = traits_pixels(piece, P, n)
            if traits is not None:
                masque, col = traits
                couleurs[masque] = col[masque]
            ys, xs = np.nonzero(dedans)
            img[ys + y0, xs + x0] = couleurs[ys, xs].astype(np.uint8)
    img = Image.fromarray(img, "RGB")
    png = src.with_name(nom + "_couleur.png")
    img.save(png)
    # 3. matériau texturé, sauvegardes et export
    me.attributes.remove(me.attributes["couleur_face"])
    me.attributes.remove(me.attributes["piece_face"])
    mat = bpy.data.materials.new("loup")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(png))
    tex.interpolation = "Closest"
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.clear()
    me.materials.append(mat)
    for e in [o for o in bpy.context.scene.objects if o.type == "EMPTY"]:
        pass  # repères gardés dans le .blend texturé (contrôle)
    bpy.ops.wm.save_as_mainfile(filepath=str(src.with_name(nom + "_tex.blend")))
    bpy.ops.export_scene.gltf(filepath=str(src.with_name(nom + ".glb")), use_selection=False)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    lod = loup.modifiers.new("lod", "DECIMATE")
    lod.ratio = min(1.0, 1450 / tris)
    bpy.context.view_layer.objects.active = loup
    bpy.ops.object.modifier_apply(modifier="lod")
    tris_lod = sum(len(p.vertices) - 2 for p in me.polygons)
    bpy.ops.export_scene.gltf(filepath=str(src.with_name(nom + "_lod.glb")), use_selection=False)
    print("texture %s (%d px), %d triangles, LOD %d triangles" % (png.name, T, tris, tris_lod))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
