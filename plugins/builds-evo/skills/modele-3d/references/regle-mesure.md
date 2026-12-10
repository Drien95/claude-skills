# Règle : mesurer la réf avant de modeler (idée vue le 10/12/2026, vidéo YorusDevs « Blender vs Forma »)

Auteur de la vidéo (chiffres à lui, sur armes et décors, non refaits ici) : mesurer le dessin avant de modeler fait passer le recouvrement de 86 % à 95 % et réduit les jetons d'environ 19 %. Vaut aussi avec Blender seul. Il le déconseille pour les personnages et les tissus : chez nous, pour armures, armes, décors et pièces rigides sur planche face/profil ; pas pour le corps ni les têtes (mesure 3D numpy).

## Brief mesuré (point 3 de `cible-modele.md`, avant la v1)
1. **Vues** : pour chaque image, vue (face, profil, 3/4), orthographique ou perspective. Les dimensions ne se prennent QUE sur l'orthographique ; la perspective sert à la silhouette et au détail. Deux images qui se contredisent : l'orthographique gagne pour les tailles, le concept pour la surface ; le noter.
2. **Échelle** : une hauteur réelle du sujet et sa preuve (taille d'un humain, porte, poignée de l'arme). Une valeur retenue, ou marquée `# inféré`.
3. **Règle** : `python outils/modele3d/regle_ref.py ref.png --hauteur-m H [--tete-m T] --sortie regle.png`. Regarder `regle.png` (graduée en m, et en têtes), relever les points (épaule, genou, pointe) en pixels, relancer avec `--repere nom=x,y` : le tableau Markdown (hauteur, % de la hauteur, écart à l'axe, épaisseur par bande) va dans `cible-modele.md` point 4 et dans `cible.json` (`proportions`, 8 à 15 rapports).
4. Tout ce qui n'est pas visible sur la réf (le dos) est écrit « inféré ».

## Boucle de correction (étape 3 du skill)
1. Rendu de la même vue : `vues_modele.py ... --vues face,profil`.
2. `python outils/modele3d/recouvrement.py ref.png rendu.png --niveau blockout` : recouvrement, écart de rapport largeur/hauteur, écart par bande (en points de la largeur de la réf, à telle hauteur du sol), `diff.png` (rouge = réf seule, bleu = rendu seul).
3. Les écarts s'écrivent en mesures, pas en adjectifs : « torse +0,06 de la largeur de la réf entre 45 et 70 % de la hauteur ». Corriger les constantes du script de la pièce, relancer, refaire le rendu, jusqu'à passer.
4. **Limite** : la silhouette ne voit pas une pièce mal placée à l'intérieur (plaque décalée, bras devant le torse). Après le score : planche, 3/4, gros plans, `controle_modele.py`, puis le juge.
5. Tolérances : blockout IoU >= 0,85, bandes 0,05, rapport 5 % ; formes IoU >= 0,90, bandes 0,03, rapport 2 %. Valeurs reprises du skill `blender-image-to-3d` (MIT) de majidmanzarpour, à régler sur nos premières pièces.

## Garder l'exemple
Une fois une pièce passée, ranger son brief et ses scripts comme modèle : la pièce suivante en part (idée de la vidéo).

## Pièges
- Réf avec ombre au sol, légende, règle dessinée : `--rogner x0,y0,x1,y1`, sinon le masque les prend pour le sujet.
- Rendu gris sur fond gris : régler `--seuil` ou rendre sur fond de couleur.
- Chiffres à confirmer sur nos pièces avant de les citer comme gain.

## Pour ne pas l'oublier
- `cible.json` : `"ref_2d": true` (ou `"formes"`). `controle_modele.py` (déjà obligatoire avant de montrer) refuse alors : table `proportions` vide, `recouvrement.json` absent, plus ancien que le modèle, ou hors tolérance.
- `recouvrement.py` écrit `recouvrement.json` à chaque lancement (dans le dossier courant ou `--rapport`) ; le contrôle le cherche à côté de `cible.json` ou via `--recouvrement`.
- `critique-modele` reçoit le score et se concentre sur ce que la silhouette ne voit pas.
