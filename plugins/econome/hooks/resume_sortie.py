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


def resumer(texte, chemin, seuil=6000, tete=40, fin=40):
    if len(texte) <= seuil:
        return texte
    lignes = texte.splitlines()
    milieu = lignes[tete:len(lignes) - fin] if len(lignes) > tete + fin else []
    erreurs = ["  L%d: %s" % (tete + i + 1, l) for i, l in enumerate(milieu) if ERREUR.search(l)][:30]
    out = lignes[:tete]
    out.append("\n[... %d lignes, %d caractères. Sortie complète : %s ...]" % (len(lignes), len(texte), chemin))
    if erreurs:
        out.append("[lignes d'erreur du milieu]")
        out.extend(erreurs)
    if len(lignes) > tete:
        out.append("[fin de la sortie]")
        out.extend(lignes[-fin:] if len(lignes) > tete + fin else lignes[tete:])
    return "\n".join(out) + "\n"


def main():
    chemin = sys.argv[1]
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            texte = f.read()
    except OSError as e:
        sys.stdout.buffer.write(("[coupe-sorties] fichier de sortie illisible : %s\n" % e).encode("utf-8"))
        return 0
    sortie = resumer(texte, chemin, entier("RESUME_SEUIL", 6000), entier("RESUME_TETE", 40), entier("RESUME_FIN", 40))
    sys.stdout.buffer.write(sortie.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
