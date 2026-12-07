#!/usr/bin/env python3
"""Planche : plusieurs images (rendus, photos, captures) ou une vidéo sur UNE image, pour une seule lecture.

    python planche.py images <image|dossier> [...] [--ref ref.png] [-o planche.png]
    python planche.py video <vidéo> [--n 12] [--debut 0] [--fin <s>] [--ref ref.png] [-o planche-video.png]

Pourquoi : une image lue coûte ~1 500 jetons ; 12 vues lues une par une ~18 000, la même planche ~1 500 à 3 000.
Claude ne lit pas une vidéo : on en tire n images à intervalles réguliers, horodatées.
Chaque case porte son nom (fichier ou mm:ss) ; la réf, si donnée, est la 1re case, marquée RÉF.
Le nom de sortie commence par « planche » (le hook budget de builds-evo fait lire la planche, pas les captures).
Côté long ≤ 1 568 px par défaut : au-delà, l'image est réduite à la lecture et les jetons sont perdus.
Nécessite Pillow ; la vidéo demande aussi ffmpeg et ffprobe dans le PATH.
"""
import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = None

IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
BANDE = 22


def lister(entrees):
    fichiers = []
    for e in entrees:
        p = Path(e)
        if p.is_dir():
            fichiers += sorted(f for f in p.iterdir()
                               if f.suffix.lower() in IMAGES and not f.name.lower().startswith("planche"))
        elif p.suffix.lower() in IMAGES and p.is_file():
            fichiers.append(p)
        else:
            raise SystemExit("Pas une image ni un dossier : %s" % e)
    if not fichiers:
        raise SystemExit("Aucune image trouvée.")
    return fichiers


def police(taille):
    for nom in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def grille(n, ratio):
    """Colonnes et lignes qui rapprochent la planche d'un carré, cases au ratio largeur/hauteur donné."""
    meilleur = None
    for col in range(1, n + 1):
        lig = math.ceil(n / col)
        forme = (col * ratio) / lig
        ecart = abs(math.log(forme))
        if meilleur is None or ecart <= meilleur[0] + 1e-9:  # à égalité, plus large que haut
            meilleur = (ecart, col, lig)
    return meilleur[1], meilleur[2]


def composer(cases, sortie, cote=1568, titre=None):
    """cases : liste de (image PIL, étiquette). Écrit la planche et rend (largeur, hauteur)."""
    ratio = sum(im.width / im.height for im, _ in cases) / len(cases)
    col, lig = grille(len(cases), ratio)
    haut_titre = BANDE + 6 if titre else 0
    # taille de case qui tient dans le côté maxi
    larg_case = max(16, min(cote // col, int(((cote - haut_titre) / lig - BANDE) * ratio)))
    haut_img = max(1, int(larg_case / ratio))
    haut_case = haut_img + BANDE
    W, H = col * larg_case, lig * haut_case + haut_titre
    planche = Image.new("RGB", (W, H), (24, 24, 24))
    d = ImageDraw.Draw(planche)
    f = police(max(11, BANDE - 8))
    if titre:
        d.text((6, 4), titre, fill=(240, 240, 240), font=f)
    for i, (im, etiquette) in enumerate(cases):
        x, y = (i % col) * larg_case, (i // col) * haut_case + haut_titre
        vignette = im.convert("RGB")
        vignette.thumbnail((larg_case - 4, haut_img - 2))
        planche.paste(vignette, (x + (larg_case - vignette.width) // 2, y + BANDE + (haut_img - vignette.height) // 2))
        couleur = (255, 210, 60) if etiquette.startswith("RÉF") else (230, 230, 230)
        d.text((x + 4, y + 3), etiquette, fill=couleur, font=f)
        d.rectangle([x, y, x + larg_case - 1, y + haut_case - 1], outline=(70, 70, 70))
    sortie = Path(sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    planche.save(sortie)
    return W, H


def nom_sortie(o, defaut, base):
    p = Path(o) if o else Path(base) / defaut
    if not p.name.lower().startswith("planche"):
        p = p.with_name("planche-" + p.name)
    return p


def duree(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise SystemExit("Durée illisible (ffprobe) : %s" % (r.stderr.strip() or video))


def horodatage(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)


def images_video(video, n, debut, fin, dossier):
    d = duree(video)
    fin = d if fin is None else min(fin, d)
    if fin <= debut:
        raise SystemExit("Plage vide : début %.2f s, fin %.2f s (durée %.2f s)." % (debut, fin, d))
    sorties = []
    for i in range(n):
        t = debut + (fin - debut) * (i + 0.5) / n
        img = Path(dossier) / ("image_%03d.jpg" % i)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=640:-2", "-q:v", "3", str(img)], check=True)
        if img.exists():
            sorties.append((img, horodatage(t)))
    if not sorties:
        raise SystemExit("ffmpeg n'a sorti aucune image de %s." % video)
    return sorties


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sous = ap.add_subparsers(dest="mode", required=True)
    a = sous.add_parser("images")
    a.add_argument("entrees", nargs="+")
    v = sous.add_parser("video")
    v.add_argument("video")
    v.add_argument("--n", type=int, default=12)
    v.add_argument("--debut", type=float, default=0.0)
    v.add_argument("--fin", type=float)
    for s in (a, v):
        s.add_argument("--ref", help="image de référence, 1re case")
        s.add_argument("-o", "--sortie")
        s.add_argument("--cote", type=int, default=1568)
        s.add_argument("--titre")
    x = ap.parse_args(argv)
    if Image is None:
        print("Pillow absent : pip install pillow")
        return 2
    cases = []
    if x.ref:
        cases.append((Image.open(x.ref), "RÉF " + Path(x.ref).stem))
    if x.mode == "images":
        fichiers = lister(x.entrees)
        for f in fichiers:
            cases.append((Image.open(f), f.stem))
        base = fichiers[0].parent
        sortie = nom_sortie(x.sortie, "planche.png", base)
        W, H = composer(cases, sortie, x.cote, x.titre)
    else:
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            print("ffmpeg et ffprobe sont nécessaires pour une vidéo (winget install Gyan.FFmpeg).")
            return 2
        if x.n < 1 or x.n > 36:
            print("--n entre 1 et 36 (au-delà, les cases deviennent illisibles).")
            return 2
        with tempfile.TemporaryDirectory() as tmp:
            for img, t in images_video(x.video, x.n, x.debut, x.fin, tmp):
                im = Image.open(img)
                im.load()
                cases.append((im, t))
            sortie = nom_sortie(x.sortie, "planche-" + Path(x.video).stem + ".png", Path(x.video).parent)
            W, H = composer(cases, sortie, x.cote, x.titre or Path(x.video).name)
    print("%s : %d cases, %d x %d px, ~%d jetons à la lecture" % (sortie, len(cases), W, H, W * H // 750))
    return 0


if __name__ == "__main__":
    sys.exit(main())
