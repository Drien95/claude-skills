#!/usr/bin/env python3
"""Garde de lecture (PreToolUse sur Read). Repris du projet GMod (R002), 01/12/2026.

Refuse la lecture entière (sans offset ni limit) d'un fichier texte de plus de LECTURE_MAX_KO (50 Ko).
Images, PDF et notebooks passent : leur coût ne suit pas leur taille, et builds-evo lit des planches
de plusieurs centaines de Ko (son hook budget gère déjà les captures).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

LIBRES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".pdf", ".ipynb")


def main():
    ev = commun.lire_evenement()
    if ev.get("tool_name") != "Read":
        return 0
    entree = ev.get("tool_input") or {}
    if entree.get("offset") or entree.get("limit") or entree.get("pages"):
        return 0
    chemin = entree.get("file_path") or ""
    if chemin.lower().endswith(LIBRES):
        return 0
    try:
        taille = os.path.getsize(chemin)
    except OSError:
        return 0
    max_ko = commun.entier_env("LECTURE_MAX_KO", 50)
    if max_ko <= 0 or taille <= max_ko * 1024:
        return 0
    return commun.refuser(
        "Lecture entière refusée : %s fait %d Ko (max %d Ko). Cherche d'abord la zone utile avec Grep "
        "(numéros de ligne), puis relis avec offset et limit." % (chemin, taille // 1024, max_ko))


if __name__ == "__main__":
    sys.exit(main())
