---
name: organiser-savoir
description: Norme d'organisation du savoir pour que Claude le lise vite et léger. À charger avant de créer ou réorganiser de la documentation, des notes, des mesures, un journal, un tableau de données ou des images de référence dans un projet.
---

# Organiser le savoir pour Claude

Norme d'Adrien (09/12/2026), tirée du dépôt `castlevania-apprentissage` (mesurée là). But : recherche rapide, contexte léger, qualité intacte. Ce qui compte, c'est le **prix de lecture** : on écrit pour que la session suivante lise 2 000 jetons au lieu de 30 000.

## 1. Les 6 règles
1. **Une entrée courte** (`LIRE_EN_PREMIER.md`, ~800 jetons) qui dit quoi lire pour quel sujet. Rien d'autre à la racine n'est à lire au départ.
2. **Une fiche par sujet, 2 000 jetons au plus** (`<sujet>/LECONS.md`) : un fait par ligne, `- R3 [OBS] texte chiffré → pointeur`. Identifiant stable, jamais renuméroté. Étiquette de fiabilité : OBS mesuré, DED déduit, SRC source, JUG jugement, DEC décision d'Adrien. Le détail vit ailleurs, pointé par `→`, lu à la demande.
3. **Chaque fichier se décrit en une ligne** : docstring (`.py`), titre `# ` (`.md`), ligne d'en-tête (`.tsv`). Un index dérivé (`MANIFEST.tsv` : chemin, jetons, quoi) permet de chercher par `grep -i mot`. Une description écrite à la main se périme : la dériver du fichier.
4. **Le bon format** : `.md` pour le texte ; `.tsv` pour tout tableau (40 à 80 % de jetons en moins que JSON) ; journal = une ligne par fait séparée par ` | ` (JSONL coûte +46 %, à garder pour les machines) ; gros nombres (`.json`, `.npz` > 50 000 jetons) = **SQLite local interrogé par un outil**, jamais lus ; images = original + miniature 800 px (`<nom>.mini.jpg`, ~3 fois moins de jetons à regarder).
5. **Écrire par un outil**, sans relire la fiche : il numérote, versionne, refuse de dépasser le budget et trace dans le journal. Modèle : `40_outils/lecons.py` du dépôt `castlevania-apprentissage`.
6. **Dire ce qu'il ne faut jamais lire en entier** (manifestes, synthèses, gros JSON) dans l'entrée, avec leur prix en jetons.

## 2. Avant de créer quoi que ce soit
| Question | Si oui |
|---|---|
| Une fiche de ce sujet existe ? | L'enrichir par l'outil, pas un second fichier |
| Plus de 2 000 jetons ? | Scinder : fiche courte + détail pointé |
| Données en tableau ? | `.tsv` (le JSON reste la source si un script le lit) |
| Plus de 50 000 jetons de nombres ? | Base SQLite + requête, pas de lecture |
| Images ? | Ajouter les miniatures |
| Nouveau fichier ? | Sa ligne de description, puis régénérer l'index |

## 3. Outil générique
`python <base>/outils/lecture.py` (`<base>` = dossier de ce skill) : `jetons <chemins>` (prix de lecture), `quoi <dossier>` (index TSV chemin / jetons / description dérivée), `tsv <fichier.json>` (vue TSV, avec le gain), `mini <dossier>` (miniatures), `fiche <fichier.md>` (contrôle du budget de 2 000 jetons). Estimation à ±25 % (pas de tokenizer hors ligne).

Détail, formats et exemples mesurés : `references/normes.md`.
