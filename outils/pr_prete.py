#!/usr/bin/env python3
"""Avant d'annoncer une PR : à jour sur main et CI verte. python pr_prete.py [NUMERO] (dans le dépôt)."""
import json
import subprocess
import sys

VERTS = {"SUCCESS", "SKIPPED", "NEUTRAL"}


def verdict(pr: dict) -> list[str]:
    """Raisons de ne pas annoncer ; liste vide = prête. Un statut ci-locale prime sur GitHub Actions."""
    controles = pr.get("statusCheckRollup") or []
    locaux = [c for c in controles if c.get("context") == "ci-locale"]
    raisons = []
    for c in locaux or controles:
        etat = c.get("conclusion") or c.get("state") or c.get("status") or ""
        if etat not in VERTS:
            raisons.append(f"{c.get('name') or c.get('context')} : {etat or 'en cours'}")
    if pr.get("mergeable") != "MERGEABLE":
        raisons.append(f"fusion : {pr.get('mergeable')}")
    if pr.get("mergeStateStatus") == "BEHIND":
        raisons.append("en retard sur main")
    return raisons


def main(argv: list[str]) -> int:
    cible = argv[:1]
    subprocess.run(["gh", "pr", "checks", *cible, "--watch"], capture_output=True, check=False, timeout=900)
    champs = "url,mergeable,mergeStateStatus,statusCheckRollup"
    brut = subprocess.run(["gh", "pr", "view", *cible, "--json", champs], capture_output=True, check=True)
    pr = json.loads(brut.stdout.decode("utf-8"))
    raisons = verdict(pr)
    sans = "" if pr.get("statusCheckRollup") else " (dépôt sans CI)"
    print(f"{pr['url']} : " + ("PAS PRÊTE : " + " ; ".join(raisons) if raisons else "PRÊTE" + sans))
    return 1 if raisons else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
