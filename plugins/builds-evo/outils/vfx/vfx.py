#!/usr/bin/env python3
"""Outils VFX de Claude (lib Lua vfx_evo) : contrôler sans GMod, peindre les textures, aperçu three.js, planche. 0 jeton.

Usage :
  python vfx.py controler [--lua DOSSIER] [--json]         règles + syntaxe LuaJIT + simulation à blanc dans un faux GMod
  python vfx.py texture [--couleur rouge] [--sortie x.png] texture du pilier peinte par le noyau (la même qu'en jeu)
  python vfx.py apercu [--couleur rouge] [--tenue 3] [--graine 1234] [--sortie apercu.html]
  python vfx.py planche apercu.html [--sortie dossier]    captures aux instants clés x 3 vues, planche.jpg

Le noyau (lua/vfx_evo/sh_noyau.lua) et la recette tournent ici dans LuaJIT (paquet Python lupa, installé par pip s'il
manque) : l'aperçu montre exactement ce que le jeu calcule. Code de sortie 1 si le contrôle trouve une erreur.
"""
import argparse
import base64
import io
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
LUA = ICI / "lua"
FAUX = ICI / "faux_gmod.lua"
MODELE = ICI / "apercu_modele.html"
sys.path.insert(0, str(ICI.parent))


# ---------- LuaJIT ----------
def runtime():
    """LuaRuntime LuaJIT (lupa) ; pip install lupa s'il manque."""
    try:
        import lupa  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "lupa"], capture_output=True, timeout=300)
    try:
        from lupa import luajit21 as rt
    except ImportError:
        try:
            from lupa import luajit20 as rt
        except ImportError:
            from lupa import LuaRuntime
            return LuaRuntime(unpack_returned_tuples=True)
    return rt.LuaRuntime(unpack_returned_tuples=True)


def en_python(v):
    """Table Lua -> list/dict Python (récursif)."""
    if hasattr(v, "items") and not isinstance(v, (dict, str, bytes)):
        d = {k: en_python(x) for k, x in v.items()}
        if d and all(isinstance(k, int) for k in d) and sorted(d) == list(range(1, len(d) + 1)):
            return [d[i] for i in range(1, len(d) + 1)]
        return d
    return v


def chemin_lua(p):
    return str(p).replace("\\", "/")


def charger_noyau(L, racine=LUA):
    # include() de GMod -> dofile depuis la racine lua/ (le noyau inclut sh_formes.lua)
    L.execute('include = include or function(p) return dofile("%s/" .. p) end' % chemin_lua(racine))
    N = L.execute('return dofile("%s")' % chemin_lua(racine / "vfx_evo" / "sh_noyau.lua"))
    rec = L.execute('return dofile("%s")' % chemin_lua(racine / "vfx_evo" / "sh_recette_eveil.lua"))
    return N, rec


def couleur(rec, nom):
    c = rec["couleurs"]
    if nom in c:
        return [int(x) for x in en_python(c[nom])]
    parts = [int(x) for x in re.split(r"[ ,]+", nom.strip()) if x]
    if len(parts) == 3:
        return parts
    raise SystemExit("couleur inconnue : %s (noms : %s, ou « r g b »)" % (nom, ", ".join(en_python(c).keys())))


# ---------- peinture ----------
def raster(tris, L_, H_):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (int(L_), int(H_)), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([(t[0], t[1]), (t[2], t[3]), (t[4], t[5])], fill=(int(t[6]), int(t[7]), int(t[8]), int(t[9])))
    return im


def png_b64(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def textures(L, N, rec, coul):
    tex = rec["texture"]
    tris = en_python(N.peindrePilier(tex, L.table(*coul)))
    pilier = raster(tris, tex["largeur"], tex["hauteur"])
    lueur = raster(en_python(N.peindreLueur(64)), 64, 64)
    return pilier, lueur


def textures_eclair(L):
    """Textures d'éclair Kenney (CC0) embarquées dans sh_tex_eclair.lua, décodées comme dans le jeu."""
    from PIL import Image
    T = en_python(L.execute('return dofile("%s")' % chemin_lua(LUA / "vfx_evo" / "sh_tex_eclair.lua")))
    b, l = T["bande"], T["lueur"]
    gb = bytes(int(b["px"][2 * k:2 * k + 2], 16) for k in range(b["L"] * b["H"]))
    bande = Image.frombytes("L", (b["L"], b["H"]), gb).convert("RGBA")
    gl = [int(l["px"][2 * k:2 * k + 2], 16) for k in range(l["L"])]
    lueur = Image.new("L", (8, l["L"]))
    for y, g in enumerate(gl):
        for x in range(8):
            lueur.putpixel((x, y), g)
    return bande, lueur.convert("RGBA")


def cmd_texture(a):
    L = runtime()
    N, rec = charger_noyau(L)
    p, _ = textures(L, N, rec, couleur(rec, a.couleur))
    p.save(a.sortie)
    print("texture du pilier : %s (%dx%d)" % (a.sortie, p.width, p.height))
    return 0


# ---------- aperçu ----------
def arrondir(x, n=2):
    if isinstance(x, float):
        return round(x, n)
    if isinstance(x, list):
        return [arrondir(v, n) for v in x]
    if isinstance(x, dict):
        return {k: arrondir(v, n) for k, v in x.items()}
    return x


def cratere_apercu(N, rec, graine):
    """Géométrie fixe du cratère v4 (plaques, dalles, cailloux, fond, cassures), comme dans le jeu."""
    G = en_python(N.cratere(rec, graine))
    sol = [{k: s[k] for k in ("sorte", "v", "f", "c", "taille", "pivot", "axe")} for s in G["solides"]]
    return arrondir({"solides": sol, "fond": G["fond"], "fissures": G["fissures"]}, 3)


def donnees_apercu(coul_nom="rouge", tenue=3.0, graine=1234, ips=30):
    L = runtime()
    N, rec = charger_noyau(L)
    coul = couleur(rec, coul_nom)
    T = rec["temps"]
    tFin = T["anticipation"] + T["explosion"] + tenue
    total = N.dureeTotale(rec, tFin)
    images = []
    G = N.cratere(rec, graine)
    i = 0
    while True:
        t = i / ips
        S = N.eveil(rec, t, tFin, graine)
        if S is None or t > total + 0.01:
            break
        S = en_python(S)
        images.append({
            "t": t, "ph": S["phase"],
            "p": [S["pilier"][k] for k in ("hauteur", "bas", "rayon", "alpha", "defil")],
            "c": [S["contour"]["alpha"], S["contour"]["gonfle"]],
            "o": [S["onde"]["rayon"], S["onde"]["alpha"]], "f": [S["fissures"]["alpha"], S["fissures"]["echelle"]],
            "k": arrondir(en_python(N.cratereEtat(rec, G, t, T["anticipation"], S.get("debFin"))), 3),
            "r": [[q[k] for k in ("x", "y", "z", "ax", "ay", "az", "angle", "echelle", "forme")] for q in S["roches"]],
            "d": [[q["x"], q["y"], q["z"], q["taille"], q["alpha"], 1 if q["eclat"] else 0, q["angle"], q["forme"]] for q in S["debris"]],
            "e": [[b["alpha"], b["pts"], b["l"], b.get("u0", 0)] for b in (S["eclairs"] or [])],
        })
        i += 1
    formes = {}
    for k in range(1, int(rec["roches"]["nombre"]) + 1):
        formes[k] = en_python(N.roche(graine * 101 + k, False))
    for k in range(1, int(rec["debris"]["nombre"]) + 1):
        formes[100 + k] = en_python(N.roche(graine * 101 + 100 + k, True))
    pilier, lueur = textures(L, N, rec, coul)
    eb, el = textures_eclair(L)
    return {
        "recette": en_python(rec), "couleur": coul, "graine": graine, "ips": ips, "tFin": tFin, "duree": total,
        "images": arrondir(images), "formes": arrondir(formes, 4), "cratere": cratere_apercu(N, rec, graine),
        "texPilier": png_b64(pilier), "texLueur": png_b64(lueur),
        "texEclairBande": png_b64(eb), "texEclairLueur": png_b64(el),
        "instants": {"anticipation": round(T["anticipation"] * 0.7, 2), "explosion": round(T["anticipation"] + T["explosion"] * 0.6, 2),
                     "tenue": round(T["anticipation"] + T["explosion"] + min(1.5, tenue / 2), 2),
                     # premier instant de la tenue où un coup d'éclair isolé est visible (éclairs brefs : sinon la planche les rate)
                     "coup": next((im["t"] for im in images if im["ph"] == "tenue" and im["e"]), 0.0),
                     "fin": round(tFin + T["fin"] * 0.45, 2)},
    }


def cmd_apercu(a):
    D = donnees_apercu(a.couleur, a.tenue, a.graine)
    html = MODELE.read_text(encoding="utf-8").replace("/*DONNEES*/null", json.dumps(D, separators=(",", ":")))
    Path(a.sortie).write_text(html, encoding="utf-8")
    print("aperçu : %s (%d images, %.1f s, %d Ko)" % (a.sortie, len(D["images"]), D["duree"], len(html) // 1024))
    return 0


# ---------- planche ----------
def cmd_planche(a):
    import capturer_maquette as cm
    sp = cm.charger_playwright()
    if sp is None:
        print("Playwright manque : pip install playwright", file=sys.stderr)
        return 2
    sortie = cm.absolu(a.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    three = cm.trouver_three()
    from PIL import Image
    tuiles = []
    with sp() as p:
        kw = {"args": ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader"]}
        if cm.trouver_chrome():
            kw["executable_path"] = cm.trouver_chrome()
        nav = p.chromium.launch(**kw)
        page = nav.new_page(viewport={"width": 640, "height": 400})
        if three:
            local = {"three.min.js": Path(three) / "build" / "three.min.js"}
            page.route("**/*", lambda r: r.fulfill(path=str(local[r.request.url.rsplit("/", 1)[-1]]), content_type="text/javascript")
                       if r.request.url.rsplit("/", 1)[-1] in local else r.continue_())
        page.goto(cm.absolu(a.apercu).as_uri())
        page.wait_for_function("window.vfx && window.vfx.pret", timeout=30000)
        instants = page.evaluate("vfx.D.instants")
        vues = page.evaluate("vfx.vues")
        for nom_t, t in instants.items():
            for v in vues:
                page.evaluate("([t, v]) => { vfx.aller(t); vfx.vue(v); }", [t, v])
                b = base64.b64decode(page.evaluate("() => vfx.capture()").split(",", 1)[1])
                f = sortie / ("%s_%s.png" % (nom_t, v))
                f.write_bytes(b)
                tuiles.append((nom_t, v, f))
        nav.close()
    cols = len(vues)
    w, h = 640, 400
    pl = Image.new("RGB", (w * cols, h * len(instants)), (0, 0, 0))
    for i, (_, _, f) in enumerate(tuiles):
        pl.paste(Image.open(f).convert("RGB").resize((w, h)), ((i % cols) * w, (i // cols) * h))
    pl.save(sortie / "planche.jpg", quality=85)
    print("planche : %s (%d lignes = %s ; %d colonnes = %s)" % (sortie / "planche.jpg", len(instants), ", ".join(instants), cols, ", ".join(vues)))
    return 0


# ---------- formes ----------
def forme_lua(L, F, sorte, graine, a):
    """Construit une forme par le générateur partagé sh_formes.lua (le même que le jeu)."""
    r = F.alea(graine)
    if sorte == "roche":
        return F.roche(graine, False)
    if sorte == "eclat":
        return F.roche(graine, True)
    if sorte == "dalle":
        return F.dalle(r, a.largeur, a.hauteur, L.table(*a.pointe))
    if sorte == "anneau":
        return F.anneauPics(a.nombre, a.rayon, a.longueur, a.epaisseur)
    if sorte == "lame":
        return F.lame(a.hauteur, a.largeur, a.epaisseur, a.courbe)
    if sorte == "plaques":
        contour = F.contour(r, 11, a.rayon * 0.9, a.rayon * 1.1)
        germes = [[0, 0]] + [[math.cos(k / 6 * math.tau) * a.rayon * 0.45, math.sin(k / 6 * math.tau) * a.rayon * 0.45] for k in range(6)] \
            + [[math.cos((k + 0.5) / 10 * math.tau) * a.rayon * 0.85, math.sin((k + 0.5) / 10 * math.tau) * a.rayon * 0.85] for k in range(10)]
        cellules = F.plaques(L.table_from({"contour": contour, "germes": L.table(*[L.table(*g) for g in germes]), "jeu": 2.4}))
        v, f = [], []
        for c in en_python(cellules):
            pl = en_python(F.plaque(L.table(*[L.table(*q) for q in c["poly"]]), a.epaisseur, 1.0, 0, 0))
            b = len(v)
            v += pl["v"]
            f += [[b + i for i in t] for t in pl["f"]]
        return {"v": v, "f": f, "plaques": True}
    raise SystemExit("forme inconnue : %s" % sorte)


def cmd_formes(a):
    """Fabrique une forme du générateur et l'écrit en OBJ (Blender, banque d'assets) + bilan JSON (sommets, triangles, faces à l'envers)."""
    L = runtime()
    charger_noyau(L)
    F = L.execute('return include("vfx_evo/sh_formes.lua")')
    forme = forme_lua(L, F, a.sorte, a.graine, a)
    if isinstance(forme, dict) and forme.get("plaques"):
        d = forme
        lt = L.table_from({"v": L.table(*[L.table(*p) for p in d["v"]]), "f": L.table(*[L.table(*t) for t in d["f"]])})
        bilan = en_python(F.bilan(lt))
    else:
        d = en_python(forme)
        bilan = en_python(F.bilan(forme))
    sortie = Path(a.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    lignes = ["# vfx_evo sh_formes.lua : %s graine %d (z en haut, unités Source)" % (a.sorte, a.graine)]
    lignes += ["v %.3f %.3f %.3f" % (x, z, -y) for x, y, z in d["v"]]            # OBJ : y en haut
    lignes += ["f %d %d %d" % tuple(t) for t in d["f"]]
    sortie.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    bilan.update({"sorte": a.sorte, "graine": a.graine, "obj": str(sortie)})
    print(json.dumps(bilan, ensure_ascii=False))
    return 1 if bilan.get("mal_orientees") else 0


# ---------- contrôle ----------
REGLES = [
    (re.compile(r"\$alphatestreference", re.I), "$alphatestreference : animé, il ne marche que pour les ombres (wiki Valve) ; éroder par géométrie ou cible de rendu"),
    (re.compile(r"\bhalo\.Add\b"), "halo.Add : trop cher pour ~30 joueurs ; contour au pochoir (cl_vfx_evo.lua)"),
    (re.compile(r"\bKEY_[A-Z0-9_]+\b|\binput\.IsKeyDown\b"), "touche en dur : des commandes, un bind au choix d'Adrien"),
    (re.compile(r"\bsound\.PlayURL\b"), "musique : jamais (les MJ la gèrent)"),
    (re.compile(r"\brender\.DrawSprite\b"), "render.DrawSprite : un appel de dessin par sprite ; regrouper en un lot mesh (panneau)"),
]
CREATE = re.compile(r"CreateMaterial\s*\(\s*([\"'])([^\"']*)\1")
RT = re.compile(r"GetRenderTarget(?:Ex)?\s*\(\s*([^,]+),")
HOOK_ADD = re.compile(r"hook\.Add\s*\(\s*\"(\w+)\"\s*,\s*(\w+|\"[^\"]+\")")


def regles_statiques(fichiers):
    fautes, notes = [], []
    tout = ""
    for f in fichiers:
        code = f.read_text(encoding="utf-8")
        sans = "\n".join(re.sub(r"--.*$", "", l) for l in code.splitlines())
        tout += sans
        for motif, texte in REGLES:
            if motif.search(sans):
                fautes.append("%s : %s" % (f.name, texte))
        for m in CREATE.finditer(sans):
            if not re.search(r"_v\d+$", m.group(2)):
                fautes.append("%s : CreateMaterial « %s » sans version (_v1, _v2…) : GMod garde l'ancien matériau sous ce nom jusqu'au redémarrage" % (f.name, m.group(2)))
        for m in RT.finditer(sans):
            nom = m.group(1).strip()
            if nom.startswith(("\"", "'")) and not re.search(r"_v\d+[\"']$", nom):
                fautes.append("%s : cible de rendu %s sans version (_vN)" % (f.name, nom))
    for ev, nom in set(HOOK_ADD.findall(tout)):
        if ev in ("PlayerDisconnected", "PlayerInitialSpawn", "InitPostEntity", "ShutDown"):
            continue
        if not re.search(r"hook\.Remove\s*\(\s*\"%s\"" % ev, tout):
            notes.append("hook %s jamais retiré : un effet doit se débrancher quand plus rien n'est actif" % ev)
    for c in ("vfx_stop", "vfx_stop_local"):
        if not re.search(r"concommand\.Add\s*\(\s*\"%s\"" % c, tout):
            fautes.append("commande d'arrêt d'urgence « %s » absente" % c)
    return fautes, notes


SCENARIOS = [
    # nom, lanceur = moi ?, 3e personne ?, arguments de vfx_eveil, action (instant, commande)
    ("3e personne, tenue 2 s", True, True, ["moi", "rouge", "2"], None),
    ("1re personne, tenue 2 s", True, False, ["moi", "violet", "2"], None),
    ("témoin à 300 u, couleur r g b", False, False, ["Iker", "60", "140", "255", "2"], None),
    ("sans tenue puis vfx_fin à 2,5 s", True, True, ["moi"], (2.5, "vfx_fin", ["moi"])),
    ("arrêt d'urgence vfx_stop à 1,5 s", True, True, ["moi"], (1.5, "vfx_stop", [])),
    ("arrêt local vfx_stop_local à 1,5 s", True, True, ["moi"], (1.5, "vfx_stop_local", [])),
]


def simuler(racine, nom, moi_lanceur, troisieme, args, action, budget):
    L = runtime()
    L.execute('dofile("%s")' % chemin_lua(FAUX))
    F = L.globals().FAUX
    F.racine = chemin_lua(racine)
    lua = L.eval
    moi = lua('FAUX.entite("Adrien", Vector(100, 200, 50), true)')
    autre = lua('FAUX.entite("Iker", Vector(400, 200, 50), false)')
    moi.troisieme = troisieme
    F.moi = moi
    F.joueurs = L.table(moi, autre)
    g = L.globals()
    g.SERVER, g.CLIENT = True, False
    L.execute('include("autorun/vfx_evo_init.lua")')
    g.SERVER, g.CLIENT = False, True
    L.execute('include("autorun/vfx_evo_init.lua")')
    if not moi_lanceur:
        moi.pos = lua("Vector(-200, 200, 50)")
    rapport = {"scenario": nom, "images": 0, "dessins_max": 0, "dessins_moy": 0.0, "ms_lua_max": 0.0, "tris_max": 0, "hooks_fin": None}
    F.t = 1000.0
    F.commandes["vfx_eveil"](moi, "vfx_eveil", L.table(*args))
    envoyes = F.envoyes

    def distribuer():
        while len(envoyes) > 0:
            m = L.eval("table.remove(FAUX.envoyes, 1)")
            F.recevoir(m.nom, m.valeurs)
    distribuer()
    import time
    somme, fait, ms = 0, False, []
    for i in range(int(60 * 8)):
        F.image = i + 1
        F.t = 1000.0 + i / 60
        if action and not fait and i / 60 >= action[0]:
            F.commandes[action[1]](moi, action[1], L.table(*action[2]))
            distribuer()
            fait = True
        F.dessins, F.tris = 0, 0
        t0 = time.perf_counter()
        F.appeler("PostDrawOpaqueRenderables", False, False)
        F.controlerEtat("opaque")
        F.appeler("PostDrawTranslucentRenderables", False, False)
        F.controlerEtat("translucide")
        dt = (time.perf_counter() - t0) * 1000
        if F.nbHooks() == 0:
            break
        rapport["images"] += 1
        somme += F.dessins
        rapport["dessins_max"] = max(rapport["dessins_max"], int(F.dessins))
        rapport["tris_max"] = max(rapport["tris_max"], int(F.tris))
        rapport["ms_lua_max"] = round(max(rapport["ms_lua_max"], dt), 3)
        if i > 0:
            ms.append(dt)
    rapport["dessins_moy"] = round(somme / max(1, rapport["images"]), 1)
    rapport["hooks_fin"] = int(F.nbHooks())
    ms.sort()
    rapport["ms_lua_med"] = round(ms[len(ms) // 2], 3) if ms else 0.0
    rapport["erreurs"] = list(en_python(F.erreurs) or [])
    rapport["peints"] = int(F.polys)
    if rapport["hooks_fin"]:
        rapport["erreurs"].append("hooks encore branchés 8 s après le lancement : le sort ne se débranche pas")
    if rapport["dessins_max"] > budget["dessins"]:
        rapport["erreurs"].append("%d appels de dessin sur une image (budget %d)" % (rapport["dessins_max"], budget["dessins"]))
    if rapport["images"] == 0:
        rapport["erreurs"].append("rien n'a été dessiné")
    return rapport


def syntaxe(fichiers):
    L = runtime()
    fautes = []
    for f in fichiers:
        ok = L.eval('function(p) local f, e = loadfile(p); return e end')(chemin_lua(f))
        if ok:
            fautes.append("syntaxe : %s" % ok)
    return fautes


def cmd_controler(a):
    racine = Path(a.lua).resolve()
    fichiers = sorted(racine.rglob("*.lua"))
    fautes = syntaxe(fichiers)
    statiques, notes = regles_statiques(fichiers)
    fautes += statiques
    rapports = []
    if not fautes:
        L = runtime()
        _, rec = charger_noyau(L, racine)
        budget = en_python(rec["budget"])
        for sc in SCENARIOS:
            try:
                r = simuler(racine, *sc, budget=budget)
            except Exception as e:  # erreur Lua à l'exécution
                r = {"scenario": sc[0], "erreurs": ["exécution : %s" % str(e).splitlines()[0][:300]]}
            rapports.append(r)
            fautes += ["[%s] %s" % (sc[0], e) for e in r.get("erreurs", [])]
    if a.json:
        print(json.dumps({"fautes": fautes, "notes": notes, "scenarios": rapports}, ensure_ascii=False, indent=1))
    else:
        for r in rapports:
            if "images" in r:
                print("%-36s %4d images, dessins max %2d (moy %.1f), triangles max %4d, Lua %.2f ms médian, %.2f max (indicatif)" % (
                    r["scenario"], r["images"], r["dessins_max"], r["dessins_moy"], r["tris_max"], r["ms_lua_med"], r["ms_lua_max"]))
        for n in notes:
            print("note : " + n)
        print("\n".join("ERREUR : " + f for f in fautes) if fautes else "contrôle OK : 0 erreur")
    return 1 if fautes else 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows écrirait en cp1252
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("controler")
    c.add_argument("--lua", default=str(LUA))
    c.add_argument("--json", action="store_true")
    t = sub.add_parser("texture")
    t.add_argument("--couleur", default="rouge")
    t.add_argument("--sortie", default="texture_pilier.png")
    p = sub.add_parser("apercu")
    p.add_argument("--couleur", default="rouge")
    p.add_argument("--tenue", type=float, default=3.0)
    p.add_argument("--graine", type=int, default=1234)
    p.add_argument("--sortie", default="apercu_vfx.html")
    pl = sub.add_parser("planche")
    pl.add_argument("apercu")
    pl.add_argument("--sortie", default="planche_vfx")
    fo = sub.add_parser("formes", help="générateur de formes (sh_formes.lua) -> OBJ + bilan")
    fo.add_argument("sorte", choices=["roche", "eclat", "dalle", "anneau", "lame", "plaques"])
    fo.add_argument("--graine", type=int, default=1)
    fo.add_argument("--largeur", type=float, default=18)
    fo.add_argument("--hauteur", type=float, default=60)
    fo.add_argument("--pointe", type=float, nargs=2, default=[0.5, 0.8])
    fo.add_argument("--nombre", type=int, default=12)
    fo.add_argument("--rayon", type=float, default=60)
    fo.add_argument("--longueur", type=float, default=30)
    fo.add_argument("--epaisseur", type=float, default=6)
    fo.add_argument("--courbe", type=float, default=20)
    fo.add_argument("--sortie", default="forme.obj")
    a = ap.parse_args(argv)
    return {"controler": cmd_controler, "texture": cmd_texture, "apercu": cmd_apercu, "planche": cmd_planche, "formes": cmd_formes}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
