# Banc de config Claude Code du 06/12/2026

Question d'Adrien : modèles plus forts, effort, plugins, ICM, econome : qu'est-ce qui améliore vraiment le résultat ou la conso ?
Banc lancé en `claude -p` sur le PC d'Adrien (Claude Code 2.1.337, abonnement Max x5), arrêté à 90 % de l'usage.

## Protocole
- 5 tâches : t1 bug d'un parseur KeyValues, t2 spec d'un contrôle de scène EVO, t3 hôtel des ventes v2, t4 collisions OBB 3D (convention d'angles GMod vérifiée sur AngleMatrix de Source), t5 revue d'un projet avec 11 problèmes plantés.
- Qualité : tests cachés (t1 à t4), revue à l'aveugle du code (copies anonymisées), test d'un bug d'arrondi latent, problèmes trouvés (t5).
- Conso : coût en équivalent API, lu comme indice relatif de l'usage de l'abonnement (référence 1x = Sonnet high, config complète d'Adrien).
- 97 essais. Environ la moitié de la conso vient des variantes Fable.

## Résultats

| Variante | Conso relative | Tests cachés t1 à t4 | t5 (11 problèmes) | Note du code à l'aveugle | Bug latent raté |
|---|---|---|---|---|---|
| Sonnet high, config complète (actuel) | 1x | 100 % | 11 | 8,5 | 0 sur 2 |
| Sonnet, config vide (`--setting-sources project,local`) | ~0,45x | 100 % | 11 | 7,75 | 2 sur 2 |
| Sonnet + CLAUDE.md « concis » (claude-token-efficient) | n.r. | 100 % | 11 | 7,0 | n.r. |
| Sonnet xhigh | ~1,65x | 100 % | 11 | 9,0 | 0 sur 2 |
| Opus | ~1,8x | 100 % | 11 | n.r. | 2 sur 2 |
| Sonnet + conseiller Opus | ~3,6x | 100 % | 11 | 8,75 | 0 sur 2 |
| Fable | ~5,2x | 100 % | 11 | n.r. | 0 sur 2 |
| Sonnet + conseiller Fable | ~6,2x | 100 % | 11 | n.r. | 0 sur 2 |
| Sonnet + econome 0.1.0 | n.r. | 100 % | 11 | n.r. | 2 sur 2 |

n.r. : non relevé dans ce journal.

Contexte de départ : 47k jetons avec la config complète (26 plugins, 136 noms d'outils MCP, 100 skills, 20 agents, 147 commandes) contre 24k sans.
Code Mode (`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`) ne s'active pas en `-p` : non mesuré.

## Essai ICM (fiche DA, 12 essais Opus, plan 2 x 2 econome x ICM)
- Chargement par sections nommées (contrat d'étape ICM) contre fichiers entiers : environ 20 % de conso en moins, contrôle de la fiche réussi dans les deux cas. Repris dans `builds-evo/skills/build-evo/references/index-lecture.md` (0.3.15).
- Le reste d'ICM (dossiers d'étapes numérotés, AGENTS.md et CONTEXT.md) recoupe ce que builds-evo fait déjà : pas de migration.

## econome 0.1.0
Pas d'économie visible sur ces tâches (sorties courtes). Quatre bugs trouvés par le banc différentiel (`plugins/econome/banc/diff_econome.py`) : dossier courant jamais retenu, sortie vide après `exit` ou `set -e`, lignes longues jamais coupées, CRLF perdu. Corrigés en 0.1.1.

## Décisions
- Défaut : Sonnet high, socle léger, outils par profil de projet (plugin `aiguilleur`).
- Code subtil : xhigh pour le tour (`/aiguilleur:fort`). Tâche longue à enjeu : conseiller Opus (`/advisor opus`, puis `off`). Pas de Fable en routine.
- Garder CLAUDE.md et les consignes : la config vide note plus bas et rate le bug latent.
- Limites : 2 essais par case pour le bug latent ; tâches de code et de texte seulement, aucun jugement d'image. À faire : banc vision (planches à défauts plantés, Sonnet high, xhigh, Opus) et un vrai build GMod en A/B noté par Adrien.
