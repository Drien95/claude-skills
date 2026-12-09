#!/usr/bin/env python3
"""Range un dépôt selon le gabarit commun (gabarit/gabarit.tsv) et sa déclaration [gabarit] d'audit.toml.

  python normaliser.py DEPOT [--essai] [--pr] [--sur-place]

Déplace, réécrit liens et chemins, régénère, audite, teste ; --pr commite sur chore/gabarit-<version> et ouvre la PR ; --sur-place reste sur la branche courante.
`relais = ["40_outils/*.py"]` (anciens chemins, dans [gabarit]) laisse un relais à chaque ancien chemin qui correspond.
"""
import fnmatch
import posixpath
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ICI = Path(__file__).resolve().parent
LIEN = re.compile(r"(\]\()([^)\s#<>]+)")


def lire_gabarit(fichier: Path = ICI / "gabarit" / "gabarit.tsv") -> tuple[str, list[str]]:
    """(version, noms de dossiers admis)."""
    lignes = fichier.read_text(encoding="utf-8").splitlines()
    version = lignes[0].removeprefix("# version").strip()
    corps = [ligne for ligne in lignes if ligne and not ligne.startswith("#")]
    return version, [ligne.split("\t")[0] for ligne in corps[1:]]


def formats_par_dossier(fichier: Path = ICI / "gabarit" / "gabarit.tsv") -> dict[str, set[str] | None]:
    """dossier racine numéroté -> extensions admises (".py"...), None pour « tous » ; colonne `formats` de la table.
    Les dossiers au nom imposé par un outil (numéro "-") ne sont pas contrôlés."""
    lignes = [l for l in fichier.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")][1:]
    out = {}
    for l in lignes:
        champs = l.split("\t")
        if not champs[0].startswith("*/") and len(champs) > 3 and champs[1].strip() != "-" and not champs[1].startswith("ancien:"):
            out[champs[0]] = None if champs[3].strip() == "tous" else {"." + f for f in champs[3].split()}
    return out


def anciens_noms(fichier: Path = ICI / "gabarit" / "gabarit.tsv") -> dict[str, str]:
    """ancien dossier racine -> nom numéroté qui le remplace (numero `ancien:NOUVEAU` de la table)."""
    lignes = [l for l in fichier.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")][1:]
    return {c[0]: c[1].removeprefix("ancien:") for c in (l.split("\t") for l in lignes) if len(c) > 1 and c[1].startswith("ancien:")}


def declaration(racine: Path) -> dict:
    f = racine / "audit.toml"
    return tomllib.loads(f.read_text(encoding="utf-8")).get("gabarit", {}) if f.is_file() else {}


def hors_gabarit(suivis: list[str], decl: dict, admis: list[str]) -> list[tuple[str, str]]:
    """Trous de structure d'un dépôt qui déclare le gabarit."""
    version, voulue = lire_gabarit()[0], str(decl.get("version", ""))
    trous = []
    ordre = [tuple(int(n) for n in v.split(".")) for v in (voulue, version) if re.fullmatch(r"\d+\.\d+\.\d+", v)]
    if len(ordre) != 2 or ordre[0][0] != ordre[1][0] or ordre[0] > ordre[1]:
        trous.append(("gabarit", f"version déclarée « {voulue} », gabarit {version}"))
    fiches = [m[2:] for m in admis if m.startswith("*/")]
    for dossier in sorted({f.split("/")[0] for f in suivis if "/" in f}):
        sujet = any(f"{dossier}/{fiche}" in suivis for fiche in fiches)
        if dossier not in admis and not sujet and dossier not in decl.get("hors", {}):
            trous.append(("hors gabarit", dossier))
    return trous


def plan(suivis: list[str], ranger: dict) -> dict[str, str]:
    """ancien fichier -> nouveau, le chemin le plus long gagne. Refuse d'écraser."""
    moves = {}
    for f in suivis:
        for src in sorted(ranger, key=len, reverse=True):
            if f == src or f.startswith(src + "/"):
                moves[f] = ranger[src] + f[len(src):]
                break
    arrivees = list(moves.values())
    doubles = sorted({a for a in arrivees if arrivees.count(a) > 1 or (a in suivis and a not in moves)})
    if doubles:
        raise SystemExit(f"collision, rien déplacé : {doubles[:5]}")
    return moves


class Reecriture:
    """Réécrit les références d'un texte ; ne touche que ce qui désigne un chemin existant du dépôt."""

    def __init__(self, suivis: list[str], ranger: dict, moves: dict):
        self.ranger, self.moves = ranger, moves
        self.tous = set(suivis)
        self.dossiers = {posixpath.dirname(f) for f in suivis}
        self.dossiers |= {"/".join(d.split("/")[:i]) for d in self.dossiers for i in range(1, d.count("/") + 1)}
        self.enfants = {s: {f[len(s) + 1:].split("/")[0] for f in suivis if f.startswith(s + "/")} for s in ranger}
        self.noms = {}
        for f in suivis:
            self.noms.setdefault(posixpath.basename(f), []).append(f)
        alt = "|".join(re.escape(s) for s in sorted(ranger, key=len, reverse=True)) or r"(?!)"
        self.jeton = re.compile(rf"(?<![\w\-])(?<![\w\-]/)({alt})(?![\w\-])(/[\w\-.*]*)?")
        self.segment = re.compile(rf"""(["'])({alt})\1""")

    def nouveau(self, chemin: str) -> str:
        if chemin in self.moves:
            return self.moves[chemin]
        for src in sorted(self.ranger, key=len, reverse=True):
            if chemin == src or chemin.startswith(src + "/"):
                return self.ranger[src] + chemin[len(src):]
        return chemin

    def _jeton(self, m: re.Match) -> str:
        src, reste = m[1], m[2]
        if src in self.tous:  # fichier déplacé
            return self.ranger[src] + (reste or "")
        if reste is None:
            return m[0]
        debut = reste[1:]
        connu = not debut or "*" in debut or any(e.startswith(debut.rstrip(".")) for e in self.enfants[src])
        return self.ranger[src] + reste if connu else m[0]

    def _segment(self, m: re.Match) -> str:
        avant, apres = m.string[:m.start()], m.string[m.end():]
        suite = re.match(r"""\s*[,/]\s*["']([^"']+)["']""", apres)
        if avant.endswith("/ ") or (suite and suite[1] in self.enfants.get(m[2], ())):
            return f"{m[1]}{self.ranger[m[2]]}{m[1]}"
        return m[0]

    def _lien(self, cible: str, fichier: str) -> str:
        if ":" in cible or ("/" not in cible and "." not in cible):
            return cible
        ancien = posixpath.normpath(posixpath.join(posixpath.dirname(fichier), cible))
        if ancien not in self.tous and ancien not in self.dossiers:
            homonymes = self.noms.get(posixpath.basename(cible), [])
            if cible.lstrip("/") in self.tous:
                ancien = cible.lstrip("/")
            elif len(homonymes) == 1:  # lien déjà mort : le seul fichier de ce nom
                ancien = homonymes[0]
            else:
                return cible
        depuis = posixpath.dirname(self.nouveau(fichier)) or "."
        return posixpath.relpath(self.nouveau(ancien), depuis) + ("/" if cible.endswith("/") else "")

    def texte(self, contenu: str, fichier: str) -> str:
        def libre(bout: str) -> str:
            return self.segment.sub(self._segment, self.jeton.sub(self._jeton, bout))

        if not fichier.endswith(".md"):
            return libre(contenu)
        morceaux = LIEN.split(contenu)  # texte, "](", cible, texte...
        for i, bout in enumerate(morceaux):
            if i % 3 != 1:
                morceaux[i] = self._lien(bout, fichier) if i % 3 == 2 else libre(bout)
        return "".join(morceaux)


def reecrire(racine: Path, suivis: list[str], decl: dict, r: Reecriture, ecrire: bool) -> list[str]:
    modifies = []
    figes = decl.get("figes", [])
    for f in suivis:
        if any(fnmatch.fnmatchcase(f, m) for m in figes):
            continue
        try:
            octets = (racine / f).read_bytes()
            if b"\0" in octets or len(octets) > 400_000:
                continue
            contenu = octets.decode("utf-8")
        except UnicodeDecodeError:
            continue
        tete, sep, queue = contenu.partition("\n[gabarit]") if f == "audit.toml" else (contenu, "", "")
        neuf = r.texte(tete, f)
        for regle in decl.get("remplacer", []):
            if regle["fichier"] == f:
                neuf = neuf.replace(regle["de"], regle["vers"])
        if neuf + sep + queue != contenu:
            modifies.append(f)
            if ecrire:
                (racine / f).write_bytes((neuf + sep + queue).encode("utf-8"))
    return modifies


MARQUE_RELAIS = "Relais gabarit :"
RELAIS = {
    ".py": '"""Relais gabarit : ce script est maintenant dans {neuf}. Mêmes arguments."""\n'
           "import runpy\nimport sys\nfrom pathlib import Path\n\n"
           'cible = (Path(__file__).resolve().parent / "{rel}").resolve()\n'
           "sys.argv[0] = str(cible)\nsys.path.insert(0, str(cible.parent))\n"
           'runpy.run_path(str(cible), run_name="__main__")\n',
    ".cmd": "@rem Relais gabarit : ce script est maintenant dans {neuf}.\n"
            '@call "%~dp0{relwin}" %*\n@exit /b %errorlevel%\n',
    ".ps1": "# Relais gabarit : ce script est maintenant dans {neuf}.\n"
            '& (Join-Path $PSScriptRoot "{rel}") @args\nexit $LASTEXITCODE\n',
    ".sh": "#!/bin/sh\n# Relais gabarit : ce script est maintenant dans {neuf}.\n"
           'exec "$(dirname "$0")/{rel}" "$@"\n',
    ".md": "Relais gabarit : déplacé vers [{neuf}]({rel}).\n",
}


def est_relais(chemin: Path) -> bool:
    try:
        return MARQUE_RELAIS in chemin.read_text(encoding="utf-8", errors="replace")[:400]
    except OSError:
        return False


def ecrire_relais(racine: Path, moves: dict, motifs: list[str]) -> list[str]:
    """Laisse à l'ancien chemin un relais vers le nouveau pour les fichiers qui correspondent à `motifs` (anciens chemins) :
    les outils, skills et consignes qui les citent encore continuent de fonctionner jusqu'à la prochaine version MAJEURE."""
    crees = []
    for ancien, neuf in moves.items():
        modele = RELAIS.get(Path(ancien).suffix.lower())
        if modele is None or not any(fnmatch.fnmatchcase(ancien, m) for m in motifs):
            continue
        rel = posixpath.relpath(neuf, posixpath.dirname(ancien) or ".")
        (racine / ancien).parent.mkdir(parents=True, exist_ok=True)
        (racine / ancien).write_text(modele.format(neuf=neuf, rel=rel, relwin=rel.replace("/", "\\")),
                                     encoding="utf-8", newline="\n")
        crees.append(ancien)
    return crees


def lancer(racine: Path, commande: str | list, fin: int = 12) -> int:
    res = subprocess.run(commande, cwd=racine, shell=isinstance(commande, str), capture_output=True, check=False)
    sortie = (res.stdout + res.stderr).decode("utf-8", "replace").strip().splitlines()
    print(f"$ {commande if isinstance(commande, str) else ' '.join(commande[:3])} : code {res.returncode}")
    if res.returncode:
        print("\n".join(sortie[-fin:]))
    return res.returncode


def git(racine: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(racine), *args], capture_output=True, check=True)
    return r.stdout.decode("utf-8")


def appliquer(racine: Path, essai: bool) -> int:
    version, admis = lire_gabarit()
    decl = declaration(racine)
    if not decl:
        raise SystemExit("pas de section [gabarit] dans audit.toml")
    suivis = [f for f in git(racine, "ls-files", "-z").split("\0") if f]
    ranger = {k: v for k, v in decl.get("ranger", {}).items() if any(f == k or f.startswith(k + "/") for f in suivis)}
    moves = plan(suivis, ranger)
    modifies = reecrire(racine, suivis, decl, Reecriture(suivis, ranger, moves), not essai)
    print(f"gabarit {version} : {len(moves)} fichiers à déplacer, {len(modifies)} réécrits : {modifies[:25]}")
    if essai:
        return 0
    for ancien, neuf in moves.items():
        (racine / neuf).parent.mkdir(parents=True, exist_ok=True)
        (racine / ancien).rename(racine / neuf)
    relais = ecrire_relais(racine, moves, decl.get("relais", []))
    if relais:
        print(f"{len(relais)} relais laissés aux anciens chemins")
    git(racine, "add", "-A")
    echecs = sum(lancer(racine, c) != 0 for c in decl.get("apres", []))
    git(racine, "add", "-A")
    echecs += sum(lancer(racine, c) != 0 for c in decl.get("verifier", []))
    echecs += lancer(racine, [sys.executable, str(ICI / "audit.py"), "."], fin=30) != 0
    return 1 if echecs else 0


def ouvrir_pr(racine: Path) -> int:
    version = lire_gabarit()[0]
    titre = f"refactor: range le dépôt selon le gabarit {version}"
    git(racine, "commit", "-q", "-m", f"{titre}\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>")
    git(racine, "push", "-q", "-u", "origin", "HEAD")
    corps = (f"Rangement automatique (`ss normaliser`) selon le gabarit commun {version} : déplacements, liens et "
             "chemins réécrits, dérivés régénérés, audit et tests passés.\n\n"
             "🤖 Generated with [Claude Code](https://claude.com/claude-code)")
    if lancer(racine, ["gh", "pr", "create", "--title", titre, "--body", corps]):
        return 1
    return subprocess.run([sys.executable, str(ICI / "pr_prete.py")], cwd=racine, check=False).returncode


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    cibles = [a for a in argv if not a.startswith("--")]
    if len(cibles) != 1:
        print(__doc__)
        return 2
    racine, essai = Path(cibles[0]).resolve(), "--essai" in argv
    # l'index peut déjà porter la déclaration [gabarit] : seule, l'audit du pre-commit la refuserait
    if git(racine, "diff", "--name-only").strip() or git(racine, "ls-files", "--others", "--exclude-standard").strip():
        raise SystemExit("fichiers non indexés : git add ou nettoyer d'abord")
    if not essai and "--sur-place" not in argv:
        git(racine, "switch", "-q", "-C", f"chore/gabarit-{lire_gabarit()[0]}")
    code = appliquer(racine, essai)
    if code or essai or "--pr" not in argv:
        return code
    return ouvrir_pr(racine) if git(racine, "status", "--porcelain").strip() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
