#!/usr/bin/env python3
"""Relais : maj_plugins.py vit dans 40_outils/ (gabarit commun). Ancien chemin gardé pour les autres dépôts et le démarrage Windows."""
import runpy
import sys
from pathlib import Path

CIBLE = Path(__file__).resolve().parent.parent / "40_outils" / "maj_plugins.py"
sys.path[0] = str(CIBLE.parent)
sys.argv[0] = str(CIBLE)
runpy.run_path(str(CIBLE), run_name="__main__")
