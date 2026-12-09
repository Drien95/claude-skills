#!/usr/bin/env python3
"""Coût des hooks PreToolUse par appel d'outil : chaque hook installé est lancé à blanc et chronométré.

  python 40_outils/banc_hooks.py SORTIE.tsv [--projet DOSSIER] [--tours N]

Seuls les PreToolUse sont lancés (ils ne font que lire et décider) ; Stop et SessionStart écrivent des
fichiers et se lisent dans les journaux (banc_sessions.py)."""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

CLAUDE = Path.home() / ".claude"
EVENEMENTS = {
    "Bash": {"command": "git status"},
    "PowerShell": {"command": "git status"},
    "Read": {"file_path": __file__},
    "Edit": {"file_path": __file__ + ".banc", "old_string": "a", "new_string": "b"},
}


def charger(chemin: Path) -> dict:
    try:
        return json.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def racines_plugins(projet: Path) -> list[Path]:
    """Dossiers des plugins actifs pour ce projet : portée utilisateur, ou installés pour lui et non coupés."""
    actifs = dict(charger(CLAUDE / "settings.json").get("enabledPlugins", {}))
    actifs.update(charger(projet / ".claude" / "settings.local.json").get("enabledPlugins", {}))
    racines = []
    for nom, entrees in charger(CLAUDE / "plugins" / "installed_plugins.json").get("plugins", {}).items():
        for e in entrees:
            ici = e.get("scope") == "user" or Path(e.get("projectPath") or "") == projet
            if actifs.get(nom) and ici:
                racines.append(Path(e["installPath"]))
                break
    return racines


def hooks_pre(projet: Path) -> list[tuple[str, str, str]]:
    """(source, motif d'outils, commande) de chaque hook PreToolUse."""
    sources = [("utilisateur", CLAUDE / "settings.json", None)]
    sources += [(r.parent.name, r / "hooks" / "hooks.json", r) for r in racines_plugins(projet)]
    trouves = []
    for source, fichier, racine in sources:
        for groupe in charger(fichier).get("hooks", {}).get("PreToolUse", []):
            for h in groupe.get("hooks", []):
                commande = h.get("command", "")
                if racine:
                    commande = commande.replace("${CLAUDE_PLUGIN_ROOT}", racine.as_posix())
                trouves.append((source, groupe.get("matcher") or ".*", commande))
    return trouves


def chronometrer(commande: str, outil: str, projet: Path, tours: int) -> tuple[int, int]:
    evenement = json.dumps({"session_id": "banc-hooks", "hook_event_name": "PreToolUse", "tool_name": outil,
                            "tool_input": EVENEMENTS[outil], "cwd": str(projet), "transcript_path": ""})
    durees, code = [], 0
    for _ in range(tours):
        t0 = time.perf_counter()
        r = subprocess.run(commande, shell=True, input=evenement.encode(), capture_output=True, cwd=projet,
                           timeout=60, check=False, env=dict(os.environ, CLAUDE_PROJECT_DIR=str(projet)))
        durees.append((time.perf_counter() - t0) * 1000)
        code = r.returncode
    return int(statistics.median(durees)), code


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--projet", type=Path, default=Path.cwd())
    ap.add_argument("--tours", type=int, default=5)
    a = ap.parse_args(argv)
    lignes = ["outil\tsource\thook\tmediane_ms\tcode_sortie"]
    for outil in EVENEMENTS:
        for source, motif, commande in hooks_pre(a.projet.resolve()):
            if not re.fullmatch(motif, outil):
                continue
            noms = re.findall(r"([\w-]+)\.(?:py|js)", commande)
            ms, code = chronometrer(commande, outil, a.projet.resolve(), a.tours)
            lignes.append("%s\t%s\t%s\t%d\t%d" % (outil, source, noms[-1] if noms else commande, ms, code))
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    a.sortie.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lignes))
    return 0 if len(lignes) > 1 else 1


if __name__ == "__main__":
    sys.exit(main())
