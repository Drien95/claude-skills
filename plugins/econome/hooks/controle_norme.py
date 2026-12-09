#!/usr/bin/env python3
"""Contrôle de la norme après chaque écriture (PostToolUse Write|Edit) : passations et noms dans travail/<sujet>/."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402
import norme  # noqa: E402


def ecarts(chemin):
    if norme.est_passation(chemin):
        try:
            with open(chemin, encoding="utf-8-sig") as f:
                return norme.verifier_passation(f.read())
        except OSError:
            return []
    if re.search(r"/travail/[^/]+/", chemin.replace("\\", "/")):
        e = norme.ecart_de_nom(chemin)
        return [e] if e else []
    return []


def main():
    chemin = (commun.lire_evenement().get("tool_input") or {}).get("file_path") or ""
    liste = ecarts(chemin)
    if liste:
        sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
            "Hors norme (%s) : %s" % (os.path.basename(chemin), " ; ".join(liste))}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
