#!/usr/bin/env python3
"""Garde des sources brutes (PreToolUse Read, Grep, Bash, PowerShell) : on interroge les mesures, on ne lit pas.

Refuse d'afficher un modèle (glTF, OBJ, SMD...) ou un JSON de plus de BRUT_JSON_KO (200 Ko), même avec offset
ou limit. Un script qui ouvre le fichier reste libre. BRUT_LIBRE=1 coupe le garde.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

EXT = (".gltf", ".glb", ".vrm", ".obj", ".smd", ".dmx", ".dae", ".fbx", ".npz", ".blend")
LECTEURS = {"cat", "head", "tail", "type", "gc", "get-content", "sed", "awk", "more", "less", "nl", "strings",
            "xxd", "od", "grep", "rg", "select-string", "sls", "jq"}
COMPTE_SEUL = {"-c", "-l", "-q", "--count", "--files-with-matches", "--quiet"}
REQUETE = r"C:\Project\RECHERCHE_GMOD\depots\castlevania-apprentissage\40_outils\requete.py"


def brut(chemin, cwd):
    c = chemin.strip("\"'")
    if c.lower().endswith(EXT):
        return True
    if not c.lower().endswith(".json"):
        return False
    c = re.sub(r"^/([a-zA-Z])/", r"\1:/", c)
    try:
        taille = os.path.getsize(os.path.join(cwd or ".", c))
    except OSError:
        return False
    return taille > commun.entier_env("BRUT_JSON_KO", 200) * 1024


def dans_commande(commande, cwd):
    """Premier fichier brut qu'un lecteur afficherait, sinon None."""
    for segment in re.split(r"\|\||&&|[|;\n]", commande)[:200]:
        mots = re.findall(r"\"[^\"]*\"|'[^']*'|\S+", segment)
        if mots[:2] == ["rtk", "bypass"] or mots[:1] == ["rtk"]:
            mots = mots[2 if mots[1:2] == ["bypass"] else 1:]
        if not mots or mots[0].lower() not in LECTEURS or COMPTE_SEUL & set(mots):
            continue
        trouve = next((m for m in mots[1:] if brut(m, cwd)), None)
        if trouve:
            return trouve
    return None


def cible(ev):
    outil, entree, cwd = ev.get("tool_name"), ev.get("tool_input") or {}, ev.get("cwd")
    if outil in ("Bash", "PowerShell"):
        return dans_commande(entree.get("command") or "", cwd)
    if outil == "Grep" and entree.get("output_mode") != "content":
        return None
    chemin = entree.get("file_path" if outil == "Read" else "path") or ""
    return chemin if brut(chemin, cwd) else None


def main():
    if os.environ.get("BRUT_LIBRE") == "1":
        return 0
    fichier = cible(commun.lire_evenement())
    if not fichier:
        return 0
    return commun.refuser(
        "Source brute : %s ne se lit pas. Mesures en quelques lignes : python %s source|pieces <nom>, "
        "requete.py <sujet> [motif], ou requete.py cle <fichier> <a.b> pour un JSON." % (fichier, REQUETE))


if __name__ == "__main__":
    sys.exit(main())
