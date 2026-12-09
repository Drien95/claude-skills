#!/usr/bin/env python3
"""Norme unique : passation (reprise.md, 00_lire/passation.md) et noms de fichiers. Voir references/nommage.md.

  python norme.py passation <fichier.md> [...]   contrôle au modèle (code 1 si écart)
  python norme.py renommages <dossier>           renommages PROPOSÉS (TSV) ; ne renomme jamais rien
"""
import os
import re
import sys
import unicodedata

SECTIONS = ("État", "Prochaine commande", "Entrées et sorties", "PR ouvertes", "Pièges")
CARACTERES_MAX = 2200  # une demi-page, hors section écrite par le hook
AUTO = "## Auto"
NOM_OK = re.compile(r"[a-z0-9_.\-]+")
NOMS_LIBRES = {"README.md", "CLAUDE.md", "LECONS.md", "LIRE_EN_PREMIER.md", "JOURNAL.md", "JOURNAL_TOURS.md", "CHANGELOG.md"}
VERSIONNES = (".blend", ".png", ".jpg", ".glb", ".fbx")


def partie_manuelle(texte):
    return re.split(r"^%s\b" % AUTO, texte, flags=re.M)[0].rstrip()


def verifier_passation(texte):
    """Liste des écarts au modèle (vide = conforme)."""
    t = partie_manuelle(texte)
    ecarts = []
    if not re.search(r"^version: \d+\.\d+\.\d+\s*$", t, re.M):
        ecarts.append("ligne « version: X.Y.Z » absente")
    if not re.search(r"^maj: \d{4}-\d{2}-\d{2}\s*$", t, re.M):
        ecarts.append("ligne « maj: AAAA-MM-JJ » absente")
    ecarts += ["section « ## %s » absente" % s for s in SECTIONS if not re.search(r"^## %s\s*$" % s, t, re.M)]
    if len(t) > CARACTERES_MAX:
        ecarts.append("%d caractères, au plus %d : déplacer le détail dans un fichier pointé" % (len(t), CARACTERES_MAX))
    return ecarts


def est_passation(chemin):
    c = chemin.replace("\\", "/")
    return c.endswith(("/00_lire/passation.md", "/docs/passation.md")) or bool(re.search(r"/travail/[^/]+/reprise\.md$", c))


def nom_propose(nom):
    """Nom à la norme : minuscules sans accent ni espace ; None si déjà conforme."""
    if nom in NOMS_LIBRES or NOM_OK.fullmatch(nom):
        return None
    plat = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9_.\-]+", "_", plat)).strip("_")


def ecart_de_nom(chemin):
    """Message si un fichier de travail/<sujet>/ sort de la norme, sinon None."""
    nom = os.path.basename(chemin)
    propose = nom_propose(nom)
    if propose:
        return "nom hors norme « %s » : écrire « %s »" % (nom, propose)
    if "/rendus/" in chemin.replace("\\", "/") and nom.endswith(VERSIONNES) and not re.search(r"_v\d{2,}[._]", nom):
        return "rendu sans version « %s » : <sujet>_<objet>_vNN.ext" % nom
    return None


def renommages(dossier):
    for racine, sous, fichiers in os.walk(dossier):
        sous[:] = [d for d in sous if d not in (".git", "node_modules", "__pycache__")]
        for n in sorted(sous) + sorted(fichiers):
            p = nom_propose(n)
            if p:
                yield os.path.join(racine, n), p


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(a) >= 2 and a[0] == "passation":
        total = 0
        for f in a[1:]:
            ecarts = verifier_passation(open(f, encoding="utf-8-sig").read())
            total += len(ecarts)
            print("%s : %s" % (f, " ; ".join(ecarts) or "conforme"))
        return 1 if total else 0
    if len(a) == 2 and a[0] == "renommages":
        print("actuel\tpropose")
        for actuel, propose in renommages(a[1]):
            print("%s\t%s" % (actuel, propose))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
