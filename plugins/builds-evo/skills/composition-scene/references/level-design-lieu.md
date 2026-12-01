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
