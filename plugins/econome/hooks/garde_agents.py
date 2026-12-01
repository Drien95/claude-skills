#!/usr/bin/env python3
"""Garde des sous-agents (PreToolUse sur Agent/Task). Repris du projet GMod (R002), 01/12/2026.

- Refuse un sous-agent lancé avec un modèle cher demandé dans l'appel (opus, fable), sauf
  AGENTS_CHERS_OK=1 ou agent d'un plugin d'Adrien qui en a besoin (builds-evo:critique-finale).
- AGENTS_MAX (défaut 0 = sans plafond) : nombre maximal de sous-agents par session. Le projet GMod
  le met à 3 ; pas de plafond par défaut, pour ne pas casser une session de passes builds-evo.
Compteur par session dans <CLAUDE_CONFIG_DIR ou ~/.claude>/econome/etat/.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

CHERS = ("opus", "fable")
AUTORISES = ("builds-evo:critique-finale",)


def compter(ev, maximum):
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(ev.get("session_id") or "sans-session"))[:80]
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    dossier = os.path.join(base, "econome", "etat")
    os.makedirs(dossier, exist_ok=True)
    f = os.path.join(dossier, "agents-%s.txt" % session)
    try:
        with open(f) as h:
            n = int(h.read().strip() or 0)
    except (OSError, ValueError):
        n = 0
    if n >= maximum:
        return n
    with open(f, "w") as h:
        h.write(str(n + 1))
    return None


def main():
    ev = commun.lire_evenement()
    if ev.get("tool_name") not in ("Agent", "Task"):
        return 0
    entree = ev.get("tool_input") or {}
    modele = str(entree.get("model") or "").lower()
    sorte = str(entree.get("subagent_type") or "")
    if (any(c in modele for c in CHERS) and os.environ.get("AGENTS_CHERS_OK") != "1"
            and sorte not in AUTORISES):
        return commun.refuser("Sous-agent refusé : modèle '%s' trop cher pour un sous-agent. "
                              "Relance avec model 'sonnet' ou 'haiku', ou fais-le toi-même." % modele)
    maximum = commun.entier_env("AGENTS_MAX", 0)
    if maximum > 0:
        n = compter(ev, maximum)
        if n is not None:
            return commun.refuser("Sous-agent refusé : %d déjà lancés dans cette session (max %d). Un sous-agent "
                                  "recharge ~30 à 46k jetons (mesure du projet GMod, 01/12/2026). Fais-le toi-même "
                                  "ou ouvre une session neuve." % (n, maximum))
    return 0


if __name__ == "__main__":
    sys.exit(main())
