#!/bin/bash
# Une version complète : génération, contrôle, texture, vues grises + couleur, comparaison. Usage : bash outils/version.sh 06
V=$1; R="bash outils/rendu.sh"; VUES="--vues face,profil,34,34bas,dessus,dos --gros-plan R_crane:34 --gros-plan R_crane:face"
$R loup.py --version $((10#$V)) 2>&1 | grep "^v"
$R outils/modele3d/controle_modele.py loup_v$V.blend --cible cible.json 2>&1 | grep -v "^Info\|^$\|Read blend\|^attention" > controle-v$V.txt
grep -c "ERREUR" controle-v$V.txt | sed 's/^/erreurs : /'; grep "ERREUR\|HORS" controle-v$V.txt
$R outils/modele3d/vues_modele.py loup_v$V.blend --moteur workbench --sortie vues-v$V $VUES >/dev/null 2>&1
bash outils/comparer.sh $V 2>&1 | tail -1
$R texture.py loup_v$V.blend 2>&1 | grep "^texture"
$R outils/modele3d/vues_modele.py loup_v${V}_tex.blend --moteur workbench --aplat --contour --sortie vues-v${V}-couleur $VUES 2>&1 | tail -1
bash outils/comparer.sh $V couleur 2>&1 | tail -1
