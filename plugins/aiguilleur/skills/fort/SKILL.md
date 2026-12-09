---
name: fort
description: Passe cette demande en effort xhigh. Pour du code subtil (calculs, arrondis, bornes, état partagé, concurrence, sécurité, migration de données) ou un bug qui résiste. Pas pour le travail courant.
effort: xhigh
---

# Effort fort, pour ce tour seulement

Au banc du 06/12/2026, Sonnet en xhigh a donné la meilleure note de code (9 sur 10) et n'a raté aucun bug caché sur 2 essais, pour 1,65 fois la conso. C'est donc pour les tours où une erreur coûte plus cher que la conso.

1. Avant d'écrire, liste les cas limites : zéro, négatif, arrondi, vide, doublon, ordre, concurrence.
2. Écris un test par cas qui pourrait casser, puis le code.
3. Lance les tests.
4. Si le changement touche de l'argent, des données de joueurs ou la sécurité, propose l'agent `relecteur` avant le commit.

Au tour suivant, l'effort normal du projet revient tout seul.

Dans une session d'un sujet medium (rangement, refactoring), `demarrer.py` force medium pour toute la session et ce skill n'y change rien. Pour du code subtil, ouvre une session sur un autre sujet ou lance `demarrer.py <sujet> --effort-libre` puis redémarre.
