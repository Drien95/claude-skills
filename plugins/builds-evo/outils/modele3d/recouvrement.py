#!/usr/bin/env python3
"""Recouvrement de silhouette entre la réf et un rendu du modèle, avec les écarts en mesures (skill modele-3d, étape 3).

    python recouvrement.py ref.png rendu.png [--niveau blockout|formes] [--bandes 20] [--sortie diff.png]
                           [--rapport recouvrement.json] [--json]

`rendu.png` : une vue de `vues_modele.py` prise du même point de vue que la réf (face avec face, profil avec profil).
Les deux silhouettes sont isolées du fond, rognées à leur boîte, le rendu est mis à la hauteur de la réf (échelle
UNIQUE : un modèle trop large ou trop étroit se voit), posées sur la même ligne de sol et centrées. Sortie :
- recouvrement (IoU) et écart de rapport largeur/hauteur : un modèle trop court ou trop large avec un bon IoU de boîte
  est attrapé par ce dernier (alignement par boîte seule = angle mort) ;
- épaisseur par bande de hauteur, écart par bande en points de la largeur de la réf, avec la hauteur (du sol) où il se trouve ;
- `diff.png` : rouge = réf seule (il manque de la matière), bleu = rendu seul (en trop), gris = les deux.
Tolérances : blockout IoU >= 0,85, bandes à 0,05 et rapport à 5 % ; formes IoU >= 0,90, bandes 0,03 et rapport 2 %.
Écrit `recouvrement.json` (--rapport) : `controle_modele.py` le lit et refuse un modèle à réf 2D sans lui.
Code 1 = hors tolérance (corriger les constantes du script du modèle, refaire le rendu, relancer).

LIMITE : une silhouette qui colle peut cacher une pièce mal placée à l'INTÉRIEUR (bras devant le torse, plaque
décalée). Après ce score, regarder la planche : face, profil, 3/4 et gros plans. Pillow seulement.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops

from regle_ref import boite, masque

NIVEAUX = {"blockout": (0.85, 0.05, 0.05), "formes": (0.90, 0.03, 0.02)}  # IoU mini, bande (points), rapport (relatif)


def aligner(m_ref, m_mod):
    """Deux masques « L » de même taille : réf rognée, rendu mis à la hauteur de la réf, sol commun, centrés."""
    br, bm = boite(m_ref), boite(m_mod)
    if br is None or bm is None:
        raise ValueError("silhouette introuvable dans " + ("la réf" if br is None else "le rendu")
                         + " (fond uni requis ; essayer --seuil)")
    ref = m_ref.crop(br)
    mod = m_mod.crop(bm)
    w_r, h_r = ref.size
    w_m, h_m = mod.size
    k = h_r / h_m
    mod = mod.resize((max(1, round(w_m * k)), h_r), Image.Resampling.NEAREST)
    w = max(w_r, mod.width)
    a = Image.new("L", (w, h_r), 0)
    b = Image.new("L", (w, h_r), 0)
    a.paste(ref, ((w - w_r) // 2, 0))
    b.paste(mod, ((w - mod.width) // 2, 0))
    return a, b, w_r, (w_m * k)


def aire(m):
    return m.histogram()[255]


def comparer(ref, rendu, niveau="blockout", bandes=20, seuil=40, sortie=None):
    iou_min, tol_bande, tol_rapport = NIVEAUX[niveau]
    im_r, im_m = Image.open(ref), Image.open(rendu)
    im_r.load()
    im_m.load()
    a, b, w_ref, w_mod = aligner(masque(im_r, seuil), masque(im_m, seuil))
    w, h = a.size
    inter = aire(ImageChops.darker(a, b))
    union = aire(ImageChops.lighter(a, b))
    iou = inter / union if union else 0.0
    rapport = (w_mod / w_ref) - 1  # écart de largeur à hauteur égale
    ecarts = []
    for i in range(bandes):
        b1 = h - round(i * h / bandes)
        b0 = h - round((i + 1) * h / bandes)
        if b1 <= b0:
            continue
        sa = aire(a.crop((0, b0, w, b1))) / (w_ref * (b1 - b0))
        sb = aire(b.crop((0, b0, w, b1))) / (w_ref * (b1 - b0))
        ecarts.append({"de_pct": round(100 * i / bandes), "a_pct": round(100 * (i + 1) / bandes),
                       "ref": round(sa, 3), "rendu": round(sb, 3), "ecart": round(sb - sa, 3)})
    erreurs = []
    if iou < iou_min:
        erreurs.append(f"recouvrement {iou:.3f} < {iou_min}")
    if abs(rapport) > tol_rapport:
        erreurs.append(f"rapport largeur/hauteur {rapport:+.1%} (tolérance {tol_rapport:.0%}) : modèle "
                       + ("trop large" if rapport > 0 else "trop étroit") + " pour sa hauteur")
    pires = sorted((e for e in ecarts if abs(e["ecart"]) > tol_bande), key=lambda e: -abs(e["ecart"]))
    for e in pires[:5]:
        erreurs.append(f"de {e['de_pct']} à {e['a_pct']} % de la hauteur (depuis le sol) : rendu {e['ecart']:+.3f} "
                       f"de la largeur de la réf, {'trop de matière' if e['ecart'] > 0 else 'il en manque'}")
    if sortie:
        diff = Image.new("RGB", a.size, (255, 255, 255))
        diff.paste((170, 170, 170), mask=ImageChops.darker(a, b))
        diff.paste((230, 40, 40), mask=ImageChops.subtract(a, b))  # réf seule
        diff.paste((40, 80, 230), mask=ImageChops.subtract(b, a))  # rendu seul
        diff.save(sortie)
    return {"niveau": niveau, "iou": round(iou, 4), "iou_min": iou_min, "ecart_rapport": round(rapport, 4),
            "bandes": ecarts, "erreurs": erreurs, "ok": not erreurs, **({"diff": str(sortie)} if sortie else {})}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ref")
    ap.add_argument("rendu")
    ap.add_argument("--niveau", choices=NIVEAUX, default="blockout")
    ap.add_argument("--bandes", type=int, default=20)
    ap.add_argument("--seuil", type=int, default=40)
    ap.add_argument("--sortie", default="diff.png")
    ap.add_argument("--rapport", default="recouvrement.json", help="rapport lu par controle_modele.py (\"\" = pas écrit)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = comparer(a.ref, a.rendu, a.niveau, a.bandes, a.seuil, a.sortie)
    except (OSError, ValueError) as e:
        print(f"recouvrement : {e}", file=sys.stderr)
        return 2
    if a.rapport:
        res["ref"], res["rendu"] = str(a.ref), str(a.rendu)
        Path(a.rapport).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f"recouvrement {res['iou']:.3f} (min {res['iou_min']}), rapport largeur/hauteur {res['ecart_rapport']:+.1%}")
        print("\n".join("  - " + e for e in res["erreurs"]) or "  dans la tolérance")
        print(f"diff : {a.sortie} (rouge = réf seule, bleu = rendu seul). "
              "Contrôler aussi l'intérieur sur la planche : la silhouette ne voit pas une pièce mal placée dedans.")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
