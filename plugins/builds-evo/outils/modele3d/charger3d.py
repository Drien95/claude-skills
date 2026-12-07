"""Chargement commun aux outils modele3d (bpy) : .blend, .glb/.gltf, .obj, .fbx et .smd (source GMod).

SMD de référence (studiomdl) : un objet maillé par matériau, UV gardées, os de la pose de repos posés en
repères (objets vides nommés « os:<nom> »), pour mesurer des proportions sur le squelette.
Repères : tout objet vide dont le nom commence par « R_ » ou « os: » (voir controle_modele.py, proportions).
Orientation : les outils supposent l'avant vers -Y (convention Blender). Source regarde vers +X :
`orienter(bpy, "+X")` tourne la scène pour remettre l'avant vers -Y (défaut pour un .smd).
"""
import math
from pathlib import Path

FORMATS = (".blend", ".glb", ".gltf", ".obj", ".fbx", ".smd")
ROTATION_VERS_MOINS_Y = {"-Y": 0.0, "+X": -math.pi / 2, "+Y": math.pi, "-X": math.pi / 2}


def lire_smd(texte):
    """Analyse un SMD de référence. Pur Python : noeuds, pose de repos, triangles."""
    noeuds, pose, tris = {}, {}, []
    lignes = texte.splitlines()
    i, section = 0, None
    while i < len(lignes):
        l = lignes[i].strip()
        i += 1
        if not l or l.startswith("//"):
            continue
        if section is None:
            if l in ("nodes", "skeleton", "triangles"):
                section = l
            continue
        if l == "end":
            section = None
            continue
        if section == "nodes":
            idx, reste = l.split(" ", 1)
            nom = reste[reste.index('"') + 1:reste.rindex('"')]
            parent = int(reste[reste.rindex('"') + 1:].split()[0])
            noeuds[int(idx)] = (nom, parent)
        elif section == "skeleton":
            if l.startswith("time"):
                if pose and int(l.split()[1]) != 0:
                    # seule la 1re image compte : sauter jusqu'à « end »
                    while i < len(lignes) and lignes[i].strip() != "end":
                        i += 1
                continue
            v = l.split()
            pose.setdefault(int(v[0]), tuple(float(x) for x in v[1:7]))
        elif section == "triangles":
            materiau = l
            sommets = []
            for _ in range(3):
                v = lignes[i].split()
                i += 1
                sommets.append((tuple(float(x) for x in v[1:4]), tuple(float(x) for x in v[7:9])))
            tris.append((materiau, sommets))
    return noeuds, pose, tris


def _matrice(pos, rot):
    """Matrice 4x4 (listes) d'un os : rotation Source Rz * Ry * Rx, puis translation."""
    x, y, z = rot
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    r = [[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
         [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
         [-sy, cy * sx, cy * cx]]
    return [r[0] + [pos[0]], r[1] + [pos[1]], r[2] + [pos[2]], [0, 0, 0, 1]]


def _produit(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def positions_os(noeuds, pose):
    """Position monde de chaque os en pose de repos : {nom: (x, y, z)}."""
    monde = {}

    def m(idx):
        if idx in monde:
            return monde[idx]
        nom, parent = noeuds[idx]
        p = pose.get(idx, (0, 0, 0, 0, 0, 0))
        loc = _matrice(p[:3], p[3:])
        monde[idx] = loc if parent < 0 else _produit(m(parent), loc)
        return monde[idx]

    return {noeuds[i][0]: (m(i)[0][3], m(i)[1][3], m(i)[2][3]) for i in noeuds}


def importer_smd(bpy, chemin):
    noeuds, pose, tris = lire_smd(Path(chemin).read_text(encoding="utf-8", errors="replace"))
    par_mat = {}
    for mat, sommets in tris:
        par_mat.setdefault(mat, []).append(sommets)
    for mat, faces in par_mat.items():
        verts, polys, uvs = [], [], []
        for f in faces:
            base = len(verts)
            for co, uv in f:
                verts.append(co)
                uvs.append(uv)
            polys.append((base, base + 1, base + 2))
        me = bpy.data.meshes.new(mat)
        me.from_pydata(verts, [], polys)
        uv = me.uv_layers.new(name="UV")
        for k, boucle in enumerate(uv.data):
            boucle.uv = uvs[me.loops[k].vertex_index]
        me.update()
        o = bpy.data.objects.new(mat, me)
        bpy.context.scene.collection.objects.link(o)
        # sommets en double aux coins (SMD) : soudés pour mesurer morceaux et arêtes
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-4)
        bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
    for nom, co in positions_os(noeuds, pose).items():
        e = bpy.data.objects.new("os:" + nom, None)
        e.location = co
        bpy.context.scene.collection.objects.link(e)
    bpy.context.view_layer.update()  # matrix_world à jour avant orienter()


def charger(bpy, chemin):
    chemin = Path(chemin)
    ext = chemin.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(chemin))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(chemin))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(chemin))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(chemin))
    elif ext == ".smd":
        importer_smd(bpy, chemin)
    else:
        raise ValueError("format non lu : %s (lus : %s)" % (ext, ", ".join(FORMATS)))


def avant_par_defaut(chemin):
    return "+X" if Path(chemin).suffix.lower() == ".smd" else "-Y"


def orienter(bpy, avant):
    """Tourne les objets sans parent pour que l'avant du modèle regarde vers -Y."""
    if avant not in ROTATION_VERS_MOINS_Y:
        raise ValueError("avant inconnu : %s (+X, -X, +Y, -Y)" % avant)
    angle = ROTATION_VERS_MOINS_Y[avant]
    if not angle:
        return
    from mathutils import Matrix
    rot = Matrix.Rotation(angle, 4, "Z")
    for o in bpy.context.scene.objects:
        if o.parent is None:
            o.matrix_world = rot @ o.matrix_world
    bpy.context.view_layer.update()
