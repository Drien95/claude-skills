"""Extrait les textures d'éclair du Kenney Particle Pack (CC0) en données Lua pour vfx_evo (voie A : 0 fichier joueur).
Le jeu repeint ces pixels dans une cible de rendu au lancement du sort. Usage : python extraire_kenney.py
Source : Kenney Particle Pack, Kenney Vleugels (kenney.nl), licence CC0 1.0 (voir kenney/License.txt)."""
from pathlib import Path
import numpy as np
from PIL import Image

ICI = Path(__file__).parent
SORTIE = ICI.parent / "lua" / "vfx_evo" / "sh_tex_eclair.lua"


def gris(nom):
    a = np.array(Image.open(ICI / "kenney" / nom).convert("RGBA")).astype(float) / 255
    return a[..., 3] * a[..., :3].mean(-1)


def hexa(g):
    g = np.clip(np.round(g / max(g.max(), 1e-6) * 255), 0, 255).astype(int)
    return "".join("%02x" % v for v in g.flatten())


def main():
    # spark_07 : éclair horizontal fin et ramifié -> texture le long du ruban (u = long, v = travers)
    s = gris("spark_07.png")[187:327, :]
    bande = np.array(Image.fromarray((s * 255).astype(np.uint8)).resize((128, 28), Image.LANCZOS)).astype(float) / 255
    # trace_01 : trait doux vertical -> profil en travers pour la lueur (moyenne des lignes du milieu)
    t = gris("trace_01.png")[200:312, 176:336].mean(0)
    profil = np.array(Image.fromarray((t[None, :] * 255).astype(np.uint8)).resize((32, 1), Image.LANCZOS)).astype(float)[0] / 255
    lignes = [
        "-- GÉNÉRÉ par outils/vfx/sources/extraire_kenney.py : ne pas éditer.",
        "-- Textures d'éclair tirées du Kenney Particle Pack (spark_07, trace_01), Kenney Vleugels (kenney.nl), licence CC0 1.0.",
        "-- Pixels en gris 0-255 (hex), repeints dans une cible de rendu par le jeu et en PNG par l'aperçu.",
        "return {",
        '  source = "Kenney Particle Pack (CC0 1.0) : spark_07, trace_01",',
        '  bande = { L = 128, H = 28, px = "%s" },' % hexa(bande),
        '  lueur = { L = 32, H = 1, px = "%s" },' % hexa(profil),
        "}",
    ]
    SORTIE.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("écrit", SORTIE, SORTIE.stat().st_size, "octets")


if __name__ == "__main__":
    main()
