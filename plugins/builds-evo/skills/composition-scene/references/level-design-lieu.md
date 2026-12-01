# Level design d'un lieu : objectif d'expérience, règles, bords (01/12/2026)

Pour un lieu vaste ou fermé (Enfer, caldeira, donjon). Sources et détail dans le coffre OPTIMUS : `level-design-donjon-enfer` (10 techniques), `level-design-regles-enfer`, `level-design-greybox-systemique`, `level-design-ed-key-hangline`. Écrit seulement après lecture des sources par Adrien et un fil ; à relire à la lumière de ses retours.

## 1. Un lieu = lieu + expérience + but + langage
- **Lieu** : un endroit crédible. **Expérience** : suite d'émotions voulues (calme, signe, tension, silence, sommet). **But** : le joueur sait où aller ; on peut cacher le repère, le faire perdre puis retrouver (soulagement). **Langage** : un signe garde le même sens partout (lave = danger, chaîne = route) ; le casser sans raison perd le joueur.
- Les règles du projet (les nôtres, pas celles de Romero ou d'un autre) se déduisent d'un **objectif d'expérience** écrit en une phrase. Une règle sans objectif ne reste pas. Romero sert d'exemple de méthode, pas de loi.
- Seules vérités universelles : la psychologie (le joueur circule comme l'eau : il veut voir chaque recoin, tourne en courbes, cherche les points hauts). Un lieu sans rien à trouver casse ce flux.

## 2. Ne jamais toucher les bords (zone 8 094 × 8 293 × 1 945, 400 props)
1. Couper les lignes de vue : aucun axe droit de plus ~1 500 u, obstacles en travers, vérifié par script de visibilité depuis 20 points.
2. Bord naturel solide dessiné par script (gouffre, falaise), jamais un mur plat.
3. Proche = atteignable ; lointain = clairement décor (ciel 3D, autre rive). Pas de fausse promesse (Romero : « si on voit dehors, on peut y aller »).
4. Horizon par ciel 3D (miniature + caméra à l'échelle, plafond z ≈ 16 054).
5. Boucles : au moins 3 qui se recoupent, aucun cul-de-sac qui montre un mur. 3 étages (~600 u).
6. Un repère géant visible de partout, perdu puis retrouvé ; un point haut avant chaque descente d'escalier.
7. Compression puis détente (couloirs 200 à 400 u, puis caldeiras 3 000 u) ; fond à 60–70 % d'échelle (à mesurer).
Immensité = ruse, pas taille : 8 000 u se traversent en ~25 s en sprint (320 u/s).

## 3. Greybox
- La maquette three.js (étape 7) EST le greybox : volumes gris, hauteur d'yeux 64, parcours chronométré, test des 20 points de vue. Rien d'habillé avant validation ; changer un volume doit rester gratuit.
- L'art ne vient qu'après, et seulement par une **beautiful corner** : un petit coin fini (rarement jouable) pour montrer le rendu final et tester la chaîne d'art. Ne pas la confondre avec une tranche verticale (voir `build-evo/references/etapes-production.md`).
- Le premier lieu (l'arrivée) se finit en dernier, quand on sait ce qu'on y fait entrer.

## 4. Variété et plan de contenu (plusieurs lieux)
Voir `build-evo/modeles/plan-de-contenu.md` : par lieu, environnement, élément mémorable unique, tension, effets/systèmes. Un lieu qui ressemble à un autre n'a pas de raison d'exister. Alterner serré/ouvert, facile/dur, et ne rien répéter deux fois de la même façon.

## 5. Audit « Lynch » : ne pas perdre le joueur (GDC 2021, Aiwazian ; K. Lynch)
Source et détail : note OPTIMUS `level-design-cartes-cognitives`. Se perdre = la carte mentale du joueur ne colle plus à ce qu'il voit. À faire sur le plan de la maquette (vue du dessus), puis en jeu ; un « peut-être » = pas assez clair, on corrige.

| Élément | Question d'audit | Enfer (règles de `level-design-regles-enfer`) |
|---|---|---|
| Chemins | Chaque lieu a-t-il un chemin lisible qui rattrape un joueur égaré ? Le retour se reconnaît-il (aller ≠ retour) ? | chaînes, ponts ; au retour un repère vu d'un autre côté |
| Repères | Fixes, asymétriques (directionnels), vus depuis 3 endroits au moins ? | le géant unique ; effets animés, pas la forme |
| Quartiers | Test du plissement d'yeux : 3 à 5 zones distinctes sur la vue floutée ? Regroupés par sens ou mécanique, pas seulement par couleur ? | lave / os / forêt morte / ruines |
| Bords | Nets et voulus entre quartiers et en bordure de zone (jamais une ligne plate) ? Flou seulement au lointain. | falaise, gouffre solides |
| Nœuds | Chaque croisement important est-il un lieu où l'on s'arrête (scène RP), pas un simple passage ? | caldeira, place des ruines |

Méthode : audit (plan) -> structure lisible sur le plan -> coupe (en jeu, hauteur d'yeux 64) pour l'émotion : un repère fort sur le plan peut ne pas se lire en jeu. **Test sans aide** : maquette et banc avec HUD et repères MJ masqués (même masquage que le duel cinématique) ; sans minimap on cartographie le lieu lui-même, on retient mieux le trajet.
