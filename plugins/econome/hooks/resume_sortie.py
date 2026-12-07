#!/usr/bin/env python3
"""Affiche une sortie de commande en entier si elle est courte, sinon : début + lignes d'erreur + fin.

  python resume_sortie.py <fichier>
Seuil : RESUME_SEUIL caractères (6 000). Lignes gardées : RESUME_TETE (40), RESUME_FIN (40), 30 lignes d'erreur au plus.
"""
import os
import re
import sys

ERREUR = re.compile(r"error|erreur|exception|traceback|fail|fatal|warning|stack|panic|denied", re.I)


def entier(nom, defaut):
    try:
        return int(os.environ.get(nom, defaut))
    except ValueError:
        return defaut


LIGNE_MAX = 400


def couper_ligne(l):
    return l if len(l) <= LIGNE_MAX else "%s [+%d car]" % (l[:LIGNE_MAX], len(l) - LIGNE_MAX)


def compter(lignes, maxi, budget):
    """Nombre de lignes gardées : au plus maxi, et au plus budget caractères (lignes déjà coupées)."""
    n = total = 0
    for l in lignes[:maxi]:
        total += len(couper_ligne(l)) + 1
        if n and total > budget:
            break
        n += 1
    return n


def resumer(texte, chemin, seuil=6000, tete=40, fin=40):
    if len(texte) <= seuil:
        return texte
    lignes = texte.splitlines()
    # Début et fin bornés en lignes ET en caractères : une sortie à lignes très longues
    # (markdown, JSON minifié) passait sinon en entier.
    h = compter(lignes, tete, seuil * 2 // 5)
    f = compter(list(reversed(lignes[h:])), fin, seuil * 2 // 5)
    milieu = lignes[h:len(lignes) - f]
    erreurs = ["  L%d: %s" % (h + i + 1, couper_ligne(l)) for i, l in enumerate(milieu) if ERREUR.search(l)][:30]
    out = [couper_ligne(l) for l in lignes[:h]]
    out.append("\n[... %d lignes, %d caractères. Sortie complète : %s ...]" % (len(lignes), len(texte), chemin))
    if erreurs:
        out.append("[lignes d'erreur du milieu]")
        out.extend(erreurs)
    if f:
        out.append("[fin de la sortie]")
        out.extend(couper_ligne(l) for l in lignes[len(lignes) - f:])
    return "\n".join(out) + "\n"


def main():
    chemin = sys.argv[1]
    try:
        with open(chemin, encoding="utf-8", errors="replace", newline="") as f:
            texte = f.read()
    except OSError as e:
        sys.stdout.buffer.write(("[coupe-sorties] fichier de sortie illisible : %s\n" % e).encode("utf-8"))
        return 0
    sortie = resumer(texte, chemin, entier("RESUME_SEUIL", 6000), entier("RESUME_TETE", 40), entier("RESUME_FIN", 40))
    sys.stdout.buffer.write(sortie.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
