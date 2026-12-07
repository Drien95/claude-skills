"""Vues imposées d'un modèle 3D rendues sans interface, puis réunies sur une planche (skill modele-3d, étape 3).

    python vues_modele.py modele.blend|.glb|.gltf|.obj|.fbx|.smd [--vues face,profil,34bas,dessus,dos]
                          [--gros-plan Objet:vue ...] [--ref ref.png] [--texture couleur.png] [--avant +X]
                          [--sortie vues/] [--taille 640]

Vues : face (depuis -Y), dos (+Y), profil (+X), profil_g (-X), dessus (+Z), 34 (3/4 haut), 34bas (3/4 depuis le bas).
face, dos, profil, profil_g et dessus en orthographique (proportions lisibles, comparables à la table de la cible) ;
34 et 34bas en perspective. Fond gris, matière grise neutre si le modèle n'en a pas, éclairage studio.
Gros plan : `Oeil_G:face` cadre l'objet nommé, vu de face ; `os:tete:profil` ou `R_tete:face` cadre un repère.
--avant : direction où regarde le modèle (défaut -Y, +X pour un .smd : convention Source). --texture : image
posée sur tous les maillages qui ont des UV (aplats et contour visibles sur la planche).
Sortie : une image par vue dans --sortie, puis `planche-modele.png` (réf en 1re case) par outils/planche.py.

Demande le module Blender `bpy` (pip install bpy, version de Python qu'il exige) et Pillow.
Rendu Workbench si le contexte graphique le permet, sinon Cycles sur CPU (16 échantillons).
Code de sortie : 0 planche écrite, 2 fichier illisible ou bpy absent.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import charger3d  # noqa: E402
VUES = {
    # direction depuis le centre vers la caméra, orthographique ?
    "face": ((0, -1, 0), True),
    "dos": ((0, 1, 0), True),
    "profil": ((1, 0, 0), True),
    "profil_g": ((-1, 0, 0), True),
    "dessus": ((0, 0, 1), True),
    "34": ((0.7, -0.7, 0.45), False),
    "34bas": ((0.7, -0.7, -0.25), False),
}
DEFAUT = "face,profil,34bas,dessus,dos"


def boite(objets):
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for o in objets for c in o.bound_box]
    if not pts:
        raise ValueError("aucun maillage dans le fichier")
    mini = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    maxi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (mini + maxi) / 2, maxi - mini


def preparer_scene(bpy, taille):
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.resolution_x = sc.render.resolution_y = taille
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Monde")
    sc.world.use_nodes = True
    fond = sc.world.node_tree.nodes.get("Background")
    if fond:
        fond.inputs[0].default_value = (0.32, 0.32, 0.34, 1)
        fond.inputs[1].default_value = 1.0
    gris = bpy.data.materials.new("Gris_vues")
    gris.diffuse_color = (0.7, 0.7, 0.7, 1)
    for o in sc.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(gris)
    # lumière clé + contre-jour (utile à Cycles ; Workbench a son propre studio)
    for nom, energie, rot in (("Cle", 3.0, (0.9, 0.2, -0.6)), ("Contre", 1.2, (-0.8, 0.0, 2.6))):
        lum = bpy.data.lights.new(nom, "SUN")
        lum.energy = energie
        o = bpy.data.objects.new(nom, lum)
        o.rotation_euler = rot
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("Cam_vues")
    o = bpy.data.objects.new("Cam_vues", cam)
    sc.collection.objects.link(o)
    sc.camera = o
    return o


def poser_texture(bpy, maillages, image):
    img = bpy.data.images.load(str(image))
    mat = bpy.data.materials.new("Texture_vues")
    mat.use_nodes = True
    noeuds = mat.node_tree.nodes
    tex = noeuds.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    bsdf = noeuds.get("Principled BSDF")
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    for o in maillages:
        if o.data.uv_layers:
            o.data.materials.clear()
            o.data.materials.append(mat)
    bpy.context.scene["texture_vues"] = 1


def choisir_moteur(bpy, fichier_essai):
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "TEXTURE" if sc.get("texture_vues") else "MATERIAL"
        sc.display.shading.show_cavity = True
        sc.render.filepath = str(fichier_essai)
        bpy.ops.render.render(write_still=True)
        return "workbench"
    except Exception:
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 16
        return "cycles"


def placer(cam, centre, dims, direction, ortho, marge=1.15):
    from mathutils import Vector
    d = Vector(direction).normalized()
    rayon = max(dims.length / 2, 1e-3)
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.clip_start = rayon * 0.01
    cam.data.clip_end = rayon * 20
    if ortho:
        cam.data.ortho_scale = max(dims) * marge
        cam.location = centre + d * rayon * 3
    else:
        cam.data.lens = 50
        cam.location = centre + d * rayon * 3.2
    # l'axe -Z de la caméra vise le centre, son axe Y (haut de l'image) reste vers +Z monde
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    if abs(d.z) > 0.99:  # dessus ou dessous : le devant (-Y) en bas de l'image
        cam.rotation_euler = (0, 0, 0) if d.z > 0 else (math.pi, 0, 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modele")
    ap.add_argument("--vues", default=DEFAUT)
    ap.add_argument("--gros-plan", action="append", default=[], metavar="OBJET:VUE")
    ap.add_argument("--ref")
    ap.add_argument("--sortie")
    ap.add_argument("--taille", type=int, default=640)
    ap.add_argument("--avant", help="+X, -X, +Y ou -Y (défaut : -Y, +X pour un .smd)")
    ap.add_argument("--texture", help="image de couleur posée sur les maillages à UV")
    x = ap.parse_args(argv)
    try:
        import bpy
    except ImportError:
        print("bpy absent : pip install bpy (version de Python exigée par bpy).")
        return 2
    chemin = Path(x.modele).resolve()
    sortie = Path(x.sortie).resolve() if x.sortie else chemin.parent / ("vues-" + chemin.stem)
    sortie.mkdir(parents=True, exist_ok=True)
    try:
        charger3d.charger(bpy, chemin)
        charger3d.orienter(bpy, x.avant or charger3d.avant_par_defaut(chemin))
    except Exception as e:
        print("Fichier illisible : %s" % e)
        return 2
    maillages = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    try:
        centre, dims = boite(maillages)
    except ValueError as e:
        print(str(e))
        return 2
    cam = preparer_scene(bpy, x.taille)
    if x.texture:
        poser_texture(bpy, maillages, Path(x.texture).resolve())
    demandes = []
    for v in [v.strip() for v in x.vues.split(",") if v.strip()]:
        if v not in VUES:
            print("Vue inconnue : %s (connues : %s)" % (v, ", ".join(VUES)))
            return 2
        demandes.append((v, v, maillages))
    reperes = {o.name: o for o in bpy.context.scene.objects if o.type == "EMPTY"}
    for gp in x.gros_plan:
        nom, _, v = gp.rpartition(":")
        if not nom or v not in VUES:
            nom, v = gp, "face"
        objs = [o for o in maillages if o.name == nom]
        if not objs and nom in reperes:
            # gros plan sur un repère (R_tete, os:tete) : cube de 30 % du modèle autour de lui
            objs = ("repere", reperes[nom].matrix_world.translation.copy(), max(dims) * 0.3)
        if not objs:
            print("Gros plan impossible : %s (objet ou repère inconnu)" % gp)
            return 2
        demandes.append(("gros-" + nom.replace(":", "-") + "-" + v, v, objs))
    placer(cam, centre, dims, *VUES[demandes[0][1]])
    moteur = choisir_moteur(bpy, sortie / "_essai.png")
    rendus = []
    for nom, vue, objs in demandes:
        if isinstance(objs, tuple):
            from mathutils import Vector
            c, dm = objs[1], Vector((objs[2],) * 3)
        else:
            c, dm = boite(objs)
        placer(cam, c, dm, *VUES[vue], marge=1.15 if objs is maillages else 2.5)  # gros plan : un peu de contexte
        f = sortie / ("vue-%02d-%s.png" % (len(rendus) + 1, nom))
        bpy.context.scene.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        rendus.append(f)
    essai = sortie / "_essai.png"
    if essai.exists():
        try:
            essai.unlink()
        except OSError:
            pass
    cmd = [sys.executable, str(ICI.parent / "planche.py"), "images"] + [str(r) for r in rendus]
    cmd += ["-o", str(sortie / "planche-modele.png"), "--titre",
            "%s : %s (%s)" % (chemin.name, ", ".join(n for n, _, _ in demandes), moteur)]
    if x.ref:
        cmd += ["--ref", x.ref]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(("Rendu %s, %d vues dans %s\n" % (moteur, len(rendus), sortie)) + (r.stdout or r.stderr).strip())
    return 0 if r.returncode == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
