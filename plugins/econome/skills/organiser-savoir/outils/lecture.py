#!/usr/bin/env python3
"""Outil générique de lecture économe (norme econome:organiser-savoir). Bibliothèque standard ; Pillow seulement pour `mini` et les dimensions d'image.

  lecture.py jetons <chemins...>            prix de lecture estimé de chaque fichier texte
  lecture.py quoi <dossier>                 index TSV : chemin, jetons, quoi (description dérivée du fichier)
  lecture.py tsv <fichier.json> [--force]   vue .tsv à côté du JSON si elle gagne au moins 30 %
  lecture.py mini <dossier> [--mesure]      <nom>.mini.jpg (800 px) à côté des images de plus de 800 px
  lecture.py fiche <fichier.md>             contrôle une fiche de sujet : budget de 2 000 jetons, en-tête

Estimateur de type BPE (mots ~5 lettres par jeton, chiffres par 3, ponctuation 1) : +-25 %."""
import ast
import json
import math
import re
import sys
import zipfile
from pathlib import Path

TOKEN = re.compile(r"\d{1,3}|[^\W\d_]+|[^\w\s]|_|\n|[ \t]+", re.U)
TEXTE = {".md", ".py", ".json", ".tsv", ".txt", ".csv", ".html", ".sh", ".cmd", ".js", ".yml", ".yaml", ".lua"}
IMAGES = {".png", ".jpg", ".jpeg"}
IGNORES = {".git", ".cache", "__pycache__", "node_modules"}
BUDGET_FICHE = 2000
COTE_MINI = 800


def jetons(texte):
    n = 0
    for m in TOKEN.finditer(texte):
        t = m.group(0)
        if t[0] in " \t":
            continue
        n += max(1, math.ceil(len(t) / 5)) if t[0].isalpha() else 1
    return n


def lire(p):
    return Path(p).read_text(encoding="utf-8", errors="ignore")


def quoi(p):
    """Description d'une ligne dérivée du fichier (jamais écrite à la main : elle se périmerait)."""
    p = Path(p)
    ext = p.suffix.lower()
    try:
        if ext == ".py":
            doc = ast.get_docstring(ast.parse(lire(p)))
            return doc.strip().splitlines()[0] if doc else ""
        if ext == ".md":
            m = re.search(r"^# (.+)$", lire(p), re.M) or re.search(r"^nom: (.+)$", lire(p), re.M)
            return m.group(1) if m else ""
        if ext == ".tsv":
            return "colonnes : " + ", ".join(lire(p).split("\n", 1)[0].split("\t")[:8])
        if ext == ".json" and p.stat().st_size < 5_000_000:
            d = json.loads(lire(p))
            return "clés : " + ", ".join(map(str, list(d)[:8])) if isinstance(d, dict) else f"liste de {len(d)}"
        if ext == ".npz":
            return "tableaux : " + ", ".join(n[:-4] for n in zipfile.ZipFile(p).namelist()[:8])
        if ext in IMAGES:
            from PIL import Image
            Image.MAX_IMAGE_PIXELS = None
            with Image.open(p) as im:
                return f"image {im.size[0]}x{im.size[1]}"
    except Exception:
        return ""
    return ""


def fichiers(dossier):
    for p in sorted(Path(dossier).rglob("*"), key=lambda q: q.as_posix()):
        if p.is_file() and not (set(p.parts) & IGNORES) and ".mini." not in p.name:
            yield p


def cmd_jetons(chemins):
    for c in chemins:
        p = Path(c)
        print(f"{jetons(lire(p)) if p.suffix.lower() in TEXTE else '':>8}\t{p}")


def cmd_quoi(dossier):
    print("chemin\tjetons\tquoi")
    for p in fichiers(dossier):
        t = jetons(lire(p)) if p.suffix.lower() in TEXTE else ""
        print(f"{p.relative_to(dossier).as_posix()}\t{t}\t{quoi(p).replace(chr(9), ' ')[:100]}")


def plat(x, pre=""):
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            out.update(plat(v, f"{pre}.{k}" if pre else str(k)))
        return out or {pre: ""}
    if isinstance(x, list):
        return {pre: ";".join(str(e) if not isinstance(e, (list, dict)) else json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in x)}
    if isinstance(x, bool):
        return {pre: "1" if x else "0"}
    if isinstance(x, float):
        return {pre: f"{x:.6g}"}
    return {pre: "" if x is None else str(x).replace("\t", " ").replace("\n", " ")}


def en_tsv(d):
    """Une section `## clé` par clé de premier niveau ; tableau si ses valeurs ont la même forme, sinon `chemin<TAB>valeur`."""
    sections = d.items() if isinstance(d, dict) else [("", d)]
    out = []
    for cle, v in sections:
        if cle:
            out.append(f"## {cle}")
        recs = list(v.items()) if isinstance(v, dict) and v and all(isinstance(e, dict) for e in v.values()) else \
            ([(None, e) for e in v] if isinstance(v, list) and v and all(isinstance(e, dict) for e in v) else None)
        if recs:
            lignes = [plat(e) for _, e in recs]
            cols = list(dict.fromkeys(c for l in lignes for c in l))
            out.append("\t".join((["id"] if recs[0][0] is not None else []) + cols))
            for (k, _), l in zip(recs, lignes):
                out.append("\t".join(([str(k)] if k is not None else []) + [l.get(c, "") for c in cols]))
        else:
            out += [f"{c}\t{x}" for c, x in plat(v, cle).items()]
    return "\n".join(out) + "\n"


def cmd_tsv(chemin, force):
    p = Path(chemin)
    src = lire(p)
    tsv = en_tsv(json.loads(src))
    a, b = jetons(src), jetons(tsv)
    gain = 1 - b / a if a else 0
    print(f"{p.name} : {a} -> {b} jetons ({gain:.0%})")
    if gain >= 0.30 or force:
        p.with_suffix(".tsv").write_text(tsv, encoding="utf-8", newline="\n")
        print("écrit", p.with_suffix(".tsv"))
    else:
        print("gain sous 30 % : pas de vue TSV")


def cout_image(w, h):
    s = max(w, h) / 1568
    if s > 1:
        w, h = w / s, h / s
    return w * h / 750


def cmd_mini(dossier, mesure):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    n = av = ap = 0
    for p in fichiers(dossier):
        if p.suffix.lower() not in IMAGES:
            continue
        with Image.open(p) as im:
            w, h = im.size
            if max(w, h) <= COTE_MINI:
                continue
            k = COTE_MINI / max(w, h)
            av += cout_image(w, h)
            ap += cout_image(w * k, h * k)
            m = p.with_name(p.stem + ".mini.jpg")
            if not mesure and (not m.exists() or m.stat().st_mtime < p.stat().st_mtime):
                im.convert("RGB").resize((round(w * k), round(h * k)), Image.LANCZOS).save(m, quality=80, optimize=True)
            n += 1
    print(f"{n} images de plus de {COTE_MINI} px ; jetons de vue ~{av:.0f} -> ~{ap:.0f}")


def cmd_fiche(chemin):
    t = lire(chemin)
    j = jetons(t)
    manque = [c for c in ("sujet", "version", "maj", "jetons_max", "portee") if not re.search(rf"^{c}:", t, re.M)]
    lignes_longues = [i for i, l in enumerate(t.splitlines(), 1) if l.startswith("- ") and jetons(l) > 120]
    print(f"{chemin} : {j} jetons sur {BUDGET_FICHE}")
    if manque:
        print("en-tête : manque", ", ".join(manque))
    if lignes_longues:
        print("lignes de plus de 120 jetons (un fait par ligne) :", ", ".join(map(str, lignes_longues)))
    return 1 if j > BUDGET_FICHE or manque else 0


def main(a):
    if len(a) < 2 or a[0] not in ("jetons", "quoi", "tsv", "mini", "fiche"):
        print(__doc__)
        return 2
    c, reste = a[0], a[1:]
    if c == "jetons":
        cmd_jetons(reste)
    elif c == "quoi":
        cmd_quoi(reste[0])
    elif c == "tsv":
        cmd_tsv(reste[0], "--force" in reste)
    elif c == "mini":
        cmd_mini(reste[0], "--mesure" in reste)
    else:
        return cmd_fiche(reste[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
