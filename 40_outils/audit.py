#!/usr/bin/env python3
"""Audit des fichiers de savoir et de données d'un ou plusieurs dépôts ; sort 1 s'il reste un trou.

  python 40_outils/audit.py DEPOT... [--sortie fiches.tsv] [--detail N]

Statut de chaque fichier : généré (par quoi), vérifié (syntaxe ou encodage seulement, jamais le fond), non vérifié.
Trous : fichier invalide, non vérifié, dérivé périmé ou sans régénération automatique, lien mort, chemin en dur,
étape manuelle, audit absent du pre-commit ou de la CI, dossier hors du gabarit (si `[gabarit]` est déclaré). Un dossier sans git est signalé, jamais bloquant.

Déclarations dans `audit.toml` à la racine du dépôt :
  ci = "fichier qui lance l'audit en CI"          chemins_toleres = ["50_tests/**"]
  [[genere]] fichiers, par, auto, verifier (commande), a_cote_de (".json")
  [[brut]]   fichiers, raison      (copie ou archive figée : encodage et liens non contrôlés)
  [[manuel]] etape, accepte        (accepte = pourquoi l'étape reste humaine)
"""
import fnmatch
import json
import os
import re
import sqlite3
import subprocess
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import normaliser  # noqa: E402

DONNEES = {".md", ".toml", ".tsv", ".jsonl", ".json", ".sqlite", ".db", ".npz", ".yml", ".yaml",
           ".txt", ".csv", ".html", ".cfg", ".ini", ".xml"}
SCRIPTS = {".py", ".ps1", ".cmd", ".bat", ".sh", ".toml", ".js", ".mjs", ".ts", ".lua"}
EN_DUR = re.compile(r"[A-Za-z]:[\\/]{1,2}(Project|Users|Logiciel)\b")
LIEN = re.compile(r"\]\(([^)\s#<>]+)(?:#[^)]*)?\)")
CONFLIT = re.compile(r"^(<{7}|>{7}) ", re.M)


def fichiers(racine: Path) -> tuple[list[str], bool]:
    """Fichiers suivis par git ; sans git, tous les fichiers du dossier."""
    if (racine / ".git").exists():
        r = subprocess.run(["git", "-C", str(racine), "ls-files", "-z"], capture_output=True, check=True)
        suivis = r.stdout.decode("utf-8").split("\0")
        return [f for f in suivis if f and (racine / f).is_file()], True
    return [p.relative_to(racine).as_posix() for p in racine.rglob("*") if p.is_file()], False


def correspond(chemin: str, motifs: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(chemin, m) for m in motifs)


def _json(texte: str) -> None:
    json.loads(texte)


def _jsonl(texte: str) -> None:
    for ligne in texte.splitlines():
        if ligne.strip():
            json.loads(ligne)


def _tsv(texte: str) -> None:
    """Colonnes constantes par section ; un titre `## ` ouvre une section au format libre."""
    attendu = None
    for n, ligne in enumerate(texte.splitlines(), 1):
        if ligne.startswith("#"):
            if ligne.startswith("## "):
                return
            continue
        if not ligne:
            continue
        attendu = ligne.count("\t") if attendu is None else attendu
        if ligne.count("\t") > attendu:
            raise ValueError(f"ligne {n} : plus de colonnes que l'en-tête")


def _yaml(texte: str) -> None:
    import yaml  # absent : le fichier compte comme non vérifié
    list(yaml.safe_load_all(texte))


SYNTAXE = {".json": _json, ".jsonl": _jsonl, ".toml": tomllib.loads, ".tsv": _tsv, ".yml": _yaml, ".yaml": _yaml}


def _binaire(p: Path, ext: str) -> None:
    if ext == ".npz":
        with zipfile.ZipFile(p) as z:
            if z.testzip():
                raise ValueError("archive abîmée")
        return
    base = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    try:
        if base.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("base abîmée")
    finally:
        base.close()


def controler(p: Path, brut: bool) -> tuple[str, str]:
    """(statut, message d'erreur) d'un fichier non généré."""
    ext = p.suffix.lower()
    try:
        octets = p.read_bytes() if ext not in (".npz", ".sqlite", ".db") else p.open("rb").read(64)
        if octets.startswith(b"version https://git-lfs"):
            return "pointeur LFS", ""
        if ext in (".npz", ".sqlite", ".db"):
            _binaire(p, ext)
            return "vérifié (syntaxe)", ""
        if brut and ext not in SYNTAXE:
            return "brut figé", ""
        texte = octets.decode("utf-8-sig")
        if CONFLIT.search(texte):
            return "invalide", "marque de conflit git"
        if ext in SYNTAXE:
            jsonc = ext == ".json" and (p.name.startswith("tsconfig") or p.parent.name == ".vscode")
            if not jsonc:
                SYNTAXE[ext](texte)
                return "vérifié (syntaxe)", ""
        return "vérifié (encodage)", ""
    except ImportError:
        return "non vérifié", "pas de contrôleur (PyYAML absent)"
    except Exception as e:  # tout échec de lecture est un trou nommé, jamais un arrêt de l'audit
        return "invalide", f"{type(e).__name__}: {str(e)[:80]}"


def liens_morts(racine: Path, chemin: str) -> list[str]:
    p = racine / chemin
    texte = re.sub(r"```.*?```|`[^`\n]*`", "", p.read_text(encoding="utf-8-sig", errors="replace"), flags=re.S)
    cibles = [c for c in LIEN.findall(texte) if ":" not in c and ("/" in c or "." in c)]
    return [c for c in cibles if not (p.parent / c).exists() and not (racine / c.lstrip("/")).exists()]


def regle_genere(racine: Path, chemin: str, regles: list[dict]) -> dict | None:
    for r in regles:
        if not correspond(chemin, r["fichiers"]):
            continue
        voisin = r.get("a_cote_de")
        if not voisin or (racine / chemin).with_suffix(voisin).exists():
            return r
    return None


def hook_pose(racine: Path) -> bool:
    """Vrai si git trouve un hook pre-commit, y compris depuis un worktree ou avec core.hooksPath."""
    r = subprocess.run(["git", "-C", str(racine), "rev-parse", "--git-path", "hooks/pre-commit"],
                       capture_output=True, text=True, encoding="utf-8", check=False)
    return r.returncode == 0 and (racine / r.stdout.strip()).is_file()


def accrochage(racine: Path, decl: dict) -> list[tuple[str, str]]:
    """L'audit doit être branché au pre-commit (hook posé) et à la CI."""
    trous = []
    sources = (".pre-commit-config.yaml", ".githooks/pre-commit", "tools/precommit.py", "40_outils/precommit.py")
    textes = [(racine / s).read_text(encoding="utf-8") for s in sources if (racine / s).is_file()]
    if not any("audit" in t for t in textes):
        trous.append(("pre-commit", "l'audit n'est pas lancé au commit"))
    jetable = decl.get("clone_jetable") or os.environ.get("CI")  # un clone de CI ne committe pas
    if not jetable and not hook_pose(racine):
        trous.append(("pre-commit", "hook non posé dans ce clone"))
    ci = decl.get("ci")
    if not ci or not (racine / ci).is_file() or "audit" not in (racine / ci).read_text(encoding="utf-8"):
        trous.append(("ci", "l'audit n'est pas lancé en CI (clé `ci` de audit.toml)"))
    return trous


def _examiner(racine: Path, chemin: str, decl: dict) -> tuple[str, str, list]:
    """(statut, producteur, trous) d'un fichier de données."""
    regle = regle_genere(racine, chemin, decl.get("genere", []))
    brut = any(correspond(chemin, b["fichiers"]) for b in decl.get("brut", []))
    statut, erreur = controler(racine / chemin, brut)
    trous = [(statut, f"{chemin} : {erreur}")] if erreur else []
    if regle:
        statut = "généré"
    elif chemin.endswith(".md") and not brut:
        trous += [("lien mort", f"{chemin} : {c}") for c in liens_morts(racine, chemin)]
    return statut, (regle or {}).get("par", ""), trous


def _derives(racine: Path, regles: list[dict]) -> list[tuple[str, str]]:
    trous = [("dérivé", f"{r['par']} : pas de régénération automatique") for r in regles if not r.get("auto")]
    trous += [("dérivé", f"{r['par']} : pas de commande de vérification") for r in regles if not r.get("verifier")]
    for commande in dict.fromkeys(r["verifier"] for r in regles if r.get("verifier")):
        res = subprocess.run(commande, cwd=racine, shell=True, capture_output=True, check=False, timeout=600)
        if res.returncode:
            trous.append(("dérivé périmé", f"`{commande}` sort {res.returncode}"))
    return trous


def auditer(racine: Path) -> dict:
    liste, git = fichiers(racine)
    f_decl = racine / "audit.toml"
    decl = tomllib.loads(f_decl.read_text(encoding="utf-8")) if f_decl.is_file() else {}
    lignes, trous = [], []
    for chemin in liste:
        if "node_modules/" in chemin or "__pycache__" in chemin:
            continue
        ext = Path(chemin).suffix.lower()
        if ext in DONNEES:
            statut, par, neufs = _examiner(racine, chemin, decl)
            lignes.append((chemin, statut, par))
            trous += neufs
        tolere = correspond(chemin, decl.get("chemins_toleres", []))
        if git and ext in SCRIPTS and not tolere:
            n = len(EN_DUR.findall((racine / chemin).read_text(encoding="utf-8", errors="replace")))
            if n:
                trous.append(("chemin en dur", f"{chemin} : {n}"))
    acceptees = [m for m in decl.get("manuel", []) if m.get("accepte")]
    trous += [("étape manuelle", m["etape"]) for m in decl.get("manuel", []) if not m.get("accepte")]
    if git and "gabarit" in decl:
        trous += normaliser.hors_gabarit(liste, decl["gabarit"], normaliser.lire_gabarit()[1])
        trous += [("nom", f"{f} : espace ou accent") for f in liste if " " in f or not f.isascii()]
    if git:
        trous += _derives(racine, decl.get("genere", [])) + accrochage(racine, decl) + trous_workflows(liste, racine, decl)
    avis = (avis_formats(liste, racine, decl) + avis_numerotation(liste, racine, decl)) if git else []
    if decl.get("gabarit", {}).get("formats") == "bloquant":
        trous, avis = trous + avis, []
    elif decl.get("gabarit", {}).get("numerotation") == "bloquant":
        trous += [a for a in avis if a[0] == "non numéroté"]
        avis = [a for a in avis if a[0] != "non numéroté"]
    return {"racine": racine, "git": git, "lignes": lignes, "trous": trous, "acceptees": acceptees, "avis": avis}


JSON_GROS = 100_000  # octets : au-delà, un JSON lu par Claude coûte cher en jetons
LIBRES = {"", ".md", ".txt", ".gitkeep", ".gitignore", ".gitattributes"}  # présents partout


def avis_formats(liste: list[str], racine: Path, decl: dict) -> list[tuple[str, str]]:
    """Avis (jamais bloquants, sauf `formats = "bloquant"` dans [gabarit]) : extension hors des formats du dossier
    racine (colonne `formats` du gabarit) et JSON de plus de 100 Ko (à convertir en tsv, jsonl ou sqlite s'il est lu)."""
    admis = normaliser.formats_par_dossier()
    brut = [b for r in decl.get("brut", []) for b in r["fichiers"]] + decl.get("chemins_toleres", [])
    avis = []
    for f in liste:
        if correspond(f, brut) or "/" not in f:
            continue
        ext = Path(f).suffix.lower()
        racine_dossier = f.split("/")[0]
        permis = admis.get(racine_dossier)
        if permis is not None and ext not in permis and ext not in LIBRES:
            avis.append(("format", f"{f} : {ext} hors des formats de {racine_dossier}/ ({' '.join(sorted(permis))})"))
        if ext == ".json" and (racine / f).stat().st_size > JSON_GROS:
            avis.append(("json gros", f"{f} : {(racine / f).stat().st_size // 1000} Ko, convertir en tsv, jsonl ou sqlite"))
    return avis


def avis_numerotation(liste: list[str], racine: Path, decl: dict) -> list[tuple[str, str]]:
    """Avis : dossier racine encore à son ancien nom (gabarit 1.2.0) ; ignoré s'il est déclaré `hors` ou n'est plus
    qu'un relais laissé par le rangement."""
    anciens, hors = normaliser.anciens_noms(), decl.get("gabarit", {}).get("hors", {})
    avis = []
    for dossier in sorted({f.split("/")[0] for f in liste if "/" in f} & set(anciens)):
        fichiers = [f for f in liste if f.startswith(dossier + "/")]
        if dossier in hors or all(normaliser.est_relais(racine / f) for f in fichiers):
            continue
        avis.append(("non numéroté", f"{dossier}/ : à ranger en {anciens[dossier]}/ (ss normaliser)"))
    return avis


def trous_workflows(liste: list[str], racine: Path, decl: dict) -> list[tuple[str, str]]:
    """Les workflows GitHub qui citent encore un ancien nom de dossier racine (`natif/x`, `cmake -S natif`) : la CI
    échoue sans que la CI locale le voie. Sans effet hors dépôt rangé en gabarit."""
    hors = decl.get("gabarit", {}).get("hors", {})
    anciens = [a for a in normaliser.anciens_noms() if a not in hors and not any(f.startswith(a + "/") for f in liste)]
    if not anciens or "gabarit" not in decl:
        return []
    noms = "|".join(re.escape(a) for a in anciens)
    motif = re.compile(rf"(?<![\w./\-])(?:({noms})/|(?:-S|-C|cd|working-directory:)\s+({noms})(?![\w/\-]))")
    trous = []
    for f in liste:
        if f.startswith(".github/workflows/") and f.endswith((".yml", ".yaml")):
            texte = (racine / f).read_text(encoding="utf-8")
            crees = set(re.findall(r"mkdir\s+(?:-p\s+)?[\"']?([\w.\-]+)", texte))  # dossier créé par le job lui-même
            for n, ligne in enumerate(texte.splitlines(), 1):
                m = motif.search(ligne) if not ligne.lstrip().startswith("#") else None
                if m and (m[1] or m[2]) not in crees:
                    trous.append(("workflow", f"{f}:{n} : ancien dossier « {m[1] or m[2]} » (gabarit {normaliser.lire_gabarit()[0]})"))
    return trous


def rapport(a: dict, detail: int) -> None:
    statuts = Counter(s for _, s, _ in a["lignes"])
    note = "" if a["git"] else " (sans git : signalé, non bloquant)"
    print(f"== {a['racine'].name}{note} : {len(a['lignes'])} fichiers, {len(a['trous'])} trous")
    print("   " + ", ".join(f"{s} {n}" for s, n in statuts.most_common()))
    for genre, n in Counter(g for g, _ in a["trous"]).most_common():
        print(f"   TROU {genre} : {n}")
        for message in [m for g, m in a["trous"] if g == genre][:detail]:
            print(f"      {message}")
    for genre, n in Counter(g for g, _ in a["avis"]).most_common():
        print(f"   avis {genre} : {n}")
        for message in [m for g, m in a["avis"] if g == genre][:detail]:
            print(f"      {message}")
    for m in a["acceptees"][:20]:
        print(f"   manuel accepté : {m['etape']} ({m['accepte']})")


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    options = {"--sortie": None, "--detail": "5"}
    depots, i = [], 0
    while i < len(argv):
        if argv[i] in options and i + 1 < len(argv):
            options[argv[i]], i = argv[i + 1], i + 2
        else:
            depots.append(Path(argv[i]).resolve())
            i += 1
    if not depots or not all(d.is_dir() for d in depots):
        print(__doc__)
        return 2
    audits = [auditer(d) for d in depots]
    for a in audits:
        rapport(a, int(options["--detail"]))
    if options["--sortie"]:
        corps = [f"{a['racine'].name}\t{c}\t{s}\t{p}" for a in audits for c, s, p in a["lignes"]]
        Path(options["--sortie"]).write_text("\n".join(["depot\tfichier\tstatut\tpar", *corps]) + "\n", encoding="utf-8")
    bloquants = sum(len(a["trous"]) for a in audits if a["git"])
    print(f"TOTAL : {sum(len(a['lignes']) for a in audits)} fichiers, {bloquants} trous bloquants")
    return 1 if bloquants else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
