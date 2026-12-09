#!/usr/bin/env python3
"""Une PR en une commande : à jour sur main, CI locale, commit, push, PR, assignation, attente de la CI.

  python 40_outils/pr.py TITRE [--corps FICHIER] [--commit MESSAGE] [--trailer LIGNE]... [--base main]
                            [--login GITHUB] [--demandeur NOM] [--fil URL] [--attendre SECONDES]   (0 par défaut : rend la main dès la PR créée)
  python 40_outils/pr.py --a-jour       seulement fusionner origin/main (dérivés régénérés tout seuls)

--login/--demandeur/--fil : en-tête d'attribution du corps de la PR, assignation du login (la demande de relecture
est sautée quand le login est l'auteur). Réglages du dépôt dans ci.toml, section [fusion] :
  derives = ["MANIFEST.tsv"]                       fichiers générés : un conflit dessus est résolu en les régénérant
  regenerer = [["python", "40_outils/regenerer.py"]]   commandes qui les régénèrent (python = interpréteur courant)
Un conflit sur un autre fichier arrête la fusion et liste les fichiers : rien n'est deviné.
Sortie : une ligne par étape, verdict final PRÊTE ou PAS PRÊTE avec les raisons."""
import json
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
OK_CONCLUSIONS = {"success", "neutral", "skipped"}
DEBUT = time.monotonic()


def sh(racine: Path, *cmd: str) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=racine, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       check=False)
    return r.returncode, (r.stdout + r.stderr).strip()


def depot(url: str) -> str | None:
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else None


def api(racine: Path, chemin: str, *champs: str, methode: str = "GET") -> dict | list:
    args = ["gh", "api", "-X", methode, chemin]
    for c in champs:
        args += ["-f", c]
    code, sortie = sh(racine, *args)
    if code:
        raise RuntimeError(f"gh api {chemin} : {sortie[-300:]}")
    return json.loads(sortie) if sortie else {}


def entete(login: str | None, demandeur: str | None, fil: str | None) -> str:
    if not login:
        return ""
    ligne = f'<!-- claude-projects-attribution: {{"github_login":"{login}"}} -->\n'
    if demandeur and fil:
        ligne += f"_Requested by **{demandeur}** · [project thread]({fil})_\n"
    return ligne + "\n"


def verdict(runs: list[dict], statuts: list[dict], mergeable: str) -> tuple[str, list[str]]:
    """('attente' | 'prete' | 'pas prete', raisons)."""
    if any(r.get("status") != "completed" for r in runs) or any(s.get("state") == "pending" for s in statuts):
        return "attente", []
    raisons = [f"{r['name']} : {r.get('conclusion')}" for r in runs if r.get("conclusion") not in OK_CONCLUSIONS]
    raisons += [f"{s['context']} : {s['state']}" for s in statuts if s.get("state") not in ("success",)]
    if mergeable == "behind":
        raisons.append("en retard sur main")
    elif mergeable == "dirty":
        raisons.append("conflit avec main")
    return ("pas prete" if raisons else "prete"), raisons


def fusionner(racine: Path, base: str) -> tuple[bool, str]:
    """Fusionne origin/base. Conflits sur les seuls fichiers générés de ci.toml : régénérés. Sinon arrêt."""
    sh(racine, "git", "fetch", "-q", "origin", base)
    if sh(racine, "git", "merge-base", "--is-ancestor", f"origin/{base}", "HEAD")[0] == 0:
        return True, f"à jour sur {base}"
    code, sortie = sh(racine, "git", "merge", "--no-edit", f"origin/{base}")
    if code == 0:
        return True, f"origin/{base} fusionné"
    conflits = sh(racine, "git", "diff", "--name-only", "--diff-filter=U")[1].splitlines()
    fichier = racine / "ci.toml"
    reglage = tomllib.loads(fichier.read_text(encoding="utf-8")).get("fusion", {}) if fichier.is_file() else {}
    derives = set(reglage.get("derives", []))
    if not conflits:
        sh(racine, "git", "merge", "--abort")
        return False, "fusion en échec : " + sortie[-300:]
    if not set(conflits) <= derives:
        sh(racine, "git", "merge", "--abort")
        return False, "conflit à arbitrer : " + ", ".join(sorted(set(conflits) - derives))
    for f in conflits:
        sh(racine, "git", "checkout", "--theirs", "--", f)
    for cmd in reglage.get("regenerer", []):
        cmd = [sys.executable if c == "python" else c for c in cmd]
        if sh(racine, *cmd)[0]:
            sh(racine, "git", "merge", "--abort")
            return False, f"régénération en échec : {' '.join(cmd)}"
    sh(racine, "git", "add", "-A", "--", *sorted(derives))
    code, sortie = sh(racine, "git", "commit", "--no-edit", "-q")
    return code == 0, f"origin/{base} fusionné, {len(conflits)} fichier(s) généré(s) régénéré(s)" if code == 0 else sortie[-300:]


def fragment_manquant(racine: Path, base: str, branche: str, titre: str) -> str | None:
    """Si ci.toml exige un fragment de changelog et que la PR n'en a pas, l'écrit (titre de la PR). Renvoie son chemin."""
    fichier = racine / "ci.toml"
    if not fichier.is_file() or not (racine / "changelog.d").is_dir():
        return None
    etape = next((e for e in tomllib.loads(fichier.read_text(encoding="utf-8")).get("etape", [])
                  if e.get("verif") == "changelog"), None)
    if not etape:
        return None
    import ci_locale
    changes = ci_locale.modifies(racine, f"origin/{base}")
    if changes is None or not changes or ci_locale.verifier_changelog(etape, changes)[0]:
        return None
    import changelog
    return changelog.fragment(racine, branche, titre).relative_to(racine).as_posix()


def lire(argv: list[str]):
    import argparse
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("titre", nargs="?")
    for nom in ("--corps", "--commit", "--login", "--demandeur", "--fil"):
        p.add_argument(nom)
    p.add_argument("--trailer", action="append", default=[])
    p.add_argument("--base", default="main")
    p.add_argument("--attendre", type=float, default=0)
    p.add_argument("--a-jour", action="store_true")
    p.add_argument("--help", "-h", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = lire(argv)
    racine = Path(sh(Path("."), "git", "rev-parse", "--show-toplevel")[1] or ".")
    base = a.base
    branche = sh(racine, "git", "branch", "--show-current")[1]
    if a.help or branche in ("", base) or not (a.titre or a.a_jour):
        print(__doc__)
        return 2
    ok, note = fusionner(racine, base)
    print(f"{'OK' if ok else 'ECHEC':<5} a-jour       {note}")
    if not ok or a.a_jour:
        return 0 if ok else 1
    ajout = fragment_manquant(racine, base, branche, a.titre)
    if ajout:
        print(f"OK    changelog    fragment ajouté : {ajout}")
    if a.commit and sh(racine, "git", "status", "--porcelain")[1]:
        sh(racine, "git", "add", "-A")
        code, sortie = sh(racine, "git", "commit", "-q", "-m", "\n\n".join([a.commit, *a.trailer]))
        print(f"{'OK' if code == 0 else 'ECHEC':<5} commit       {sortie[-200:] if code else a.commit.splitlines()[0]}")
        if code:
            return 1
    code, sortie = sh(racine, sys.executable, str(Path(__file__).with_name("ci_locale.py")), str(racine), "--poussee")
    print(sortie.splitlines()[-1] if sortie else "CI locale : sans sortie")
    if code:
        print(sortie)
        return 1
    code, sortie = sh(racine, "git", "push", "-q", "-u", "origin", branche)
    print(f"{'OK' if code == 0 else 'ECHEC':<5} push         {branche if code == 0 else sortie[-300:]}")
    if code:
        return 1
    repo = depot(sh(racine, "git", "remote", "get-url", "origin")[1])
    login = a.login
    proprietaire = repo.split("/")[0]
    existantes = api(racine, f"repos/{repo}/pulls?head={proprietaire}:{branche}&state=open")
    if existantes:
        numero = existantes[0]["number"]
        print(f"OK    pr           #{numero} déjà ouverte : {existantes[0]['html_url']}")
    else:
        texte = Path(a.corps).read_text(encoding="utf-8") if a.corps else ""
        corps = entete(login, a.demandeur, a.fil) + texte
        pr = api(racine, f"repos/{repo}/pulls", f"title={a.titre}", f"head={branche}", f"base={base}", f"body={corps}",
                 methode="POST")
        numero = pr["number"]
        print(f"OK    pr           #{numero} {pr['html_url']}")
    if login:
        api(racine, f"repos/{repo}/issues/{numero}/assignees", f"assignees[]={login}", methode="POST")
        auteur = api(racine, f"repos/{repo}/pulls/{numero}")["user"]["login"]
        if auteur.lower() != login.lower():
            api(racine, f"repos/{repo}/pulls/{numero}/requested_reviewers", f"reviewers[]={login}", methode="POST")
    if a.attendre <= 0:  # Adrien fusionne dès le vert local : on rend la main sans attendre GitHub
        print(f"PRÊTE (CI locale verte, GitHub non attendu) : #{numero} en {time.monotonic() - DEBUT:.0f} s")
        return 0
    sha = sh(racine, "git", "rev-parse", "HEAD")[1]
    limite = time.monotonic() + a.attendre
    debut = time.monotonic()
    while True:
        runs = api(racine, f"repos/{repo}/commits/{sha}/check-runs")["check_runs"]
        statuts = api(racine, f"repos/{repo}/commits/{sha}/status")["statuses"]
        etat = api(racine, f"repos/{repo}/pulls/{numero}")["mergeable_state"]
        if not runs and not statuts and time.monotonic() - debut > 30:
            print(f"PRÊTE (aucune CI distante) : {etat}")
            return 0 if etat in ("clean", "unstable", "unknown") else 1
        v, raisons = verdict(runs, statuts, etat) if (runs or statuts) else ("attente", [])
        if v != "attente" and etat != "unknown":
            print(f"{'PRÊTE' if v == 'prete' else 'PAS PRÊTE : ' + ' ; '.join(raisons)} ({time.monotonic() - debut:.0f} s)")
            return 0 if v == "prete" else 1
        if time.monotonic() > limite:
            print("PAS PRÊTE : CI encore en cours après le délai")
            return 1
        time.sleep(5)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
