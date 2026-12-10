#!/usr/bin/env python3
"""CI locale : lance en une commande les étapes de ci.toml, les mêmes que celles de la CI GitHub.

  python 40_outils/ci_locale.py [DEPOT]     étapes du dépôt ; tests limités aux fichiers modifiés quand c'est sûr
  --tout       rejoue tout, sans sélection
  --poussee    pour le hook pre-push : saute si cet arbre git a déjà passé
  --distant    pour la CI GitHub : tout rejouer, erreurs en annotations ::error::
  --base REF   base de comparaison (défaut : `base` de ci.toml, sinon origin/main)

Format de ci.toml (à la racine du dépôt) :
  base = "origin/main"
  [[etape]]
  nom = "tests"
  cmd = ["python", "-m", "unittest", "discover", "-s", "tests"]   # python = l'interpréteur courant ; {skills} = racine de claude-skills
  selection = {dossier = "tests", motif = "test_{nom}.py", neutres = ["changelog.d/*"]}   # facultatif
  paralleles = 4                       # facultatif, avec selection : les fichiers de test en 4 processus
  [[etape]]
  nom = "changelog"
  verif = "changelog"                  # un changement sous `si_modifie` (motif ou liste, "*" = tout, hors `sauf`)
  si_modifie = "plugins/"              # exige un changement sous `exige`
  exige = ["CHANGELOG.md", "changelog.d/"]
  [[etape]]
  nom = "commits"
  verif = "commits"                    # messages des commits de base..HEAD : type(sujet): résumé (40_outils/commit_msg.py)
Une étape dont l'outil ou le dossier manque est SAUTÉE et signalée, jamais verte en silence.
Sortie : une ligne par étape, les dernières lignes de la sortie seulement en cas d'échec."""
import fnmatch
import shutil
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1]
QUEUE = 25  # lignes de sortie montrées pour une étape en échec


def git(racine: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(racine), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def modifies(racine: Path, base: str) -> list[str] | None:
    """Fichiers changés depuis la base (commits, indexés, non suivis) ; None si la base est introuvable."""
    if git(racine, "rev-parse", "--verify", "-q", base) is None:
        return None
    trouves = set()
    for args in (("diff", "--name-only", f"{base}...HEAD"), ("diff", "--name-only", "HEAD"),
                 ("ls-files", "-o", "--exclude-standard")):
        trouves.update((git(racine, *args) or "").splitlines())
    return sorted(f for f in trouves if f)


def commites(racine: Path, base: str) -> list[str] | None:
    """Fichiers changés dans les commits depuis la base : ce que la CI distante verra."""
    if git(racine, "rev-parse", "--verify", "-q", base) is None:
        return None
    return sorted((git(racine, "diff", "--name-only", f"{base}...HEAD") or "").splitlines())


def selectionner(racine: Path, regle: dict, changes: list[str] | None) -> list[str] | None:
    """Fichiers de test à lancer, [] si rien à tester, None si le doute impose tout rejouer."""
    if changes is None:
        return None
    dossier, motif = regle["dossier"], regle.get("motif", "test_{nom}.py")
    tests, neutres = set(), regle.get("neutres", [])
    for f in changes:
        p = Path(f)
        if any(fnmatch.fnmatch(f, n) for n in neutres):
            continue
        if f.startswith(dossier + "/") and p.suffix == ".py" and p.name.startswith("test_"):
            tests.add(f)
        elif p.suffix == ".py" and (racine / dossier / motif.format(nom=p.stem)).is_file():
            tests.add(f"{dossier}/{motif.format(nom=p.stem)}")
        else:
            return None
    return sorted(f for f in tests | {f"{dossier}/{t}" for t in regle.get("toujours", [])} if (racine / f).is_file())


def _concerne(fichier: str, motif: str) -> bool:
    return fnmatch.fnmatch(fichier, motif) or (motif.endswith("/") and fichier.startswith(motif))


def verifier_changelog(etape: dict, changes: list[str] | None) -> tuple[bool, str]:
    """Un changement sous `si_modifie` (motif ou liste ; "*" = tout), hors `sauf`, exige un changement sous `exige`."""
    if changes is None:
        return True, "SAUTÉ (base de comparaison introuvable)"
    declenche = etape["si_modifie"] if isinstance(etape["si_modifie"], list) else [etape["si_modifie"]]
    ecartes = [*etape.get("sauf", []), *etape["exige"]]
    touche = [f for f in changes if any(_concerne(f, d) for d in declenche) and not any(_concerne(f, e) for e in ecartes)]
    ok = not touche or any(_concerne(f, e) for f in changes for e in etape["exige"])
    return ok, "" if ok else f"{touche[0]} (et {len(touche) - 1} autre(s)) a changé sans {' ni '.join(etape['exige'])}"


def verifier_commits(base: str, racine: Path) -> tuple[bool, str]:
    """Les commits de base..HEAD respectent la norme de message (40_outils/commit_msg.py)."""
    import commit_msg
    if git(racine, "rev-parse", "--verify", "-q", base) is None:
        return True, "SAUTÉ (base de comparaison introuvable)"
    ecarts = commit_msg.controler_plage(f"{base}..HEAD", racine)
    return not ecarts, "\n".join(ecarts)


def commande(etape: dict, racine: Path, changes: list[str] | None, tout: bool) -> tuple[list[str] | None, str, list[str]]:
    """Commande à lancer (None = sautée), la note à afficher, et les fichiers de test si l'étape se découpe."""
    cmd = [sys.executable if c == "python" else c.replace("{skills}", str(SKILLS)) for c in etape["cmd"]]
    if cmd[0] != sys.executable and shutil.which(cmd[0]) is None:
        return None, f"SAUTÉ ({cmd[0]} introuvable)", []
    choix = selectionner(racine, etape["selection"], changes) if etape.get("selection") and not tout else None
    if choix is not None and not choix:
        return None, "rien à tester (aucun fichier concerné)", []
    note = f"{len(choix)} fichier(s) de test" if choix else ""
    if choix is None and etape.get("paralleles") and etape.get("selection"):
        choix = sorted(f.relative_to(racine).as_posix() for f in (racine / etape["selection"]["dossier"]).glob("test_*.py"))
    if choix:
        return [sys.executable, "-m", "unittest", *choix], note, choix
    return cmd, note, []


def repartir(racine: Path, fichiers: list[str], n: int) -> list[list[str]]:
    """Répartit les fichiers de test en n lots de poids proches (taille du fichier) : plus gros d'abord."""
    lots = [[] for _ in range(max(1, min(n, len(fichiers))))]
    poids = [0] * len(lots)
    for f in sorted(fichiers, key=lambda f: -(racine / f).stat().st_size):
        i = poids.index(min(poids))
        lots[i].append(f)
        poids[i] += (racine / f).stat().st_size
    return lots


def lancer(etape: dict, racine: Path, changes, tout: bool) -> tuple[str, str, float]:
    """(statut, détail, secondes) : statut OK, ECHEC ou SAUTE."""
    debut = time.monotonic()
    if etape.get("verif") in ("changelog", "commits"):
        if etape["verif"] == "commits":
            ok, note = verifier_commits(etape["_base"], racine)
        else:
            ok, note = verifier_changelog(etape, changes)
            suivis = commites(racine, etape["_base"])
            if ok and suivis is not None:
                ok, manque = verifier_changelog(etape, suivis)
                note = note if ok else f"dans les commits, {manque} (fragment non commité ? git add puis commit)"
        return ("SAUTE" if note.startswith("SAUTÉ") else "OK" if ok else "ECHEC"), note, time.monotonic() - debut
    cmd, note, fichiers = commande(etape, racine, changes, tout)
    if cmd is None:
        return "SAUTE", note, 0.0
    n = int(etape.get("paralleles", 0))
    commandes = [[sys.executable, "-m", "unittest", *lot] for lot in repartir(racine, fichiers, n)] \
        if n > 1 and len(fichiers) > 1 else [cmd]
    if len(commandes) > 1:
        note = f"{len(fichiers)} fichier(s) de test en {len(commandes)} processus"
    with ThreadPoolExecutor(len(commandes)) as pool:
        rs = list(pool.map(lambda c: subprocess.run(c, cwd=racine, capture_output=True, text=True, encoding="utf-8",
                                                    errors="replace", check=False), commandes))
    ok = all(r.returncode == 0 for r in rs)
    sortie = "\n".join("\n".join((r.stdout + r.stderr).strip().splitlines()[-QUEUE:]) for r in rs if r.returncode)
    return ("OK" if ok else "ECHEC"), (note if ok else sortie), time.monotonic() - debut


def etat_arbre(racine: Path) -> str | None:
    """Empreinte de l'arbre commité si rien n'est modifié, sinon None (pas de tampon sur un arbre sale)."""
    if git(racine, "status", "--porcelain", "--untracked-files=no"):
        return None
    return git(racine, "rev-parse", "HEAD^{tree}")


def tampon(racine: Path) -> Path | None:
    chemin = git(racine, "rev-parse", "--git-path", "ci_locale_ok")
    return (racine / chemin) if chemin else None


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(argv)
    options = {a for a in argv if a in ("--tout", "--poussee", "--distant")}
    base = argv[argv.index("--base") + 1] if "--base" in argv else None
    if "--base" in argv:
        argv.remove(base)
    reste = [a for a in argv if not a.startswith("--")]
    if "--help" in argv or "-h" in argv or len(reste) > 1:
        print(__doc__)
        return 2
    depart = Path(reste[0] if reste else ".").resolve()
    racine = Path(git(depart, "rev-parse", "--show-toplevel") or depart)
    fichier = racine / "ci.toml"
    if not fichier.is_file():
        print(f"ci.toml absent de {racine.name} : rien à lancer")
        return 2
    config = tomllib.loads(fichier.read_text(encoding="utf-8"))
    distant, empreinte = "--distant" in options, etat_arbre(racine)
    mem = tampon(racine)
    if "--poussee" in options and empreinte and mem and mem.is_file() and mem.read_text().strip() == empreinte:
        print(f"CI locale : déjà verte sur cet arbre ({empreinte[:7]}), rien à relancer")
        return 0
    changes = modifies(racine, base or config.get("base", "origin/main"))
    tout = "--tout" in options or distant
    debut, echecs = time.monotonic(), []
    for etape in config.get("etape", []):
        statut, detail, duree = lancer({**etape, "_base": base or config.get("base", "origin/main")}, racine, changes, tout)
        print(f"{statut:<5} {etape['nom']:<12} {duree:5.1f} s  {detail if statut != 'ECHEC' else ''}".rstrip())
        if statut == "ECHEC":
            echecs.append(etape["nom"])
            print("\n".join("      " + ligne for ligne in detail.splitlines()))
            if distant:
                print(f"::error::{etape['nom']} en échec")
    total = time.monotonic() - debut
    if echecs:
        print(f"CI locale : ÉCHEC ({', '.join(echecs)}) en {total:.0f} s")
        return 1
    if empreinte and mem and not distant:
        mem.write_text(empreinte + "\n")
    print(f"CI locale : OK en {total:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
