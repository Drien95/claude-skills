#!/usr/bin/env python3
"""Relais : serveurs_rc.py vit dans tools/ (gabarit commun). Ancien chemin gardé pour les autres dépôts et le démarrage Windows."""
import runpy
import sys
from pathlib import Path

CIBLE = Path(__file__).resolve().parent.parent / "tools" / "serveurs_rc.py"
sys.path[0] = str(CIBLE.parent)
sys.argv[0] = str(CIBLE)
runpy.run_path(str(CIBLE), run_name="__main__")
