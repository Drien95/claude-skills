"""Relais gabarit : ce script est maintenant dans 40_outils/config/restaurer.py. Mêmes arguments."""
import runpy
import sys
from pathlib import Path

cible = (Path(__file__).resolve().parent / "../../40_outils/config/restaurer.py").resolve()
sys.argv[0] = str(cible)
sys.path.insert(0, str(cible.parent))
runpy.run_path(str(cible), run_name="__main__")
