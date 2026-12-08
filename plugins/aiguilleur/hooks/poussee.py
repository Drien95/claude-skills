"""Hook Stop : poussée automatique des commits en avance, sans jamais forcer (0 jeton si rien à pousser).

À la fin de chaque réponse, pour le dépôt du projet et ceux de `poussee.dossiers` (profils.json) dont
l'origine est dans `poussee.depots` : si la branche courante a des commits que `origin/<branche>` n'a pas,
ils sont poussés (`git push -u origin <branche>:refs/heads/<branche>`, jamais --force). L'amont de la
branche est ramené sur `origin/<branche>` s'il pointait ailleurs. Sans commit en avance : aucun accès réseau.

Il prévient au lieu de pousser quand : l'historique a divergé (retard et avance), la branche est main ou
master d'un dépôt où la config interdit le commit direct, le fetch ou la poussée échoue. L'avertissement est
donné une seule fois par état du dépôt, au modèle (décision block, pour qu'il le dise à Adrien) et en
systemMessage. AIGUILLEUR_POUSSEE=0 coupe le hook. Ne bloque jamais sur une erreur. Journal : poussee.log.
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DELAI_RESEAU = 25
DELAI_POUSSEE = 100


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


def traiter(depot, regles):
    """Événements d'un dépôt : liste de (genre, texte, état) avec genre « ok » ou « avert »."""
    code, url, _ = git(depot, "remote", "get-url", "origin")
    if code != 0:
        return []
    nom = nom_depot(url)
    regle = (regles.get("depots") or {}).get(nom)
    if regle is None:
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
    if branche in ("main", "master") and not regle.get("main"):
        return [("avert", "%s : %d commit(s) directement sur %s, non poussés (le commit direct sur %s est interdit dans ce dépôt : "
                 "déplace-les sur une branche puis une PR)." % (etiquette, avance, branche, branche),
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
    code, _, err = git(depot, "push", "--quiet", "-u", "origin", "%s:refs/heads/%s" % (branche, branche), delai=DELAI_POUSSEE)
    if code == 0:
        return [("ok", "%s : %d commit(s) poussé(s) vers origin/%s." % (etiquette, avance, branche), "")]
    dernier = masquer(err.splitlines()[-1] if err else "délai dépassé")[:200]
    return [("avert", "%s : %d commit(s) en avance, la poussée a échoué (%s). Rien forcé." % (etiquette, avance, dernier),
             "push|%s" % sha(depot, "HEAD"))]


def depots_a_voir(projet, regles):
    vus, liste = set(), []
    candidats = [projet] + list(regles.get("dossiers") or []) + \
        [d for d in os.environ.get("AIGUILLEUR_POUSSEE_DOSSIERS", "").split(os.pathsep) if d]
    for c in candidats:
        if not c or not os.path.isdir(c):
            continue
        code, racine, _ = git(c, "rev-parse", "--show-toplevel")
        if code != 0 or not racine:
            continue
        cle = os.path.normcase(os.path.realpath(racine))
        if cle not in vus:
            vus.add(cle)
            liste.append(racine)
    return liste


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
    for depot in depots_a_voir(projet, regles):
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
