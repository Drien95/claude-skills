"""Démarrage d'une session PC en une commande : tout ce qu'il faut lire, en un seul aller-retour.

    python 40_outils/demarrer.py SUJET [--sans-pull] [--depot D] [--travail T] [--vie N]

Fait, dans l'ordre : `git pull --ff-only` du dépôt d'apprentissage (castlevania-apprentissage), puis
imprime ensemble :
  1. <travail>\\<sujet>\\reprise.md (en entier)
  2. les N dernières lignes (15) de <travail>\\<sujet>\\vie.txt, avec l'âge de la dernière mise à jour
  3. LIRE_EN_PREMIER.md du dépôt
  4. <sujet>\\LECONS.md du dépôt
et une dernière ligne de temps (pull, lecture, total, jetons estimés). Une pièce absente est dite en une
ligne, sans arrêter le reste ; un pull qui échoue (réseau, divergence) est dit, et la lecture continue sur
la copie locale. Remplace 5 ou 6 appels séparés (un aller-retour de modèle chacun) par un seul.

Puis lance le point d'état de fond (toutes les 10 min) du worktree que reprise.md nomme (« Worktree <chemin> »),
avec son `40_outils/etat_session.py` ; le hook SessionEnd `effort_fin.py` l'arrête avec la session.
`--worktree W` impose le dossier, `--sans-point` ne lance rien. Un refus est dit avec la commande à lancer.

Défauts : dépôt <projets>/RECHERCHE_GMOD\\depots\\castlevania-apprentissage, travail
<projets>/RECHERCHE_GMOD\\travail ; variables DEMARRER_DEPOT et DEMARRER_TRAVAIL, ou options.
Python 3.8+, bibliothèque standard. En dehors du pull, n'écrit que l'effort du sujet et le point d'état.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJETS = Path(os.environ.get("SS_PROJETS") or Path(__file__).resolve().parents[2])
DEPOT_DEFAUT = str(PROJETS / "RECHERCHE_GMOD" / "depots" / "castlevania-apprentissage")
TRAVAIL_DEFAUT = str(PROJETS / "RECHERCHE_GMOD" / "travail")
DELAI_PULL = 25
PROFILS = Path(__file__).resolve().parents[1] / "plugins" / "aiguilleur" / "profils.json"
MARQUES = Path.home() / ".claude" / "etat_fond"  # boucle lancée par session, lue par effort_fin.py
DUREE_POINT = 240  # minutes : filet si la session meurt sans hook de fin


def jetons(texte):
    """Estimation (longueur / 3,2), la même que tools/vers_tsv.py du dépôt d'apprentissage."""
    return int(len(texte) / 3.2)


def git(depot, *args, delai=DELAI_PULL):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    try:
        r = subprocess.run(["git", "-C", str(depot)] + list(args), capture_output=True, timeout=delai,
                           encoding="utf-8", errors="replace", env=env)
    except Exception as e:
        return None, "", "délai dépassé ou git absent (%s)" % type(e).__name__
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def tirer(depot):
    """Ligne d'état du pull. Jamais d'exception : un échec est dit, la lecture continue."""
    if not Path(depot).is_dir() or git(depot, "rev-parse", "--git-dir")[0] != 0:
        return "pull : dépôt absent ou pas un dépôt git (%s), lecture impossible" % depot
    avant = git(depot, "rev-parse", "HEAD")[1]
    code, _, err = git(depot, "pull", "--ff-only", "--quiet")
    if code != 0:
        derniere = next((l.strip() for l in err.splitlines() if l.strip()), "échec")
        return "pull : ÉCHEC (%s), lecture de la copie locale" % re.sub(r"(https?://)[^/@\s]+@", r"\1***@", derniere)[:160]
    apres = git(depot, "rev-parse", "HEAD")[1]
    if avant == apres:
        ligne = "pull : déjà à jour"
    else:
        n = git(depot, "rev-list", "--count", "%s..%s" % (avant, apres))[1] or "?"
        ligne = "pull : +%s commit(s)" % n
    avance = git(depot, "rev-list", "--count", "@{u}..HEAD")
    if avance[0] == 0 and avance[1] not in ("", "0"):
        ligne += " ; ATTENTION %s commit(s) locaux non poussés" % avance[1]
    return ligne


def lire(chemin):
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def age(chemin):
    s = max(0, time.time() - os.path.getmtime(chemin))
    return "%d s" % s if s < 90 else "%d min" % (s // 60) if s < 5400 else "%.1f h" % (s / 3600)


def sujets(depot):
    try:
        return sorted(p.parent.name for p in Path(depot).glob("*/LECONS.md"))
    except OSError:
        return []


def dependances(depot, sujet):
    """Résumé court de chaque dépendance (sujets.tsv, colonne depend) : portée et décisions d'Adrien."""
    table = lire(Path(depot) / "sujets.tsv") or ""
    deps = next((l.split("\t")[3] for l in table.splitlines()[1:] if l.split("\t")[0] == sujet and l.count("\t") >= 3), "")
    lignes = []
    for d in [x for x in deps.split(",") if x][:6]:
        fiche = lire(Path(depot) / d / "LECONS.md") or ""
        portee = re.search(r"^portee: (.*)$", fiche, re.M)
        lignes.append("%s : %s" % (d, portee.group(1)[:160] if portee else "pas de fiche"))
        lignes += ["  " + l[:160] for l in fiche.splitlines() if "[DEC]" in l][:3]
    return "\n".join(lignes)


def valider_sujet(sujet):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sujet or ""):
        raise SystemExit("sujet invalide : lettres, chiffres, _ et - seulement (reçu %r)" % sujet)


def demarrer(sujet, depot, travail, nb_vie=15, pull=True, sortie=None):
    """Texte complet du démarrage (et ses temps). `sortie` reçoit chaque morceau, pour l'impression en direct."""
    valider_sujet(sujet)
    t0 = time.time()
    morceaux = []

    def ajouter(titre, corps):
        morceaux.append("=== %s ===\n%s" % (titre, corps.rstrip()))

    etat_pull = tirer(depot) if pull else "pull : sauté (--sans-pull)"
    t1 = time.time()
    dossier = Path(travail) / sujet
    texte = lire(dossier / "reprise.md")
    ajouter("reprise.md (%s)" % sujet, texte if texte is not None else "ABSENT : %s (premier tour du sujet ?)" % (dossier / "reprise.md"))
    vie = dossier / "vie.txt"
    texte = lire(vie)
    if texte is None:
        ajouter("vie.txt (%s)" % sujet, "ABSENT : %s" % vie)
    else:
        lignes = texte.splitlines()[-nb_vie:]
        ajouter("vie.txt (%s) : %d dernières lignes, mis à jour il y a %s" % (sujet, len(lignes), age(vie)), "\n".join(lignes))
    texte = lire(Path(depot) / "LIRE_EN_PREMIER.md")
    ajouter("LIRE_EN_PREMIER.md", texte if texte is not None else "ABSENT dans %s" % depot)
    texte = lire(Path(depot) / sujet / "LECONS.md")
    if texte is None:
        dispo = sujets(depot)
        ajouter("%s/LECONS.md" % sujet, "PAS DE FICHE pour « %s » (fiches existantes : %s). Voir LIRE_EN_PREMIER.md §1."
                % (sujet, ", ".join(dispo) or "aucune lue"))
    else:
        ajouter("%s/LECONS.md" % sujet, texte)
    resume = dependances(depot, sujet)
    if resume:
        ajouter("dépendances (résumé)", resume)
    corps = "\n\n".join(morceaux)
    t2 = time.time()
    pied = "=== démarrage : %s ; pull %.1f s, lecture %.2f s, total %.1f s, ~%d jetons lus ===" % (
        etat_pull, t1 - t0, t2 - t1, t2 - t0, jetons(corps))
    return corps + "\n\n" + pied


ENV_EFFORT = "CLAUDE_CODE_EFFORT_LEVEL"


def poser_effort(sujet, projet, profils=PROFILS, libre=False):
    """Effort du sujet dans <projet>/.claude/settings.local.json ; rend les lignes à afficher, ou ''.

    `effortLevel` ne se lit qu'au démarrage et `--effort` des fils de projet passe devant. Pour qu'un sujet
    medium tienne toute la session, on pose aussi `env.CLAUDE_CODE_EFFORT_LEVEL=medium` : relu à chaud
    (pris en compte un tour plus tard), il passe devant `--effort`. Un retrait ne vaut qu'à la session
    suivante : le hook SessionEnd `effort_fin.py` le retire en fin de session ; un autre sujet aussi.
    `libre` le retire aussi, pour monter l'effort à la main (/effort xhigh) dans un sujet medium."""
    try:
        c = json.loads(Path(profils).read_text(encoding="utf-8"))
        chemin = Path(projet) / ".claude" / "settings.local.json"
        local = json.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""  # dossier sans réglages locaux : rien à poser
    voulu = c.get("efforts_sujets", {}).get(sujet) or c.get("reglages_communs", {}).get("effortLevel")
    avant, lignes = local.get("effortLevel"), []
    force = c.get("efforts_sujets", {}).get(sujet) == "medium"  # medium par défaut ailleurs : rien à forcer
    if voulu and avant != voulu and avant in ("medium", "high"):  # xhigh choisi à la main : on le garde
        local["effortLevel"] = voulu
        lignes.append("=== effort du sujet %s : %s posé (était %s) ===" % (sujet, voulu, avant))
    env = local.get("env") if isinstance(local.get("env"), dict) else {}
    if force and not libre and env.get(ENV_EFFORT) != "medium":
        local["env"] = dict(env, **{ENV_EFFORT: "medium"})
        lignes.append("=== effort medium tenu toute la session (env %s, pris en compte au tour suivant) ===" % ENV_EFFORT)
    elif (not force or libre) and env.get(ENV_EFFORT) == "medium":
        env.pop(ENV_EFFORT)
        local["env"] = env
        if not env:
            del local["env"]
        lignes.append("=== medium forcé retiré des réglages : la session en cours le garde, la prochaine reprend son effort normal ===")
    if lignes:
        chemin.write_text(json.dumps(local, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return "\n".join(lignes)


def ecart_effort(sujet, session, profils=PROFILS):
    """Ligne à suivre quand le sujet veut medium et que la session n'y est pas, sinon ''.

    `--effort` au lancement passe devant les réglages : poser_effort ne change rien à une telle session.
    `session` = CLAUDE_EFFORT, que seul l'outil Bash reçoit (pas PowerShell) : inconnu, la ligne sort aussi."""
    try:
        voulu = json.loads(Path(profils).read_text(encoding="utf-8")).get("efforts_sujets", {}).get(sujet)
    except (OSError, ValueError):
        return ""
    if voulu != "medium" or session not in ("high", None, ""):
        return ""
    return ("=== ÉCART effort : le sujet %s veut medium : charge le skill aiguilleur:moyen pour ce tour ; "
            "medium tient ensuite tout seul dès le tour suivant ===" % sujet)


def worktree_de(texte):
    """Chemin qui suit le mot « Worktree » dans une reprise, ou None."""
    m = re.search(r"\b[Ww]orktree\s+(?:de travail\s+)?((?:[A-Za-z]:)?[\\/][^\s,;()`]+)", texte or "")
    return m.group(1).rstrip(".") if m else None


def lancer_point(sujet, worktree, session, marques=MARQUES):
    """Lance la boucle d'état du worktree ; rend la ligne à afficher. Jamais sur main ni dans un dossier sans outil."""
    valider_sujet(sujet)
    outil = Path(worktree) / "40_outils" / "etat_session.py" if worktree else None
    if outil is None:
        refus = "pas de « Worktree <chemin> » dans reprise.md"
    elif not outil.is_file():
        refus = "%s n'a pas 40_outils/etat_session.py" % worktree
    else:
        branche = git(worktree, "rev-parse", "--abbrev-ref", "HEAD")[1]
        refus = "branche « %s » dans %s" % (branche, worktree) if branche in ("", "main", "master", "HEAD") else None
    if not refus:
        try:
            r = subprocess.run([sys.executable, str(outil), sujet, "--fond", "--duree", str(DUREE_POINT)],
                               capture_output=True, timeout=60, encoding="utf-8", errors="replace")
            lignes = (r.stdout + r.stderr).strip().splitlines()
            lancee = next((l for l in lignes if l.startswith("boucle de fond")), None)
            refus = None if lancee else (lignes[-1] if lignes else "aucune sortie")
        except subprocess.TimeoutExpired:
            refus = "etat_session.py sans réponse après 60 s"
    if refus:
        return ("=== point d'état : PAS lancé (%s). Depuis le worktree de travail : "
                "python 40_outils/etat_session.py %s --fond ===" % (refus, sujet))
    if re.fullmatch(r"[A-Za-z0-9-]+", session or ""):
        marques.mkdir(parents=True, exist_ok=True)
        (marques / (session + ".json")).write_text(json.dumps({"worktree": str(worktree), "sujet": sujet}), encoding="utf-8")
    return "=== point d'état : %s, depuis %s ===" % (lancee, worktree)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Démarrage d'une session PC en une commande")
    ap.add_argument("sujet")
    ap.add_argument("--sans-pull", action="store_true")
    ap.add_argument("--depot", default=os.environ.get("DEMARRER_DEPOT", DEPOT_DEFAUT))
    ap.add_argument("--travail", default=os.environ.get("DEMARRER_TRAVAIL", TRAVAIL_DEFAUT))
    ap.add_argument("--effort-libre", action="store_true", help="retire le medium forcé (pour /effort xhigh)")
    ap.add_argument("--vie", type=int, default=15, help="nombre de lignes de vie.txt (15)")
    ap.add_argument("--worktree", help="worktree du point d'état (défaut : celui que nomme reprise.md)")
    ap.add_argument("--sans-point", action="store_true", help="ne lance pas le point d'état de fond")
    a = ap.parse_args(argv)
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print(demarrer(a.sujet, a.depot, a.travail, a.vie, not a.sans_pull))
    effort = poser_effort(a.sujet, Path(a.travail).parent, libre=a.effort_libre)
    for ligne in (effort, ecart_effort(a.sujet, os.environ.get("CLAUDE_EFFORT"))):
        if ligne:
            print(ligne)
    if not a.sans_point:
        worktree = a.worktree or worktree_de(lire(Path(a.travail) / a.sujet / "reprise.md"))
        print(lancer_point(a.sujet, worktree, os.environ.get("CLAUDE_CODE_SESSION_ID")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
