---
name: tableau
description: Ouvre sur le bureau Windows le tableau de bord des sessions Claude Code ouvertes sur le PC (modèle, effort, jetons, agents, dernière activité). Quand Adrien demande à voir ses sessions ou ses fils en cours.
---

# Tableau de bord des sessions

Lancer, sans lire ni résumer les données (la fenêtre les montre, 0 jeton ensuite) :

```
python "<base>/../../tableau.py"
```

Répondre en une ligne avec la sortie de la commande. Le même tableau s'ouvre par « tableau de bord › » sur la carte de démarrage.

Limites à dire si on les demande : les fils cloud n'écrivent rien sur le PC, ils sont absents ; les jetons comptent toute la conversation, agents et conseiller compris ; « en cours » pour un agent = ni terminé ni arrêté, et journal écrit depuis moins de 10 minutes.
