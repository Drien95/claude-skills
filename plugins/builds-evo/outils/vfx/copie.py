#!/usr/bin/env python3
"""Copier une attaque d'anime image contre image, à 0 jeton de modèle (méthode d'Ultimo Tope Patada, 14/12/2026).

Le modèle ne regarde plus 80 paires : le script note chaque paire vidéo/aperçu et ne montre que les pires.

Usage :
  python copie.py decouper VIDEO --sortie D [--debut 0] [--fin 67] [--ips 12]
        images 12 i/s (D/v_0000.jpg...) + planches de 2 s (D/planche_XXs.jpg) + survol 4 i/s (D/survol.jpg)
  python copie.py capturer PAGE.html --sortie D [--vue camera] [--debut 0] [--fin 13] [--ips 12] [--largeur 480]
        captures de l'aperçu three.js à 12 i/s (D/a_0000.png). La page expose window.__etat(t) et window.__vue(v).
  python copie.py paires --video VIDEO --apercu D --carte carte.json --sortie D2 [--pires 6] [--ips 12]
        paires vidéo/aperçu notées (scores.csv, moyenne par passage), planche des pires seulement (pires.jpg)
  python copie.py flipbook D --sortie atlas.png [--colonnes 8] [--taille 256] [--motif a_*.png]
        atlas PNG pour GMod (Material("x.png") le lit) + atlas.json (cases, i/s) + extrait Lua
  python copie.py sons VIDEO --carte sons.json --sortie D [--sans-voix]
        bande extraite, voix retirées (audio-separator si installé, sinon rien), montage calé sur la timeline

carte.json (paires) : [[t_apercu, t_video, "nom du passage"], ...] trié ; chaque image de l'aperçu prend le dernier
repère <= t et avance en temps réel dans la vidéo. sons.json : [[t_dest, t_source, durée], ...].
Scores (0 à 1) : couleurs, clair_obscur (ressemblance.py) et contours (corrélation des bords 32 x 18) ; note = moyenne.
Nécessite ffmpeg, Pillow ; Playwright pour capturer. Sur le PC c'est plus rapide (GPU) que dans le cloud (rendu logiciel).
"""
import argparse
import csv
import glob
import json
import shutil
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))


# ---------- utilitaires purs (testés) ----------
def temps_source(carte, t):
    """Temps vidéo et nom du passage pour l'instant t de l'aperçu (dernier repère <= t)."""
    if not carte:
        return t, ""
    rep = carte[0]
    for r in carte:
        if r[0] <= t + 1e-6:
            rep = r
    nom = rep[2] if len(rep) > 2 else ""
    return rep[1] + (t - rep[0]), nom


def images(debut, fin, ips):
    """Numéros d'images (temps = n / ips) de debut à fin inclus."""
    return list(range(round(debut * ips), round(fin * ips) + 1))


def contours(im, taille=(32, 18)):
    """Carte des bords (gradient de luminance) normalisée, pour comparer les FORMES sans les couleurs."""
    from PIL import Image, ImageFilter
    g = im.convert("L").resize((taille[0] * 4, taille[1] * 4), Image.Resampling.BILINEAR).filter(ImageFilter.FIND_EDGES)
    g = g.resize(taille, Image.Resampling.BOX)
    px = list(g.get_flattened_data()) if hasattr(g, "get_flattened_data") else list(g.getdata())
    return [x / 255 for x in px]


def noter(ref, im):
    """Scores d'une paire (ref = vidéo, im = aperçu)."""
    import ressemblance as rs
    r = rs.comparer(ref, im)
    bords = max(0.0, rs.correlation(contours(ref), contours(im)))
    note = round((r["couleurs"] + r["clair_obscur"] + bords) / 3, 3)
    return {"couleurs": r["couleurs"], "clair_obscur": r["clair_obscur"], "contours": round(bords, 2), "note": note}


def pires(lignes, n):
    """Les n paires de plus basse note, gardées espacées (pas deux images voisines du même creux)."""
    tri = sorted(lignes, key=lambda x: x["note"])
    choix = []
    for l in tri:
        if all(abs(l["n"] - c["n"]) > 3 for c in choix):
            choix.append(l)
        if len(choix) >= n:
            break
    return sorted(choix, key=lambda x: x["n"])


def par_passage(lignes):
    """Note moyenne par passage, du pire au meilleur."""
    d = {}
    for l in lignes:
        d.setdefault(l["passage"], []).append(l["note"])
    return sorted(((k, round(sum(v) / len(v), 3), len(v)) for k, v in d.items()), key=lambda x: x[1])


def disposition_atlas(n, colonnes):
    """(colonnes, lignes) d'un atlas de n cases."""
    colonnes = max(1, min(colonnes, n))
    return colonnes, (n + colonnes - 1) // colonnes


# ---------- ffmpeg ----------
def ffmpeg():
    f = shutil.which("ffmpeg")
    if not f:
        sys.exit("ffmpeg introuvable (winget install ffmpeg, ou apt install ffmpeg)")
    return f


def image_video(video, t, sortie, largeur=320):
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-ss", "%.3f" % max(0, t), "-i", str(video), "-frames:v", "1",
                    "-vf", "scale=%d:-2" % largeur, str(sortie)], check=True)


def cmd_decouper(a):
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    f = ffmpeg()
    duree = a.fin - a.debut
    subprocess.run([f, "-loglevel", "error", "-y", "-ss", str(a.debut), "-t", str(duree), "-i", a.video,
                    "-vf", "fps=%g,scale=480:-2" % a.ips, "-q:v", "4", str(d / "v_%04d.jpg")], check=True)
    txt = "drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=14:fontcolor=white:box=1:boxcolor=black"
    s = a.debut
    while s < a.fin:
        subprocess.run([f, "-loglevel", "error", "-y", "-ss", str(s), "-t", "2", "-i", a.video, "-vf",
                        "fps=%g,scale=320:-2,%s,tile=6x4" % (a.ips, txt), "-frames:v", "1", "-q:v", "4",
                        str(d / ("planche_%02ds.jpg" % int(s)))], check=True)
        s += 2
    subprocess.run([f, "-loglevel", "error", "-y", "-ss", str(a.debut), "-t", str(min(duree, 24)), "-i", a.video, "-vf",
                    "fps=4,scale=240:-2,%s,tile=8x12" % txt, "-frames:v", "1", "-q:v", "4", str(d / "survol.jpg")], check=True)
    n = len(glob.glob(str(d / "v_*.jpg")))
    print("%d images à %g i/s dans %s ; planches de 2 s et survol.jpg (4 i/s, 24 s max)" % (n, a.ips, d))


# ---------- captures de l'aperçu ----------
CACHE_UI = "button,select,input,header,footer,#ui,.ui,#hint,h1,.titre{display:none!important}"


def cmd_capturer(a):
    import capturer_maquette as cm
    sp = cm.charger_playwright()
    if not sp:
        sys.exit("Playwright manque : pip install playwright")
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    page_url = Path(a.page).resolve().as_uri()
    three = cm.trouver_three()
    with sp() as p:
        nav = p.chromium.launch(executable_path=cm.trouver_chrome(),
                                args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] if a.logiciel else [])
        pg = nav.new_page(viewport={"width": a.largeur, "height": round(a.largeur * 9 / 16)})
        erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)[:200]))
        if three:
            js = (Path(three) / "build" / "three.min.js").read_text(encoding="utf-8")
            pg.route("**/three.min.js", lambda r: r.fulfill(body=js, content_type="application/javascript"))
        pg.goto(page_url)
        pg.wait_for_timeout(1500)
        pg.add_style_tag(content=a.cacher or CACHE_UI)
        if a.vue:
            pg.evaluate("v => window.__vue && window.__vue(v)", a.vue)
        nb = 0
        for n in images(a.debut, a.fin, a.ips):
            t = n / a.ips
            pg.evaluate("t => window.__etat(t)", t)
            pg.wait_for_timeout(40)
            pg.evaluate("t => window.__etat(t)", t)
            pg.screenshot(path=str(d / ("a_%04d.png" % n)))
            nb += 1
        nav.close()
    print("%d captures (%s) dans %s ; erreurs de page : %s" % (nb, a.vue or "vue par défaut", d, erreurs[:3] or "aucune"))
    return 1 if erreurs else 0


# ---------- paires notées ----------
def planche_paires(lignes, dossier, sortie, apercu):
    from PIL import Image, ImageDraw
    w, h = 320, 180
    pl = Image.new("RGB", (w * 2, h * len(lignes)), "black")
    for i, l in enumerate(lignes):
        v = Image.open(dossier / ("v_%04d.jpg" % l["n"])).convert("RGB").resize((w, h))
        ap = Image.open(apercu / l["fichier"]).convert("RGB").resize((w, h))
        pl.paste(v, (0, i * h))
        pl.paste(ap, (w, i * h))
        dr = ImageDraw.Draw(pl)
        dr.rectangle([0, i * h + h - 18, w * 2, i * h + h], fill="black")
        dr.text((4, i * h + h - 16), "video %.2fs | apercu %.2fs | %s | note %.2f (coul %.2f, forme %.2f, bords %.2f)" % (
            l["t_video"], l["t"], l["passage"], l["note"], l["couleurs"], l["clair_obscur"], l["contours"]), fill="white")
    pl.save(sortie, quality=85)


def cmd_paires(a):
    from PIL import Image
    carte = json.loads(Path(a.carte).read_text(encoding="utf-8"))
    ap = Path(a.apercu)
    d = Path(a.sortie)
    vd = d / "video"
    vd.mkdir(parents=True, exist_ok=True)
    lignes = []
    for f in sorted(ap.glob("a_*.png")):
        n = int(f.stem[2:])
        t = n / a.ips
        tv, nom = temps_source(carte, t)
        img_v = vd / ("v_%04d.jpg" % n)
        if not img_v.exists():
            image_video(a.video, tv, img_v)
        s = noter(Image.open(img_v), Image.open(f))
        lignes.append(dict(n=n, t=round(t, 3), t_video=round(tv, 3), passage=nom, fichier=f.name, **s))
    if not lignes:
        sys.exit("aucune capture a_*.png dans %s" % ap)
    with open(d / "scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    pp = pires(lignes, a.pires)
    planche_paires(pp, vd, d / "pires.jpg", ap)
    print("%d paires notées, moyenne %.2f -> %s" % (len(lignes), sum(l["note"] for l in lignes) / len(lignes), d / "scores.csv"))
    print("Passages du pire au meilleur :")
    for nom, m, k in par_passage(lignes):
        print("  %-24s %.2f (%d images)" % (nom or "-", m, k))
    print("Pires paires (planche %s, la SEULE image à regarder) :" % (d / "pires.jpg"))
    for l in pp:
        print("  aperçu %.2fs / vidéo %.2fs  %s  note %.2f" % (l["t"], l["t_video"], l["passage"], l["note"]))


# ---------- flipbook ----------
def cmd_flipbook(a):
    from PIL import Image
    fichiers = sorted(Path(a.dossier).glob(a.motif))
    if not fichiers:
        sys.exit("aucune image %s dans %s" % (a.motif, a.dossier))
    c, l = disposition_atlas(len(fichiers), a.colonnes)
    t = a.taille
    atlas = Image.new("RGBA", (c * t, l * t), (0, 0, 0, 0))
    for i, f in enumerate(fichiers):
        im = Image.open(f).convert("RGBA")
        im.thumbnail((t, t))
        atlas.paste(im, ((i % c) * t + (t - im.width) // 2, (i // c) * t + (t - im.height) // 2))
    s = Path(a.sortie)
    atlas.save(s)
    info = {"cases": len(fichiers), "colonnes": c, "lignes": l, "taille": t, "ips": a.ips}
    s.with_suffix(".json").write_text(json.dumps(info), encoding="utf-8")
    print("atlas %s : %d cases (%d x %d de %d px), %g i/s" % (s, len(fichiers), c, l, t, a.ips))
    print("Lua : local mat = Material(\"<dossier>/%s\", \"smooth\") ; case = math.floor(t * %g) %% %d ;" % (s.name, a.ips, len(fichiers)))
    print("      u0 = (case %% %d) / %d ; v0 = math.floor(case / %d) / %d ; surface.DrawTexturedRectUV(x, y, w, h, u0, v0, u0 + %g, v0 + %g)"
          % (c, c, c, l, 1 / c, 1 / l))


# ---------- sons ----------
def cmd_sons(a):
    f = ffmpeg()
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    brut = d / "bande.wav"
    subprocess.run([f, "-loglevel", "error", "-y", "-i", a.video, "-vn", "-ac", "2", "-ar", "44100", str(brut)], check=True)
    source = brut
    if a.sans_voix:
        if shutil.which("audio-separator"):
            subprocess.run(["audio-separator", str(brut), "-m", "Kim_Vocal_2.onnx", "--output_dir", str(d),
                            "--single_stem", "Instrumental"], check=True)
            inst = sorted(d.glob("*Instrumental*.wav"))
            if inst:
                source = inst[-1]
        else:
            print("audio-separator absent (pip install \"audio-separator[cpu]\") : voix gardées", file=sys.stderr)
    carte = json.loads(Path(a.carte).read_text(encoding="utf-8"))
    entrees, filtres = [], []
    for i, (dest, src, duree) in enumerate(carte):
        entrees += ["-ss", "%.3f" % src, "-t", "%.3f" % duree, "-i", str(source)]
        ms = int(dest * 1000)
        filtres.append("[%d]afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.08,adelay=%d|%d[s%d]" % (i, max(0, duree - 0.08), ms, ms, i))
    mix = "".join("[s%d]" % i for i in range(len(carte))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.95" % len(carte)
    subprocess.run([f, "-loglevel", "error", "-y", *entrees, "-filter_complex", ";".join(filtres) + ";" + mix, str(d / "montage.wav")], check=True)
    subprocess.run([f, "-loglevel", "error", "-y", "-i", str(d / "montage.wav"), "-q:a", "4", str(d / "montage.mp3")], check=True)
    print("montage %s (+ .mp3), %d morceaux, source %s" % (d / "montage.wav", len(carte), source.name))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("decouper")
    x.add_argument("video"); x.add_argument("--sortie", required=True)
    x.add_argument("--debut", type=float, default=0); x.add_argument("--fin", type=float, default=60); x.add_argument("--ips", type=float, default=12)
    x = sp.add_parser("capturer")
    x.add_argument("page"); x.add_argument("--sortie", required=True); x.add_argument("--vue", default="camera")
    x.add_argument("--debut", type=float, default=0); x.add_argument("--fin", type=float, default=13); x.add_argument("--ips", type=float, default=12)
    x.add_argument("--largeur", type=int, default=480); x.add_argument("--cacher", default=None)
    x.add_argument("--logiciel", action="store_true", help="rendu WebGL logiciel (cloud sans GPU)")
    x = sp.add_parser("paires")
    x.add_argument("--video", required=True); x.add_argument("--apercu", required=True); x.add_argument("--carte", required=True)
    x.add_argument("--sortie", required=True); x.add_argument("--pires", type=int, default=6); x.add_argument("--ips", type=float, default=12)
    x = sp.add_parser("flipbook")
    x.add_argument("dossier"); x.add_argument("--sortie", required=True); x.add_argument("--colonnes", type=int, default=8)
    x.add_argument("--taille", type=int, default=256); x.add_argument("--motif", default="a_*.png"); x.add_argument("--ips", type=float, default=12)
    x = sp.add_parser("sons")
    x.add_argument("video"); x.add_argument("--carte", required=True); x.add_argument("--sortie", required=True)
    x.add_argument("--sans-voix", action="store_true")
    a = p.parse_args(argv)
    return {"decouper": cmd_decouper, "capturer": cmd_capturer, "paires": cmd_paires, "flipbook": cmd_flipbook, "sons": cmd_sons}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
