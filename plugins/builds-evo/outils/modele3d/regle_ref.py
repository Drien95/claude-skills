#!/usr/bin/env python3
"""Règle posée sur une réf 2D, AVANT de modeler (skill modele-3d, étape 0, point 3).

    python regle_ref.py ref.png --hauteur-m 1.75 [--tete-m 0.23] [--repere epaule=412,310 ...]
                        [--rogner x0,y0,x1,y1] [--bandes 10] [--sortie regle.png] [--json]

Sert à remplacer « je devine les tailles à l'œil » par des mesures : le sujet est isolé du fond (canal alpha, sinon
distance à la couleur du fond), sa hauteur en pixels est mise égale à --hauteur-m (échelle m/px), puis :
- `regle.png` : la réf avec une règle graduée en mètres depuis le sol (et en têtes avec --tete-m), l'axe du sujet et sa
  boîte ; c'est cette image qu'on regarde pour repérer les points (épaule, genou, pointe d'épaulette...) ;
- chaque `--repere nom=x,y` (pixels de la réf d'origine) est converti en hauteur au-dessus du sol et écart à l'axe, en m ;
- l'épaisseur du sujet par bande de hauteur (surface de la bande / largeur de la boîte), pour la table de proportions.
Sortie : tableau Markdown à coller dans `cible-modele.md` (point 4), ou --json. Pillow seulement.

À savoir : les dimensions ne se mesurent que sur une vue orthographique (planche face/profil). Une image en perspective
donne la silhouette et les détails, pas les tailles. Ombre au sol, légendes, règle dessinée sur la réf : les rogner
(--rogner) ou le masque les prend pour le sujet. Code de sortie : 0 mesuré, 2 image illisible ou sujet introuvable.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def masque(im, seuil=40):
    """Silhouette du sujet : image « L » 0/255. Alpha si l'image en a un utile, sinon écart à la couleur du fond."""
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        alpha = im.convert("RGBA").getchannel("A")
        if alpha.getextrema()[0] < 255:
            return alpha.point(lambda v: 255 if v > 128 else 0)
    rgb = im.convert("RGB")
    w, h = rgb.size
    n = max(2, min(w, h) // 50)
    coins = [rgb.getpixel(p) for x0 in (0, w - n) for y0 in (0, h - n)
             for p in ((x0 + i, y0 + j) for i in range(n) for j in range(n))]
    fond = tuple(sorted(c[k] for c in coins)[len(coins) // 2] for k in range(3))
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, fond))
    r, g, b = diff.split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > seuil else 0)
    return m.filter(ImageFilter.MedianFilter(3))


def boite(m):
    """(x0, y0, x1, y1) du sujet, x1 et y1 exclus ; None si le masque est vide."""
    return m.getbbox()


def epaisseurs(m, bbox, bandes):
    """Épaisseur moyenne du sujet par bande, DU SOL VERS LE HAUT, en fraction de la largeur de la boîte."""
    x0, y0, x1, y1 = bbox
    larg, haut = x1 - x0, y1 - y0
    out = []
    for i in range(bandes):
        b1 = y1 - round(i * haut / bandes)
        b0 = y1 - round((i + 1) * haut / bandes)
        if b1 <= b0:
            out.append(0.0)
            continue
        bande = m.crop((x0, b0, x1, b1))
        out.append(round(bande.histogram()[255] / (larg * (b1 - b0)), 4))
    return out


def pas_regle(hauteur_m):
    for p in (0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1.0, 2.0, 5.0):
        if hauteur_m / p <= 20:
            return p
    return 10.0


def mesurer(chemin, hauteur_m, tete_m=None, reperes=None, rogner=None, bandes=10, sortie=None, seuil=40):
    im = Image.open(chemin)
    im.load()
    dx = dy = 0
    if rogner:
        im = im.crop(rogner)
        dx, dy = rogner[0], rogner[1]
    m = masque(im, seuil)
    bb = boite(m)
    if bb is None:
        raise ValueError("sujet introuvable (masque vide) : réf sur fond uni ou avec canal alpha, ou régler seuil")
    x0, y0, x1, y1 = bb
    echelle = hauteur_m / (y1 - y0)  # m par pixel
    axe = (x0 + x1) / 2
    res = {
        "image": str(chemin), "hauteur_m": hauteur_m, "echelle_m_par_px": round(echelle, 6),
        "boite_px": [x0 + dx, y0 + dy, x1 + dx, y1 + dy],
        "largeur_m": round((x1 - x0) * echelle, 4), "rapport_largeur_hauteur": round((x1 - x0) / (y1 - y0), 4),
        "bandes": [{"de_pct": round(100 * i / bandes), "a_pct": round(100 * (i + 1) / bandes), "epaisseur": e}
                   for i, e in enumerate(epaisseurs(m, bb, bandes))],
        "reperes": [],
    }
    if tete_m:
        res["hauteur_en_tetes"] = round(hauteur_m / tete_m, 2)
    for nom, (px, py) in (reperes or {}).items():
        lx, ly = px - dx, py - dy
        h = (y1 - ly) * echelle
        res["reperes"].append({"nom": nom, "hauteur_m": round(h, 4), "hauteur_pct": round(100 * h / hauteur_m, 1),
                               "ecart_axe_m": round((lx - axe) * echelle, 4),
                               **({"hauteur_tetes": round(h / tete_m, 2)} if tete_m else {})})
    if sortie:
        dessiner(im, m, bb, axe, echelle, hauteur_m, tete_m, res["reperes"], reperes or {}, dx, dy).save(sortie)
        res["regle"] = str(sortie)
    return res


def dessiner(im, m, bb, axe, echelle, hauteur_m, tete_m, mesures, reperes, dx, dy):
    x0, y0, x1, y1 = bb
    base = im.convert("RGB")
    d = ImageDraw.Draw(base, "RGBA")
    d.rectangle(bb, outline=(255, 0, 0, 255))
    d.line([(axe, y0 - 6), (axe, y1 + 6)], fill=(0, 160, 255, 200))
    pas = pas_regle(hauteur_m)
    k = 0
    while k * pas <= hauteur_m + 1e-9:
        y = y1 - k * pas / echelle
        fort = (k % 5 == 0)
        d.line([(0, y), (base.width, y)], fill=(255, 0, 255, 120 if fort else 50))
        d.text((2, y - 10), f"{k * pas:.2f} m", fill=(255, 0, 255, 255))
        k += 1
    if tete_m:
        t = 1
        while t * tete_m <= hauteur_m + 1e-9:
            y = y1 - t * tete_m / echelle
            d.line([(base.width - 40, y), (base.width, y)], fill=(255, 140, 0, 255), width=2)
            d.text((base.width - 38, y - 11), f"{t} t", fill=(255, 140, 0, 255))
            t += 1
    for mes in mesures:
        px, py = reperes[mes["nom"]]
        px, py = px - dx, py - dy
        d.ellipse([px - 4, py - 4, px + 4, py + 4], outline=(0, 200, 0, 255), width=2)
        d.text((px + 6, py - 6), f"{mes['nom']} {mes['hauteur_m']:.2f}", fill=(0, 200, 0, 255))
    return base


def tableau(res):
    lignes = ["| partie | hauteur (m) | % de la hauteur | écart à l'axe (m) |", "|---|---|---|---|",
              f"| sujet entier | {res['hauteur_m']} | 100 | largeur {res['largeur_m']} (rapport {res['rapport_largeur_hauteur']}) |"]
    for r in res["reperes"]:
        lignes.append(f"| {r['nom']} | {r['hauteur_m']} | {r['hauteur_pct']} | {r['ecart_axe_m']} |")
    lignes += ["", "Épaisseur par bande (du sol vers le haut, en fraction de la largeur de la boîte) :",
               "| bande (% hauteur) | épaisseur |", "|---|---|"]
    lignes += [f"| {b['de_pct']} à {b['a_pct']} | {b['epaisseur']} |" for b in res["bandes"]]
    return "\n".join(lignes)


def lire_reperes(liste):
    out = {}
    for s in liste or []:
        nom, _, xy = s.partition("=")
        x, _, y = xy.partition(",")
        out[nom.strip()] = (float(x), float(y))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("image")
    ap.add_argument("--hauteur-m", type=float, required=True, help="hauteur réelle du sujet entier, en mètres")
    ap.add_argument("--tete-m", type=float, help="hauteur d'une tête, pour graduer en têtes")
    ap.add_argument("--repere", action="append", metavar="nom=x,y", help="point de la réf en pixels (répétable)")
    ap.add_argument("--rogner", help="x0,y0,x1,y1 : zone de la réf à garder (retire ombre, légendes)")
    ap.add_argument("--bandes", type=int, default=10)
    ap.add_argument("--seuil", type=int, default=40, help="écart de couleur au fond pour être sujet (0-255)")
    ap.add_argument("--sortie", default="regle.png")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        rogner = tuple(int(v) for v in a.rogner.split(",")) if a.rogner else None
        res = mesurer(a.image, a.hauteur_m, a.tete_m, lire_reperes(a.repere), rogner, a.bandes, a.sortie, a.seuil)
    except (OSError, ValueError) as e:
        print(f"regle_ref : {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else tableau(res) + f"\n\nRègle : {a.sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
