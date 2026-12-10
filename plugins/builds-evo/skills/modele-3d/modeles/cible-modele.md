# Cible du modèle : <nom>

Remplie AVANT la v1, validée par Adrien en UN message (il répond par numéro). Une ligne datée en bas pour tout changement après validation.

1. Rôle et usage en jeu (héros, meute, décor ; distance de vue habituelle) :
2. Réf maîtresse (chemin) + autres réfs (planche) :
3. Style : lisse / facetté ; ombrage plat / doux ; DA :
4. Proportions mesurées sur la réf (tableau partie | mesure | source ; repères `R_...` posés par le script ; rapports dans `cible.json`, `proportions`) :
5. Liste anatomique ou des parties (ce qui doit exister, ce qui est exclu) :
6. Budget de triangles : modèle ___ ; LOD ___ (et combien en même temps à l'écran) ; écrit dans `cible.json` :
7. Matériaux et texture (UV dépliées, résolution, normal map) :
8. Squelette et animations prévues (ou aucune) :
9. Vues imposées (face, profil, 3/4 bas, dessus + gros plans) :
10. Critères « fini quand » (3 à 5, vérifiables sur les vues) :
11. Contacts permis entre objets (œil dans l'orbite…) pour `contacts_permis` :

## Validation
- Validé par Adrien le : AAAA-MM-JJ
- Changements après validation (date, quoi, pourquoi) :

## cible.json (lu par `outils/modele3d/controle_modele.py`)
`ref_2d: true` si la réf est une image : le contrôle exige la table `proportions` (mesurée avec `regle_ref.py`) et un `recouvrement.json` récent (voir `references/regle-mesure.md`).
```json
{"budget_triangles": 5000, "ref_2d": true, "budgets": {"LOD1": 1500}, "contacts_permis": [["Oeil_G", "Peau"]], "un_seul_maillage": true, "ferme": true,
 "proportions": [{"nom": "garrot / longueur du corps", "num": "R_garrot.h", "den": "R_poitrail~R_fesse.y", "valeur": 1.18, "tolerance": 0.08}]}
```
