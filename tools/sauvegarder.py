"""Sauvegarde additive des dossiers de travail Saint Seiya vers un autre disque.

Usage : python sauvegarder.py
Trois niveaux : miroir git (branches, tags, stash), instantané versionné du non commité,
copie des dossiers lourds hors git et de l'historique des conversations Claude.
Les sources sont seulement lues. Rien n'est jamais effacé à destination.
Seuls les dossiers listés ici sont parcourus, jamais le reste du dossier des projets.
"""
import datetime
import os
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(os.environ.get("SAUVEGARDE_SOURCE") or Path(__file__).resolve().parents[2])
DEST = Path(os.environ.get("SAUVEGARDE_DEST", "D:/sauvegarde_travail"))
CLAUDE = Path(os.environ.get("SAUVEGARDE_CLAUDE", str(Path.home() / ".claude")))
DEPOTS = ["SaintSeiya_GMod", "RECHERCHE_GMOD", "claude-skills",
          "RECHERCHE_GMOD/depots/castlevania-apprentissage", "RECHERCHE_GMOD/travail/cheveux"]
SANS_GIT = ["atelier_tete"]
LOURDS = ["SaintSeiya_GMod/Assets", "SaintSeiya_GMod/refs", "SaintSeiya_GMod/blend",
          "SaintSeiya_GMod/src", "SaintSeiya_GMod/modelsfinding", "atelier_tete",
          "RECHERCHE_GMOD/travail", "RECHERCHE_GMOD/sources"]
CONVERSATIONS = ["C--Project-SaintSeiya-GMod", "C--Project-RECHERCHE-GMOD",
                 "C--Project-atelier-tete", "C--Project-claude-skills"]
MOTIFS = ["node_modules/", "__pycache__/", ".venv/", "_srcds/", "tuiles/", "tiers/", "*.zip", ".secrets/", ".env"]
IGNORES = {".git", "__pycache__", "node_modules", ".secrets"}
TAILLE_MAX = 20 * 1024 * 1024
DELAI = 1800


def lancer(commande):
    r = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=DELAI, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def exiger(commande):
    code, sortie, erreur = lancer(commande)
    if code != 0:
        raise RuntimeError(erreur.splitlines()[-1] if erreur else f"code {code}")
    return sortie


def nom(relatif):
    return relatif.replace("/", "__")


def depot_nu(chemin):
    """Crée au besoin un dépôt nu à destination, reflog gardé sans limite."""
    if not (chemin / "HEAD").exists():
        exiger(["git", "init", "--bare", "-q", str(chemin)])
        for cle, valeur in (("core.logAllRefUpdates", "always"), ("gc.reflogExpire", "never"),
                            ("gc.reflogExpireUnreachable", "never"), ("core.autocrlf", "false"),
                            ("core.longpaths", "true"), ("user.name", "sauvegarde"),
                            ("user.email", "sauvegarde@localhost")):
            exiger(["git", "--git-dir", str(chemin), "config", cle, valeur])
    return chemin


def historique(relatif):
    source = SOURCE / relatif
    cible = depot_nu(DEST / "historique" / f"{nom(relatif)}.git")
    refs = ["+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*"]
    # git refuse de recevoir refs/stash : chaque remise part sous son empreinte, aucune n'est écrasée
    remises = lancer(["git", "-C", str(source), "stash", "list", "--format=%H"])[1].split()
    refs += [f"{sha}:refs/sauvegarde/stash-{sha}" for sha in remises]
    exiger(["git", "-C", str(source), "push", "-q", "--no-verify", str(cible), *refs])


def fichiers(dossier):
    """Fichiers d'un dossier, sans suivre les dépôts ni les caches."""
    for racine, sous, noms in os.walk(dossier):
        sous[:] = [s for s in sous if s not in IGNORES]
        for n in noms:
            yield Path(racine) / n


def instantane(relatif):
    """Commit de l'état réel du dossier, non suivi compris, sans rien écrire dans la source."""
    source = SOURCE / relatif
    cible = depot_nu(DEST / "instantanes" / f"{nom(relatif)}.git")
    gros = ["/" + f.relative_to(source).as_posix() for f in fichiers(source) if f.stat().st_size > TAILLE_MAX]
    (cible / "info").mkdir(exist_ok=True)
    (cible / "info" / "exclude").write_text("\n".join(MOTIFS + gros) + "\n", encoding="utf-8")
    base = ["git", "--git-dir", str(cible), "--work-tree", str(source)]
    lancer(base + ["add", "-A", "--ignore-errors"])
    if lancer(base + ["diff", "--cached", "--quiet"])[0] != 0:
        exiger(base + ["commit", "-q", "--no-verify", "-m", datetime.datetime.now().isoformat(timespec="seconds")])


def long_chemin(chemin):
    """Sous Windows, lève la limite de 260 caractères."""
    return Path("\\\\?\\" + os.path.abspath(chemin)) if os.name == "nt" else Path(chemin)


def copier(source, cible):
    """Copie les fichiers neufs ou plus récents, ne supprime jamais."""
    rates = []
    source, cible = long_chemin(source), long_chemin(cible)
    for f in fichiers(source):
        arrivee = cible / f.relative_to(source)
        try:
            avant = f.stat()
            if arrivee.exists() and arrivee.stat().st_mtime >= avant.st_mtime - 2:
                continue
            arrivee.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, arrivee)
        except OSError as e:
            rates.append(f"{f.name} ({e.strerror})")
    if rates:
        raise RuntimeError(f"{len(rates)} fichier(s) non copié(s), dont {rates[0]}")


def taches():
    for relatif in DEPOTS:
        if (SOURCE / relatif / ".git").exists():
            yield f"historique {relatif}", historique, (relatif,)
            yield f"instantané {relatif}", instantane, (relatif,)
    for relatif in SANS_GIT:
        if (SOURCE / relatif).is_dir():
            yield f"instantané {relatif}", instantane, (relatif,)
    for relatif in LOURDS:
        if (SOURCE / relatif).is_dir():
            yield f"copie {relatif}", copier, (SOURCE / relatif, DEST / "copies" / relatif)
    for projet in CONVERSATIONS:
        if (CLAUDE / "projects" / projet).is_dir():
            yield f"conversations {projet}", copier, (CLAUDE / "projects" / projet, DEST / "conversations" / projet)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    debut, faites, erreurs = datetime.datetime.now(), 0, []
    for libelle, fonction, arguments in taches():
        try:
            fonction(*arguments)
            faites += 1
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
            erreurs.append(f"{libelle} : {e}")
    duree = int((datetime.datetime.now() - debut).total_seconds())
    ligne = f"{debut:%F %T} | ok {faites} | erreurs {len(erreurs)} | {duree} s | {' ; '.join(erreurs)[:600]}"
    with open(DEST / "journal.log", "a", encoding="utf-8") as journal:
        journal.write(ligne.replace("\n", " ") + "\n")
    if sys.stdout:
        print(ligne)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
