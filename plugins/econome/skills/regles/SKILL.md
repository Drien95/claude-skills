---
name: regles
description: Les gardes anti-gaspillage d'econome appliquées à la main, là où ses hooks ne tournent pas (fil de projet cloud, claude.ai/code). À charger au début de chaque fil cloud d'un projet où econome est activé (GMod, Saint Seiya, OPTIMUS).
---

# Règles d'econome sans hooks

Constat du 08/12/2026 : dans un fil de projet cloud, les skills des plugins se chargent mais **leurs hooks ne s'exécutent pas** (une lecture de 58 Ko et une sortie de 3 000 lignes sont passées avec econome activé). Ce skill remplace les 5 gardes par des consignes que le fil applique lui-même. En local (`lancer.cmd`, Remote Control), les hooks font ce travail : ce skill est alors inutile.

Vérifier une fois en début de fil : écrire dans `/tmp` un fichier texte de 60 Ko sur une seule ligne, puis le lire avec Read sans offset ni limit. S'il est refusé, les hooks tournent : s'arrêter là. Sinon, appliquer ce qui suit pour tout le fil.

## 1. Sorties Bash (coupe-sorties)
- Une commande qui peut sortir plus de ~6 000 caractères (build, tests, `find`, logs, `ls -R`) : envoyer la sortie dans un fichier, puis n'afficher que son résumé :
  `cmd > /tmp/sortie.log 2>&1; echo "rc=$?"; python "<base>/../../hooks/resume_sortie.py" /tmp/sortie.log`
  (`<base>` = dossier de ce skill, indiqué en tête au chargement. Le résumé garde le début, les lignes d'erreur et la fin.)
- Sinon, borner la sortie avec `| head`, `| tail` ou `grep -c`, et préférer `grep -n` à `cat`.

## 2. Lecture des fichiers (garde de lecture)
- Jamais de Read entier sur un texte de plus de 50 Ko : `wc -c` d'abord, puis `grep -n` pour trouver la zone, puis Read avec `offset`/`limit`.
- Les images et les PDF sont libres, mais pour une planche, on lit la planche, pas chaque capture.

## 3. Modèle (garde de modèle)
- Ne pas changer de modèle en cours de fil au-delà d'environ 30k de contexte : faire la passation, puis le changer au début d'un fil neuf.
- Fabriquer avec Sonnet (effort high, xhigh si c'est subtil). Garder le modèle fort pour concevoir et pour la critique finale.

## 4. Contexte (garde de contexte)
- Un fil cloud démarre vers 95-100k. Rappel vers 350k, passation au plus tard à 380k (le compactage auto vient vers 420k) : finir l'étape en cours, faire la passation du projet (par exemple `passation-saint-seiya`, ou `/builds-evo:relais`), puis proposer un fil neuf.
- Au-delà de 400k : répondre à Adrien, puis passation avant toute nouvelle tâche (rien n'est bloqué).

## 5. Sous-agents (garde d'agents)
- Jamais de sous-agent sur Opus ou Fable, sauf `builds-evo:critique-finale`. Utiliser Sonnet ou Haiku, ou faire le travail soi-même.
- Au plus 3 sous-agents par fil dans un projet GMod. Un sous-agent recharge 30 à 46k jetons.

## 6. Écrire du savoir
- Avant de créer ou réorganiser de la documentation, des notes, des mesures, un journal ou des images de référence : charger `econome:organiser-savoir` (fiches sous 2 000 jetons, TSV, miniatures, SQLite pour le gros).

Si une règle doit être levée (gros fichier nécessaire, critique sur Opus), le demander à Adrien et suivre sa réponse.

## 7. Des outils, pas à la main (règle d'Adrien, 09/12/2026)
- Une correction qui se répète (plusieurs fichiers, plusieurs lignes semblables) ne se fait jamais à la main : écrire ou réutiliser un outil (script, `ss …`), l'appliquer en une passe, puis vérifier (audit, tests).
- Un script par type de correction, et une PR par dépôt pour le lot.
- Une commande = une étape complète (trouver, corriger, vérifier, commiter, pousser) ; les appels indépendants partent ensemble ; ne pas relire ce qu'un script a déjà vérifié.

## 8. Git
- Avant une branche, un commit ou une PR : charger `econome:norme-git`. Jamais de push sur main.

## 9. Règles du savoir (castlevania-apprentissage), sans hooks
En local, `hooks/savoir.py` apporte les règles de `savoir/regles.tsv` tout seul ; en fil cloud, le faire à la main avec le dépôt `castlevania-apprentissage` cloné :
- Au début du fil, sujet connu (yeux, cheveux, visage...) : `python 40_outils/savoir_hook.py paquet <sujet>` (300 jetons au plus).
- Dès qu'un symptôme apparaît (mot d'Adrien, commande en échec, contrôle refusé, juge sous 7,5/10) : `python 40_outils/savoir_hook.py symptome "<le symptôme en une phrase>"` avant de chercher à la main. Rien affiché = pas de règle connue : ne pas insister.
- Quand une règle est appliquée, citer son identifiant (SAV-...) dans le compte rendu ou la leçon ; `savoir.py source ID` donne la vidéo et la minute.
