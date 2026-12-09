#!/usr/bin/env python3
"""Passation automatique (Stop) pour la session d'un sujet (celle qui a lancé demarrer.py <sujet>).

À chaque fin de tour : écrit la section « ## Auto » de travail/<sujet>/reprise.md (fichiers touchés, PR,
dernière commande) et garde une version dans git (refs/passations/<sujet>, sans toucher branche ni index).
Au-delà de PASSATION_SEUIL jetons (200000, filet avant l'auto-compactage vers 230000, puis tous les 20000) : refuse l'arrêt une fois pour faire écrire
la partie manuelle au modèle (norme.py).
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402
import norme  # noqa: E402

TRAVAIL = r"C:\Project\RECHERCHE_GMOD\travail"


def lire_journal(chemin):
    """(sujet, fichiers écrits, PR, dernière commande) tirés du journal de la session."""
    sujet, fichiers, prs, commande = None, {}, {}, ""
    try:
        f = open(chemin, encoding="utf-8", errors="replace")
    except (OSError, TypeError):
        return None, [], [], ""
    with f:
        for ligne in f:
            for url in re.findall(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+", ligne):
                prs[url] = None
            if '"tool_use"' not in ligne:
                continue
            try:
                blocs = (json.loads(ligne).get("message") or {}).get("content") or []
            except (ValueError, AttributeError):
                continue
            for b in blocs if isinstance(blocs, list) else []:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                e = b.get("input") or {}
                if b.get("name") in ("Write", "Edit") and e.get("file_path"):
                    fichiers.pop(e["file_path"], None)
                    fichiers[e["file_path"]] = None
                elif b.get("name") in ("Bash", "PowerShell"):
                    commande = (e.get("command") or "").strip()
                    m = re.search(r"demarrer\.py[\"']?\s+([A-Za-z0-9_-]+)", commande)
                    sujet = m.group(1) if m else sujet
    return sujet, list(fichiers)[-8:], list(prs)[-5:], (commande.splitlines() or [""])[0][:160]


def section_auto(fichiers, prs, commande):
    lignes = [norme.AUTO + " (écrit par le hook, %s)" % time.strftime("%d/%m %H:%M")]
    lignes += ["- fichier : %s" % f for f in fichiers]
    lignes += ["- PR vue : %s" % p for p in prs]
    if commande:
        lignes.append("- dernière commande : `%s`" % commande.replace("`", "'"))
    return "\n".join(lignes)


def versionner(fichier, sujet):
    """Un commit par version dans refs/passations/<sujet> du dépôt qui porte le dossier ; silencieux hors git."""
    def git(*args, entree=None):
        r = subprocess.run(["git", "-C", os.path.dirname(fichier)] + list(args), input=entree,
                           capture_output=True, text=True, encoding="utf-8", timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    ref = "refs/passations/%s" % sujet
    blob = git("hash-object", "-w", fichier)
    arbre = blob and git("mktree", entree="100644 blob %s\treprise.md\n" % blob)
    if not arbre or git("rev-parse", ref + "^{tree}") == arbre:
        return
    parent = git("rev-parse", "--verify", "--quiet", ref)
    commit = git("commit-tree", arbre, "-m", "passation %s" % sujet, *(["-p", parent] if parent else []))
    if commit:
        git("update-ref", ref, commit)


def a_forcer(ev, sujet):
    """Vrai une fois par tranche de 20000 jetons au-delà du seuil."""
    seuil = commun.entier_env("PASSATION_SEUIL", 200000)
    contexte = commun.taille_contexte(ev.get("transcript_path"))
    if seuil <= 0 or contexte < seuil or ev.get("stop_hook_active"):
        return False
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    marque = os.path.join(config, "econome", "passation_%s_%d" % (re.sub(r"\W", "", ev.get("session_id") or ""), (contexte - seuil) // 20000))
    if os.path.exists(marque):
        return False
    os.makedirs(os.path.dirname(marque), exist_ok=True)
    open(marque, "w").close()
    return True


def main():
    ev = commun.lire_evenement()
    sujet, fichiers, prs, commande = lire_journal(ev.get("transcript_path"))
    if not sujet:
        return 0
    reprise = os.path.join(os.environ.get("DEMARRER_TRAVAIL", TRAVAIL), sujet, "reprise.md")
    if not os.path.isdir(os.path.dirname(reprise)):
        return 0
    try:
        with open(reprise, encoding="utf-8-sig") as f:
            texte = f.read()
    except OSError:
        texte = "# Reprise : %s" % sujet
    manuel = norme.partie_manuelle(texte)
    with open(reprise, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n" % (manuel, section_auto(fichiers, prs, commande)))
    versionner(reprise, sujet)
    if a_forcer(ev, sujet):
        ecarts = norme.verifier_passation(manuel)
        sys.stdout.write(json.dumps({"decision": "block", "reason": (
            "Contexte lourd : mets %s à jour MAINTENANT au modèle (version, maj, ## %s ; une demi-page)%s, "
            "puis dis à Adrien de couper la session." % (reprise, ", ## ".join(norme.SECTIONS),
                                                          ". Écarts : " + " ; ".join(ecarts) if ecarts else ""))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
