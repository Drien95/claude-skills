"""Hook Stop : poussée automatique des branches de travail et ouverture de leur PR (0 jeton si rien à pousser).

À la fin de chaque réponse, pour le dépôt du projet et les clones trouvés sous `poussee.racines`
(profils.json, 3 niveaux au plus, reconnus à leur origine, où qu'ils soient rangés) dont l'origine est dans
`poussee.depots` : si la branche courante a des commits que `origin/<branche>` n'a pas, ils sont poussés
(`git push -u origin <branche>:refs/heads/<branche>`, jamais --force), puis la PR est ouverte avec gh si elle
n'existe pas. L'amont de la branche est ramené sur `origin/<branche>` s'il pointait ailleurs. Sans commit en
avance : aucun accès réseau. main et master ne sont JAMAIS poussés.

Il prévient quand : des commits sont sur main ou master, l'historique a divergé, le fetch, la poussée ou la PR
échoue, la branche ou un commit sort de la norme (norme_git.py ; poussé quand même, pour ne rien perdre).
L'avertissement est donné une seule fois par état du dépôt, au modèle (décision block, pour qu'il le dise à
Adrien) et en systemMessage. AIGUILLEUR_POUSSEE=0 coupe le hook. Ne bloque jamais sur une erreur.
Journal : poussee.log.
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import norme_git  # noqa: E402  (même dossier que ce hook)

DELAI_RESEAU = 25
DELAI_POUSSEE = 100
PROFONDEUR = 3
MAX_DOSSIERS = 5000
IGNORES = ("node_modules", "__pycache__")


def git(depot, *args, delai=10):
    """(code, sortie, erreur) de git dans le dépôt ; code None si git manque ou si le délai est dépassé."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    try:
        r = subprocess.run(["git", "-C", depot] + list(args), capture_output=True, timeout=delai,
                           encoding="utf-8", errors="replace", env=env)
    except Exception:
        return None, "", "délai dépassé ou git absent"
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def masquer(texte):
    """Retire d'un message d'erreur tout identifiant glissé dans une URL (https://user:jeton@hôte)."""
    return re.sub(r"(https?://)[^/@\s]+@", r"\1***@", texte or "")


def nom_depot(url):
    morceaux = [m for m in re.split(r"[\\/:]", (url or "").strip()) if m]
    nom = morceaux[-1] if morceaux else ""
    return (nom[:-4] if nom.endswith(".git") else nom).lower()


def compte(depot, *args):
    code, sortie, _ = git(depot, "rev-list", "--count", *args)
    try:
        return int(sortie) if code == 0 else None
    except ValueError:
        return None


def sha(depot, ref):
    code, sortie, _ = git(depot, "rev-parse", "--verify", "-q", ref)
    return sortie[:10] if code == 0 else "-"


def amont_correct(depot, branche):
    """Ramène l'amont de la branche sur origin/<branche> (la ref distante doit exister)."""
    code, actuel, _ = git(depot, "rev-parse", "--abbrev-ref", "--symbolic-full-name", branche + "@{u}")
    if code == 0 and actuel == "origin/" + branche:
        return None
    git(depot, "branch", "--set-upstream-to=origin/" + branche, branche)
    return actuel if code == 0 else "aucun"


def gh(depot, *args):
    """(code, sortie, erreur) de gh dans le dépôt ; code None si gh manque ou si le délai est dépassé."""
    env = dict(os.environ, GH_PROMPT_DISABLED="1")
    try:
        r = subprocess.run(["gh"] + list(args), cwd=depot, capture_output=True, timeout=DELAI_RESEAU,
                           encoding="utf-8", errors="replace", env=env)
    except Exception:
        return None, "", "gh absent ou délai dépassé"
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def ouvrir_pr(depot, url, branche, etiquette, lancer=gh):
    """Événements de la PR d'une branche qui vient d'être poussée (rien si l'origine n'est pas GitHub)."""
    if "github.com" not in url:
        return []
    code, sortie, err = lancer(depot, "pr", "list", "--head", branche, "--state", "open",
                               "--json", "url", "--jq", ".[].url")
    if code == 0 and sortie:
        return [("ok", "PR à jour : %s." % sortie.splitlines()[0], "")]
    if code == 0:
        code, sortie, err = lancer(depot, "pr", "create", "--head", branche, "--fill")
        if code == 0:
            return [("ok", "%s : PR ouverte %s." % (etiquette, sortie.splitlines()[-1] if sortie else ""), "")]
    return [("avert", "%s : poussé, mais PR non ouverte (%s). Ouvre-la." % (etiquette, masquer(err)[:200]),
             "pr|%s" % sha(depot, "HEAD"))]


def suites_de_poussee(depot, url, branche, etiquette, sujets):
    """Après une poussée réussie : écarts à la norme, puis PR."""
    ecarts = norme_git.defauts(branche, sujets)
    avert = [("avert", "%s : hors norme git (skill econome:norme-git) : %s. Poussé quand même pour ne rien perdre."
              % (etiquette, " ; ".join(ecarts)), "norme|%s" % sha(depot, "HEAD"))] if ecarts else []
    return avert + ouvrir_pr(depot, url, branche, etiquette)


def traiter(depot, regles):
    """Événements d'un dépôt : liste de (genre, texte, état) avec genre « ok » ou « avert »."""
    code, url, _ = git(depot, "remote", "get-url", "origin")
    if code != 0:
        return []
    nom = nom_depot(url)
    if nom not in (regles.get("depots") or {}):
        return []
    code, branche, _ = git(depot, "symbolic-ref", "--short", "-q", "HEAD")
    if code != 0 or not branche:
        return []
    distante = "refs/remotes/origin/" + branche
    existe = git(depot, "show-ref", "--verify", "--quiet", distante)[0] == 0
    if existe:
        amont_correct(depot, branche)
        avance = compte(depot, "origin/%s..HEAD" % branche)
    else:
        avance = compte(depot, "HEAD", "--not", "--remotes=origin")
    if not avance:
        return []
    etiquette = "%s, branche %s" % (nom, branche)
    if branche in ("main", "master"):
        return [("avert", "%s : %d commit(s) directement sur %s, non poussés (jamais de poussée sur %s : crée une branche "
                 "type/sujet-objet sur ces commits, pousse-la et ouvre une PR)." % (etiquette, avance, branche, branche),
                 "main|%s" % sha(depot, "HEAD"))]
    code, _, err = git(depot, "fetch", "--quiet", "origin", branche, delai=DELAI_RESEAU)
    if code == 0:
        existe = True
    elif "couldn't find remote ref" in err:
        existe = False
    else:
        return [("avert", "%s : %d commit(s) en avance mais le fetch a échoué (%s). Rien poussé ; ça repartira au prochain tour."
                 % (etiquette, avance, masquer(err)[:200] or "réseau"), "fetch|%s" % sha(depot, "HEAD"))]
    if existe:
        retard = compte(depot, "HEAD..origin/" + branche) or 0
        avance = compte(depot, "origin/%s..HEAD" % branche)
        if not avance:
            amont_correct(depot, branche)
            return []
        if retard:
            return [("avert", "%s : l'historique a divergé (%d commit(s) en avance, %d en retard sur origin/%s). Rien poussé, rien forcé : "
                     "il faut réconcilier (fetch puis merge ou cherry-pick) avant de pousser." % (etiquette, avance, retard, branche),
                     "diverge|%s|%s" % (sha(depot, "HEAD"), sha(depot, "origin/" + branche)))]
    plage = ["origin/%s..HEAD" % branche] if existe else ["HEAD", "--not", "--remotes=origin"]
    sujets = git(depot, "log", "--no-merges", "-n", "50", "--format=%s", *plage)[1].splitlines()
    code, _, err = git(depot, "push", "--quiet", "-u", "origin", "%s:refs/heads/%s" % (branche, branche), delai=DELAI_POUSSEE)
    if code == 0:
        return [("ok", "%s : %d commit(s) poussé(s) vers origin/%s." % (etiquette, avance, branche), "")] \
            + suites_de_poussee(depot, url, branche, etiquette, sujets)
    dernier = masquer(err.splitlines()[-1] if err else "délai dépassé")[:200]
    return [("avert", "%s : %d commit(s) en avance, la poussée a échoué (%s). Rien forcé." % (etiquette, avance, dernier),
             "push|%s" % sha(depot, "HEAD"))]


def origine_du_clone(dossier):
    """URL d'origine lue dans .git/config, sans lancer git ("" si absente ou illisible)."""
    try:
        with open(os.path.join(dossier, ".git", "config"), encoding="utf-8", errors="replace") as f:
            lignes = f.read(65536).splitlines()
    except OSError:
        return ""
    section = ""
    for ligne in (l.strip() for l in lignes):
        if ligne.startswith("["):
            section = ligne
        elif section == '[remote "origin"]' and ligne.partition("=")[0].strip() == "url":
            return ligne.partition("=")[2].strip()
    return ""


def chercher_clones(racines, noms, plafond=MAX_DOSSIERS):
    """(clones, complet) : dossiers sous les racines dont l'origine porte un nom suivi. Parcours en largeur,
    borné en profondeur et en nombre de dossiers ; complet vaut False si le plafond a coupé la recherche.
    Les worktrees (.git fichier) ne sont pas cherchés."""
    clones, file = [], [(r, 0) for r in racines]
    for rang, (dossier, niveau) in enumerate(file):  # la file grandit pendant le parcours
        if rang >= plafond:
            return clones, False
        try:
            with os.scandir(dossier) as contenu:
                sous = [e for e in contenu if e.is_dir(follow_symlinks=False)]
        except OSError:
            continue
        if any(e.name == ".git" for e in sous) and nom_depot(origine_du_clone(dossier)) in noms:
            clones.append(dossier)
        if niveau < PROFONDEUR:
            file.extend((e.path, niveau + 1) for e in sous if not e.name.startswith(".") and e.name not in IGNORES)
    return clones, True


def liste_env(nom):
    return [d for d in os.environ.get(nom, "").split(os.pathsep) if d]


def depots_a_voir(projet, regles):
    """(racines git à traiter, recherche complète). AIGUILLEUR_POUSSEE_RACINES, même vide, remplace les racines."""
    vus, liste = set(), []
    racines = liste_env("AIGUILLEUR_POUSSEE_RACINES") if "AIGUILLEUR_POUSSEE_RACINES" in os.environ \
        else list(regles.get("racines") or [])
    clones, complet = chercher_clones(racines, set(regles.get("depots") or {}))
    for c in [projet] + clones + liste_env("AIGUILLEUR_POUSSEE_DOSSIERS"):
        if not c or not os.path.isdir(c):
            continue
        code, racine, _ = git(c, "rev-parse", "--show-toplevel")
        if code != 0 or not racine:
            continue
        cle = os.path.normcase(os.path.realpath(racine))
        if cle not in vus:
            vus.add(cle)
            liste.append(racine)
    return liste, complet


def journaliser(A, depot, genre, texte):
    try:
        chemin = os.path.join(A.dossier_etat(), "poussee.log")
        if os.path.exists(chemin) and os.path.getsize(chemin) > 200000:
            with open(chemin, encoding="utf-8") as f:
                reste = f.readlines()[-300:]
            with open(chemin, "w", encoding="utf-8") as f:
                f.writelines(reste)
        with open(chemin, "a", encoding="utf-8") as f:
            f.write("%s | %s | %s | %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), genre, os.path.basename(depot), texte))
    except Exception:
        pass


def main():
    import aiguilleur_lib as A
    try:
        entree = json.load(sys.stdin)
    except Exception:
        entree = {}
    if os.environ.get("AIGUILLEUR_OFF") or os.environ.get("AIGUILLEUR_POUSSEE") == "0":
        return
    projet = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    regles = A.conf().get("poussee") or {}
    oks, averts = [], []
    depots, complet = depots_a_voir(projet, regles)
    if not complet:
        texte = "recherche des dépôts coupée à %d dossiers : des clones ont pu être manqués (poussee.racines)." % MAX_DOSSIERS
        journaliser(A, projet, "avert", texte)
        averts.append((projet, texte, "balayage"))
    for depot in depots:
        for genre, texte, etat in traiter(depot, regles):
            journaliser(A, depot, genre, texte)
            (oks if genre == "ok" else averts).append((depot, texte, etat))
    chemin = os.path.join(A.dossier_etat(), "poussee_avertis.json")
    vus = A.lire_json(chemin, {})
    nouveaux = []
    for depot, texte, etat in averts:
        cle = "%s|%s" % (entree.get("session_id") or "?", A.cle(depot))
        if vus.get(cle) != etat:
            vus[cle] = etat
            nouveaux.append(texte)
    if nouveaux:
        if len(vus) > 200:
            vus = dict(list(vus.items())[-100:])
        A.ecrire_json(chemin, vus)
    messages = [t for _, t, _ in oks] + nouveaux
    if not messages:
        return
    sortie = {"systemMessage": "Poussée automatique (aiguilleur) : " + " ".join(messages)}
    if nouveaux:
        sortie["decision"] = "block"
        sortie["reason"] = ("Poussée automatique (aiguilleur), à dire à Adrien en une phrase, sans rien forcer ni pousser toi-même : "
                            + " ".join(nouveaux))
    print(json.dumps(sortie, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
