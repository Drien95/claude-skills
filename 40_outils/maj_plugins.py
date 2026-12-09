"""Met à jour les plugins d'Adrien (catalogue drien95) dans toutes les installations de Claude Code du PC.

    python 40_outils/maj_plugins.py [--depots] [--sans-git]
    (ou double-clic sur 40_outils/maj-plugins.cmd ; Claude Code fermé de préférence)

1. Ramène le clone claude-skills sur la dernière version de main (git fetch + merge --ff-only) : le
   catalogue pointe sur ce clone, sans ça rien ne change. Le clone doit être sur main (on ne change
   jamais de branche dans le clone : /builds-evo:lecon travaille dans un worktree). Si ce script a lui-même
   changé, il se relance : sinon l'ancienne version continue (09/12 : portées project et local oubliées).
2. --depots : fait de même pour les autres dépôts locaux (défaut <projets>/OPTIMUS et
   <projets>/banque-assets-evo ; autre liste : variable MAJ_DEPOTS, chemins séparés par « ; »).
   Un dépôt absent, hors de main ou qui ne peut pas avancer sans fusion est signalé et laissé tel quel.
3. Pour chaque installation (Claude Code par défaut, puis %USERPROFILE%\\.claude-gmod si le dossier
   existe) : `claude plugin marketplace update drien95`, puis `claude plugin update` de chaque plugin
   drien95 installé (« marketplace update » seul ne change pas la version installée, constat du
   05/12/2026, Claude Code 2.1.337), puis les versions avant -> après.
Redémarrer Claude Code ensuite pour charger les nouvelles versions.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve()
REPO = SCRIPT.parents[1]
PROJETS = Path(os.environ.get("SS_PROJETS") or Path(__file__).resolve().parents[2])
DEPOTS_DEFAUT = [str(PROJETS / nom) for nom in ("OPTIMUS", "banque-assets-evo")]


def lancer(cmd, env=None, cwd=None):
    """Lance une commande, rend (code, sortie). Remplacée dans les tests."""
    try:
        r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout + r.stderr).strip()
    except OSError as e:
        return 127, str(e)


def _derniere(out, code):
    return out.splitlines()[-1] if out else str(code)


def maj_depot(chemin, run=lancer):
    """git fetch + merge --ff-only origin/main ; rend une ligne de compte rendu."""
    chemin = Path(chemin)
    if not (chemin / ".git").exists():
        return "%s : absent, ignoré" % chemin
    code, branche = run(["git", "-C", str(chemin), "rev-parse", "--abbrev-ref", "HEAD"])
    if code or branche != "main":
        return "%s : sur la branche « %s », pas sur main : laissé tel quel" % (chemin, branche)
    code, out = run(["git", "-C", str(chemin), "fetch", "origin", "main"])
    if code:
        return "%s : fetch impossible (%s)" % (chemin, _derniere(out, code))
    code, out = run(["git", "-C", str(chemin), "merge", "--ff-only", "origin/main"])
    if code:
        return "%s : ne peut pas avancer sans fusion (modifs locales ?) : laissé tel quel" % chemin
    deja = "Already up to date" in out or "Déjà à jour" in out
    return "%s : %s" % (chemin, "déjà à jour" if deja else "mis à jour")


def versions(claude, env, catalogue, run=lancer):
    """{id: version} des plugins du catalogue installés, ou None si la commande échoue."""
    code, out = run([claude, "plugin", "list", "--json"], env=env)
    if code or "[" not in out:
        return None
    try:
        liste = json.loads(out[out.index("["):])
    except ValueError:
        return None
    return {p["id"]: p.get("version", "?") for p in liste if str(p.get("id", "")).endswith("@" + catalogue)}


def maj_par_dossier(claude, env, catalogue, run=lancer):
    """Installations « project » et « local » : update sans --scope ne touche que la portée user (constat 09/12)."""
    code, out = run([claude, "plugin", "list", "--json"], env=env)
    try:
        liste = json.loads(out[out.index("["):]) if not code else []
    except ValueError:
        liste = []
    lignes = []
    for p in liste[:300]:
        pid, portee, dossier = str(p.get("id", "")), p.get("scope"), p.get("projectPath")
        if not pid.endswith("@" + catalogue) or portee not in ("project", "local") or not Path(dossier or "?").is_dir():
            continue
        code, out = run([claude, "plugin", "update", pid, "--scope", portee], env=env, cwd=dossier)
        lignes.append("%s [%s] %s : %s" % (pid, portee, dossier, _derniere(out, code)[:90]))
    return lignes


def maj_installation(nom, env, claude, catalogue, run=lancer):
    lignes = ["== %s ==" % nom]
    avant = versions(claude, env, catalogue, run)
    if avant is None:
        return lignes + ["`claude plugin list` a échoué : Claude Code trop ancien ? lancer `claude update`"]
    code, out = run([claude, "plugin", "marketplace", "update", catalogue], env=env)
    if code:
        return lignes + ["catalogue %s non mis à jour : %s" % (catalogue, _derniere(out, code))]
    if not avant:
        return lignes + ["aucun plugin %s installé ici" % catalogue]
    for pid in sorted(avant):
        code, out = run([claude, "plugin", "update", pid], env=env)
        if code:
            lignes.append("%s : mise à jour refusée (%s)" % (pid, _derniere(out, code)))
    apres = versions(claude, env, catalogue, run) or {}
    for pid in sorted(avant):
        v0, v1 = avant[pid], apres.get(pid, "?")
        lignes.append("%-28s %s" % (pid, v0 if v0 == v1 else "%s -> %s" % (v0, v1)))
    return lignes


def installations(environ):
    """(nom, env) de chaque installation de Claude Code à mettre à jour."""
    base = {k: v for k, v in environ.items() if k != "CLAUDE_CONFIG_DIR"}
    res = [("Claude Code par défaut", base)]
    maison = environ.get("USERPROFILE") or environ.get("HOME") or str(Path.home())
    second = Path(maison) / ".claude-gmod"
    if second.is_dir():
        res.append(("Installation .claude-gmod", dict(base, CLAUDE_CONFIG_DIR=str(second))))
    return res


def main(argv=None, run=lancer, environ=None, relancer=subprocess.call, script=SCRIPT):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--depots", action="store_true", help="met aussi à jour OPTIMUS et la banque (MAJ_DEPOTS)")
    ap.add_argument("--sans-git", action="store_true", help="ne touche à aucun dépôt")
    a = ap.parse_args(argv)
    environ = dict(os.environ if environ is None else environ)
    claude = shutil.which("claude", path=environ.get("PATH")) or "claude"
    catalogue = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["name"]
    lignes = []
    if not a.sans_git:
        depots = [REPO]
        if a.depots:
            liste = environ.get("MAJ_DEPOTS") or ";".join(DEPOTS_DEFAUT)
            depots += [Path(d.strip()) for d in liste.split(";") if d.strip()]
        avant = script.read_bytes()
        lignes += ["== Dépôts =="] + [maj_depot(d, run) for d in depots]
        if script.read_bytes() != avant:
            print(chr(10).join(lignes + ["maj_plugins.py a changé : relance avec la nouvelle version."]), flush=True)
            return relancer([sys.executable, str(script), "--sans-git"], env=environ)
    for nom, env in installations(environ):
        lignes += maj_installation(nom, env, claude, catalogue, run)
        lignes += maj_par_dossier(claude, env, catalogue, run)
    lignes.append("Redémarrer Claude Code pour charger les nouvelles versions.")
    print("\n".join(lignes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
