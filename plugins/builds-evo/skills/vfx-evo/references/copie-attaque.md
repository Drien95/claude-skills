# Copier une attaque d'anime image contre image (outil `outils/vfx/copie.py`)

Méthode tirée d'Ultimo Tope Patada (14/12/2026). La première fois, le modèle a regardé plus de 80 paires d'images et le fil a coûté cher. Désormais les scripts font le mécanique à 0 jeton, et le modèle ne regarde que la planche des pires paires.

## Étapes (tout sur le PC si possible : GPU, pas de rendu logiciel)
1. **Vidéo** : fichier fourni par Adrien (jamais téléchargé par Claude). `copie.py decouper VIDEO --sortie decoupe --fin 67` donne les images à 12 i/s, des planches de 2 s et `survol.jpg` (4 i/s). Lire **survol.jpg seul** pour découper les plans ; ignorer les gros plans de personnages.
2. **Carte** `carte.json` : `[[t_aperçu, t_vidéo, "passage"], ...]`, un repère par plan. Garder la timeline de l'aperçu et caler chaque plan sur son début dans la vidéo.
3. **Aperçu three.js** : une page avec `window.__etat(t)` (tout est fonction de t) et `window.__vue('camera'|'joueur')`. Effets en 12 i/s (temps des shaders arrondi à 1/12 s). Les plans « coupés » de l'anime (envol, rentrée, comète) sont des quads plein écran en vue caméra.
4. **Captures** : `copie.py capturer apercu.html --sortie ap --fin 13` (`--logiciel` dans le cloud).
5. **Notes** : `copie.py paires --video V --apercu ap --carte carte.json --sortie paires`. Le script imprime la note par passage et les pires paires, et produit `pires.jpg`, **la seule image à regarder**. Corriger le pire passage, recapturer seulement ce passage (`--debut/--fin`), renoter.
6. **Sons** : `copie.py sons V --carte sons.json --sortie sons --sans-voix` (audio-separator, modèle Kim_Vocal_2). Usage perso seulement.
7. **Jeu** : les plans plein écran et les billboards à shader deviennent des flipbooks : capturer l'effet isolé, puis `copie.py flipbook dossier --sortie atlas.png`. GMod lit le PNG (`Material`), et l'extrait Lua est imprimé. Le monde 3D se fait avec la lib `vfx_evo`.

## Règles
- La note n'est pas un jugement : couleurs, clair-obscur et contours servent à **trier**. Une paire mal calée dans la carte (mauvais plan) sort aussi en pire : corriger d'abord la carte.
- Planche côte à côte avant de montrer à Adrien (règle du 14/12).
- GPU de téléphone : `pow(0., x)` et les divisions par 0 donnent NaN (carré plein ou effet invisible). Toujours `pow(max(x, 1e-3), y)` et `max()` aux dénominateurs.
- Un fil par passage, Sonnet pour les retouches (aiguilleur), Opus seulement pour concevoir et juger.
