---
name: concevoir
description: Passe CE tour sur Opus pour concevoir (plan d'architecture, découpage d'un chantier, choix technique lourd) ou pour la critique finale. Pas pour fabriquer : la fabrication reste sur le modèle du profil (Sonnet medium).
model: opus
effort: medium
---

# Conception sur le modèle fort, pour ce tour seulement

Le profil fait tourner la session sur Sonnet en effort medium. Ce tour passe sur Opus en medium, puis le modèle du profil revient seul. Gros enjeu : `/model opus` puis `/effort high` à la main.

1. Rends un plan court : objectif, « fini » défini, étapes numérotées, risques, ce qui est hors champ.
2. Chaque étape doit pouvoir être faite par Sonnet sans reconception.
3. Termine par la première étape à lancer.

Coût : changer de modèle relit tout le contexte une fois. À lancer au début d'un chantier, pas au milieu d'une longue conversation. Pour la critique d'un rendu 3D ou d'un build, l'agent `builds-evo:critique-finale` (Opus) reste le bon outil.
