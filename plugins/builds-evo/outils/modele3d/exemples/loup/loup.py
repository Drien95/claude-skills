"""Loup d'essai (méthode modele-3d de builds-evo 0.3.16), modélisé de zéro par script.

    python loup.py --version 1 [--sortie loup_v01.blend]

Unités Source (garrot ~38,5 u), avant vers -Y, haut +Z. Proportions : cible-modele.md (validée le 07/12/2026).
Chaque partie est un objet nommé (mesurable) ; repères R_ posés pour controle_modele.py.
Méthode : volumes lofts (anneaux elliptiques) réunis par booléen, lissés puis décimés en facettes (style de la réf).
"""
import argparse
import math
import random
import sys

import bpy
import bmesh
from mathutils import Vector

# ---------------------------------------------------------------- paramètres (une seule source)
TORSE = [  # (y, z centre, demi-largeur, demi-hauteur dessus, demi-hauteur dessous)
    (22.0, 38.0, 3.0, 2.5, 2.5),
    (19.0, 36.2, 5.6, 4.0, 5.0),
    (14.0, 35.0, 6.6, 5.6, 6.0),
    (8.0, 35.2, 5.6, 5.4, 6.2),
    (2.0, 35.0, 5.3, 6.0, 6.2),
    (-4.0, 33.6, 6.6, 8.2, 8.6),
    (-10.0, 33.0, 7.1, 8.6, 11.0),
    (-14.0, 34.0, 6.9, 8.4, 10.4),
    (-17.0, 38.0, 5.6, 6.0, 5.2),
    (-20.0, 41.0, 4.9, 5.0, 5.0),
    (-23.0, 42.5, 4.5, 4.5, 4.5),
]
PATTE_AV = [  # (x, y, z, rayon côté, rayon avant/arrière) de l'épaule aux doigts ; miroir en x
    (4.6, -14.0, 33.0, 3.2, 4.2),
    (4.6, -16.6, 28.0, 3.4, 4.2),   # épaule (os humerus de la réf)
    (4.5, -14.4, 23.5, 3.6, 4.2),
    (4.4, -12.7, 19.0, 3.7, 3.9),   # coude
    (4.3, -13.6, 12.5, 2.1, 1.85),
    (4.2, -14.6, 6.6, 1.9, 1.6),    # carpe
    (4.2, -15.6, 2.2, 2.0, 1.9),    # pied
    (4.2, -18.0, 1.0, 1.9, 1.0),    # doigts
]
PATTE_AR = [
    (4.2, 13.0, 35.0, 4.1, 8.4),
    (4.1, 15.9, 32.0, 4.2, 8.6),    # cuisse
    (4.2, 13.6, 27.0, 4.2, 8.6),
    (4.3, 10.4, 21.5, 4.2, 5.6),    # grasset
    (4.1, 14.0, 16.5, 2.2, 5.2),
    (4.1, 18.2, 11.8, 1.4, 1.9),    # jarret
    (4.2, 17.2, 6.0, 1.3, 1.5),
    (4.2, 16.3, 2.2, 2.0, 1.9),     # pied
    (4.2, 14.2, 1.0, 1.9, 1.0),     # doigts
]
TETE = [  # (y, z, demi-largeur, dessus, dessous) ; sections carrées (crâne et museau en blocs, pas en galet)
    (-20.5, 43.4, 5.0, 4.6, 4.2),
    (-23.5, 44.0, 7.3, 4.8, 4.4),
    (-26.5, 43.8, 6.8, 4.3, 3.9),
    (-27.6, 44.0, 6.0, 4.1, 3.6),   # arcade au-dessus des yeux
    (-29.2, 43.5, 4.4, 3.4, 3.1),   # stop : creux devant les yeux
    (-31.0, 42.8, 3.4, 2.8, 2.3),
    (-35.0, 42.4, 2.9, 2.3, 1.9),
    (-38.0, 42.4, 2.4, 1.9, 1.5),   # truffe carrée, pas de pointe
    (-38.9, 42.3, 1.5, 1.2, 0.9),
]
MACHOIRE = [
    (-24.0, 38.9, 4.2, 1.6, 2.4),
    (-29.0, 38.1, 2.9, 1.3, 1.7),
    (-33.0, 37.6, 2.3, 1.1, 1.2),
    (-35.6, 37.5, 1.6, 0.8, 0.8),
]
QUEUE = [  # (y, z, rayon côté, rayon dessus/dessous) ; monte puis se recourbe vers l'arrière, en flamme
    (18.5, 38.4, 3.4, 3.4),
    (22.0, 40.0, 3.2, 3.9),
    (25.5, 43.4, 3.1, 4.6),
    (28.6, 47.4, 3.0, 4.9),
    (31.0, 51.8, 2.8, 4.7),
    (32.4, 56.2, 2.2, 3.9),
    (31.6, 60.2, 1.2, 2.2),
    (29.5, 62.6, 0.0, 0.0),
]
OREILLE = {"base": (4.1, -23.3, 46.4), "pointe": (5.1, -23.9, 51.0), "rayons": (2.5, 1.5)}
OEIL = {"centre": (3.75, -29.1, 45.3), "taille": (1.15, 1.45, 0.75)}
BUDGETS = {"Corps": 2500, "Tete": 760, "Machoire": 260, "Queue": 300}
ANNEAU = 10  # sommets par anneau avant lissage


# ---------------------------------------------------------------- outils de construction
def anneaux(stations, n, haut=Vector((0, 0, 1)), cote=Vector((1, 0, 0)), carre=1.0):
    """Loft : stations (centre, r_cote, r_dessus, r_dessous). Rend (sommets, faces), bouts fermés.
    carre < 1 : sections en super-ellipse (plus carrées : crâne, museau)."""
    verts, faces = [], []
    pts = [Vector(s[0]) for s in stations]
    for i, (c, rc, rh, rb) in enumerate(stations):
        c = Vector(c)
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = (b - a).normalized()
        u = (cote - cote.dot(t) * t)
        if u.length < 1e-3:
            u = Vector((0, 1, 0)) - Vector((0, 1, 0)).dot(t) * t
        u.normalize()
        v = t.cross(u).normalized()
        if v.dot(haut) < 0:
            v = -v
        for k in range(n):
            ang = 2 * math.pi * k / n + (math.pi / n if carre < 1 else 0)
            s, co = math.sin(ang), math.cos(ang)
            rz = rh if s >= 0 else rb
            sp = math.copysign(abs(s) ** carre, s)
            cp = math.copysign(abs(co) ** carre, co)
            if rc == 0 and rz == 0:
                verts.append(c.copy())
            else:
                verts.append(c + u * rc * cp + v * rz * sp)
    m = len(stations)
    for i in range(m - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    # bouts : éventail vers un centre
    for i, sens in ((0, -1), (m - 1, 1)):
        centre = len(verts)
        verts.append(Vector(stations[i][0]))
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, centre) if sens > 0 else (b, a, centre))
    return verts, faces


def objet(nom, verts, faces):
    me = bpy.data.meshes.new(nom)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    nettoyer(o)
    return o


def nettoyer(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def appliquer(o, mod):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    o.select_set(False)


def unir(base, autres, voxel=0.45):
    """Réunit des volumes qui se chevauchent : jointure puis remaillage voxel (robuste, sans trou ni
    face interne ; le booléen exact perdait des pattes en v01)."""
    for a in autres:
        a.select_set(True)
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.join()
    base.select_set(False)
    m = base.modifiers.new("remaillage", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    m.adaptivity = 0.0
    appliquer(base, m)
    nettoyer(base)


def facetter(o, cible_tris, niveaux=2, graine=0):
    """Lisse (sous-division) puis décime jusqu'au budget : facettes irrégulières comme la réf."""
    if niveaux:
        m = o.modifiers.new("lisse", "SUBSURF")
        m.levels = niveaux
        appliquer(o, m)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > cible_tris:
        m = o.modifiers.new("facettes", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = cible_tris / tris
        m.use_collapse_triangulate = True
        appliquer(o, m)
    tri = o.modifiers.new("tri", "TRIANGULATE")
    appliquer(o, tri)
    for p in o.data.polygons:
        p.use_smooth = False
    nettoyer(o)


def miroir_x(stations):
    return [(-x, y, z, rc, rz) for x, y, z, rc, rz in stations]


def patte(nom, stations):
    st = [((x, y, z), rc, rz, rz) for x, y, z, rc, rz in stations]
    v, f = anneaux(st, 8, haut=Vector((0, -1, 0)))
    return objet(nom, v, f)


def cone(base, pointe, rayon, n=4):
    base, pointe = Vector(base), Vector(pointe)
    v, f = anneaux([(base, rayon, rayon, rayon), (pointe, 0, 0, 0)], n,
                   haut=Vector((0, -1, 0)) if abs((pointe - base).normalized().z) > 0.7 else Vector((0, 0, 1)))
    return v, f


def reunir(nom, morceaux):
    verts, faces = [], []
    for v, f in morceaux:
        d = len(verts)
        verts += v
        faces += [tuple(i + d for i in p) for p in f]
    return objet(nom, verts, faces)


def repere(nom, co):
    e = bpy.data.objects.new(nom, None)
    e.location = co
    e.empty_display_size = 1.5
    bpy.context.scene.collection.objects.link(e)


def point_extreme(o, cle):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    return cle(pts)


# ---------------------------------------------------------------- pièces
def corps():
    st = [((0, y, z), rc, rh, rb) for y, z, rc, rh, rb in TORSE]
    v, f = anneaux(st, ANNEAU)
    tronc = objet("Corps", v, f)
    pattes = [patte("av_G", PATTE_AV), patte("av_D", miroir_x(PATTE_AV)),
              patte("ar_G", PATTE_AR), patte("ar_D", miroir_x(PATTE_AR))]
    # fourrure du cou : manchon continu du garrot à l'arrière du crâne (une seule masse, pas de cou fin)
    st = [((0, y, z), rc, rh, rb) for y, z, rc, rh, rb in (
        (-12.0, 37.5, 6.8, 5.0, 7.5), (-16.5, 39.5, 7.3, 6.0, 7.8), (-20.0, 41.5, 7.0, 5.6, 6.8),
        (-23.0, 42.8, 6.0, 4.6, 5.2))]
    v, f = anneaux(st, ANNEAU, carre=0.8)
    pattes.append(objet("fourrure_cou", v, f))
    unir(tronc, pattes)
    facetter(tronc, BUDGETS["Corps"], niveaux=0)
    return tronc


def tete():
    st = [((0, y, z), rc, rh, rb) for y, z, rc, rh, rb in TETE]
    v, f = anneaux(st, 8, carre=0.6)
    t = objet("Tete", v, f)
    # joues de fourrure : mèches vers le bas et l'arrière sous les yeux (face carrée comme la réf)
    rnd = random.Random(11)
    joues = []
    for sx in (1, -1):
        for y, z, lg in ((-24.0, 41.0, 3.4), (-26.0, 40.2, 3.0), (-22.5, 42.0, 3.2)):
            base = Vector((5.9 * sx, y, z))
            pointe = base + Vector((1.9 * sx, 1.6 + rnd.uniform(0, 0.8), -lg))
            joues.append(anneaux([(base, 1.6, 1.0, 1.0), (pointe, 0, 0, 0)], 4, haut=Vector((0, 1, 0))))
    j = reunir("joues", joues)
    unir(t, [j], voxel=0.3)
    facetter(t, BUDGETS["Tete"], niveaux=1)
    st = [((0, y, z), rc, rh, rb) for y, z, rc, rh, rb in MACHOIRE]
    v, f = anneaux(st, 8)
    m = objet("Machoire", v, f)
    facetter(m, BUDGETS["Machoire"], niveaux=1)
    return t, m


def oreilles():
    morceaux = []
    for sx in (1, -1):
        b = Vector(OREILLE["base"]) * Vector((sx, 1, 1))
        p = Vector(OREILLE["pointe"]) * Vector((sx, 1, 1))
        rc, rz = OREILLE["rayons"]
        morceaux.append(anneaux([(b, rc, rz, rz), (b.lerp(p, 0.45), rc * 0.8, rz * 0.6, rz * 0.6), (p, 0, 0, 0)], 4,
                                haut=Vector((0, -1, 0))))
    return reunir("Oreilles", morceaux)


def yeux():
    objs = []
    for sx in (1, -1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=Vector(OEIL["centre"]) * Vector((sx, 1, 1)))
        o = bpy.context.active_object
        o.scale = OEIL["taille"]
        o.rotation_euler = (0, 0, math.radians(-40 * sx))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        objs.append(o)
    base = objs[0]
    base.name = "Yeux"
    for o in objs[1:]:
        o.select_set(True)
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.join()
    base.select_set(False)
    return base


def nez():
    v, f = anneaux([((0, -37.4, 42.8), 1.4, 0.9, 0.7), ((0, -39.3, 42.6), 1.0, 0.7, 0.5)], 6)
    return objet("Nez", v, f)


def crocs():
    m = []
    for sx in (1, -1):
        m.append(cone((1.7 * sx, -35.4, 40.7), (1.6 * sx, -35.6, 38.5), 0.45))     # canines du haut
        m.append(cone((1.45 * sx, -34.4, 38.4), (1.5 * sx, -34.7, 40.0), 0.4))     # canines du bas
        for y in (-32.5, -30.0):
            m.append(cone((2.2 * sx, y, 40.4), (2.1 * sx, y, 39.4), 0.3, 3))
            m.append(cone((1.9 * sx, y + 0.8, 38.8), (1.9 * sx, y + 0.8, 39.6), 0.28, 3))
    for x in (-0.6, 0.6):
        m.append(cone((x, -37.9, 41.0), (x, -38.0, 40.0), 0.25, 3))
    return reunir("Crocs", m)


def griffes():
    m = []
    for x, y, avant in ((4.2, -18.0, -1), (-4.2, -18.0, -1), (4.2, 14.2, -1), (-4.2, 14.2, -1)):
        for dx in (-1.2, -0.4, 0.4, 1.2):
            base = Vector((x + dx, y - 0.6, 1.0))
            m.append(cone(base, base + Vector((0, -1.2, -0.9)), 0.28, 3))
    return reunir("Griffes", m)


def collerette():
    """Fourrure du cou : couronne épaisse de mèches tournées vers l'arrière et le bas, qui FAIT le cou
    (une seule station de cou) et ferme le dessous de la mâchoire ; nuque lisse."""
    rnd = random.Random(7)
    m = []
    c = Vector((0, -20.0, 40.2))
    n = 24
    for k in range(n):
        a = 2 * math.pi * k / n
        if math.sin(a) > -0.15:      # mèches seulement sous la gorge et sur le poitrail : nuque et côtés lisses
            continue
        d = Vector((math.cos(a) * 6.2, 0, math.sin(a) * 6.5))
        base = c + d * 0.85
        bas = max(0.0, -math.sin(a))
        pointe = c + d * (1.12 + rnd.uniform(-0.03, 0.06)) + Vector((0, 3.4 + rnd.uniform(0, 1.0), -1.4 - 1.8 * bas))
        m.append(anneaux([(base, 2.2, 0.9, 0.9), (base.lerp(pointe, 0.5), 1.5, 0.6, 0.6), (pointe, 0, 0, 0)], 4,
                         haut=Vector((0, 1, 0))))
    return reunir("Collerette", m)


def queue():
    st = [((0, y, z), rc, rz, rz) for y, z, rc, rz in QUEUE]
    v, f = anneaux(st, 8)
    q = objet("Queue", v, f)
    # langues de flamme sur le dessus de la queue
    rnd = random.Random(3)
    langues = []
    for (y, z), h in (((31.6, 48.4), 3.0), ((33.2, 53.2), 3.4), ((33.4, 57.8), 2.8)):
        base = Vector((0, y, z))
        pointe = base + Vector((0, h, h * 0.5 + rnd.uniform(-0.3, 0.5)))
        langues.append(anneaux([(base, 1.6, 2.6, 2.6), (base.lerp(pointe, 0.5), 1.0, 1.4, 1.4), (pointe, 0, 0, 0)], 5))
    fl = reunir("flammes", langues)
    unir(q, [fl], voxel=0.3)
    facetter(q, BUDGETS["Queue"], niveaux=0)
    return q


def reperes(c, t):
    def g(st, i):
        x, y, z = st[i][:3]
        return (x, y, z)
    repere("R_garrot", (0, -11.05, 38.47))
    def par_z(st, z):  # station repérée par sa hauteur (insensible aux stations ajoutées)
        return next((x, y, zz) for x, y, zz, _, _ in st if zz == z)
    repere("R_epaule", par_z(PATTE_AV, 28.0))
    repere("R_coude", par_z(PATTE_AV, 19.0))
    repere("R_carpe", par_z(PATTE_AV, 6.6))
    repere("R_fesse", par_z(PATTE_AR, 32.0))
    repere("R_jarret", par_z(PATTE_AR, 11.8))
    repere("R_crane", (0, -25.02, 43.02))
    repere("R_museau", tuple(point_extreme(t, lambda p: min(p, key=lambda v: v.y))))
    o = bpy.data.objects["Oreilles"]
    repere("R_oreille", tuple(point_extreme(o, lambda p: max(p, key=lambda v: v.z))))
    dessous = [c.matrix_world @ v.co for v in c.data.vertices if abs(v.co.y + 1) < 0.8 and abs(v.co.x) < 2.0]
    repere("R_ventre", tuple(min(dessous, key=lambda v: v.z)) if dessous else (0, -1, 28))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", type=int, default=1)
    ap.add_argument("--sortie")
    x = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = corps()
    t, m = tete()
    oreilles()
    nez()   # yeux : peints dans la texture sous l'arcade (v10), plus de sphères sur les joues
    crocs()
    griffes()
    collerette()
    queue()
    reperes(c, t)
    sortie = x.sortie or "loup_v%02d.blend" % x.version
    bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath("//") + sortie if False else sortie)
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons)
            for o in bpy.context.scene.objects if o.type == "MESH"}
    print("v%02d : %s ; total %d triangles" % (x.version, ", ".join("%s %d" % kv for kv in sorted(tris.items())), sum(tris.values())))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
