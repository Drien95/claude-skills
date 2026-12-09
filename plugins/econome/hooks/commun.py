"""Outils partagés par les hooks du plugin econome. Python 3.8+, bibliothèque standard, aucun réseau (Windows)."""
import json
import os
import sys


def lire_evenement():
    brut = sys.stdin.buffer.read()
    try:
        return json.loads(brut.decode("utf-8", errors="replace") or "{}")
    except ValueError:
        return {}


def entier_env(nom, defaut):
    try:
        return int(os.environ.get(nom, defaut))
    except ValueError:
        return int(defaut)


def tailles_contexte(chemin_journal):
    """(contexte de la 1re réponse, contexte de la dernière) du journal ; entrée + cache lu + cache écrit ; (0, 0) si inconnu."""
    premier = dernier = 0
    try:
        with open(chemin_journal, encoding="utf-8", errors="replace") as f:
            for ligne in f:
                if '"usage"' not in ligne:
                    continue
                try:
                    entree = json.loads(ligne)
                except ValueError:
                    continue
                if entree.get("isSidechain"):
                    continue  # sous-agent : son contexte n'est pas celui de la session
                msg = entree.get("message") or {}
                u = msg.get("usage") if isinstance(msg, dict) else None
                if isinstance(u, dict):
                    dernier = ((u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                               + (u.get("cache_creation_input_tokens") or 0))
                    premier = premier or dernier
    except (OSError, TypeError):
        return 0, 0
    return premier, dernier


def taille_contexte(chemin_journal):
    """Contexte de la dernière réponse du journal (0 si inconnu)."""
    return tailles_contexte(chemin_journal)[1]


def dire(texte, erreur=False):
    """Écrit en UTF-8 quel que soit l'encodage de la console Windows (cp1252 casse les accents)."""
    flux = sys.stderr if erreur else sys.stdout
    flux.buffer.write(texte.encode("utf-8"))
    flux.flush()


def _ecrire(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=True))
    sys.stdout.flush()


def refuser(raison):
    """Refus d'un appel d'outil (PreToolUse), expliqué au modèle."""
    _ecrire({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                    "permissionDecisionReason": raison}})
    return 0


def remplacer_entree(nouvelle_entree):
    """Modifie l'entrée SANS décision de permission : les règles et demandes habituelles
    (et les gardes des autres plugins, ex. garde_banc) s'appliquent toujours.
    Un "allow" ici sauterait la demande de permission de toutes les commandes Bash."""
    _ecrire({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": nouvelle_entree}})
    return 0
