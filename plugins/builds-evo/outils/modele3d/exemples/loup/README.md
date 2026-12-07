# Loup d'essai (07/12/2026)

Refait de zéro avec le skill `modele-3d`, cible = le loup d'Iker validé (`cible-modele.md`, `cible.json`).
Disposition attendue : ces fichiers à la racine d'un dossier de travail, les outils de `outils/` (planche.py, modele3d/) copiés dans `outils/`, la réf dans `ref/`.

| Fichier | Rôle |
|---|---|
| `loup.py` | Le modèle : paramètres en tête (torse, pattes, tête, mâchoire, queue), volumes par anneaux réunis par remaillage voxel, facettes par décimation, repères `R_` |
| `texture.py` | Aplats par face (lumière cuite en 3 tons), traits de flamme et yeux peints au pixel, UV, export `.glb` et LOD |
| `cible.json` | 24 longueurs et épaisseurs mesurées sur la réf (tolérance 8 à 12 %) |
| `version.sh` | Une version : génération, contrôle, texture, planches grise et couleur, comparaisons avec la réf |
| `rendu.sh` | Lance bpy dans la VM du PC (libEGL extraite des paquets Ubuntu pour Workbench) |
| `comparer.sh` | Planche réf contre version, vue par vue |

