# Assembler la scène et la livrer

## Boîte relative (règle Azeno, 25/11)
- Où qu'on colle le build, il a sa boîte h × L × l FIXE relative au **prop repère** du dupe. Repérage une fois par seconde sur ce prop ; tout ce qui vient de props figés (positions, axes) est mis en cache à ce moment.
- Jamais de coordonnées de map, même pour un wipe : le build est cherché autour du joueur ou par le repère.
- Tester au banc aux **vraies coordonnées de la zone** (une démo posée plus bas a masqué le plafond).
- Le banc a sa copie (porte flatgrass) ; la livraison garde la porte de la vraie map.

## Script de scène
- Un seul `build.py` de scène qui génère le script final par patchs `rep()` (chaque ancre présente une seule fois, sinon assert) ; un bloc `bloc_vNN.py` par retouche.
- Chaque pièce = un module (table + fonctions), à cause des 200 locales.
- Séquences en temps brut, commandes suivante / précédente / aller à N ; chaque séquence tient sa dernière image.

## Addon serveur
- `lua/autorun/<nom>_init.lua` (vérifie la map, `AddCSLuaFile`, `include`) + `lua/<nom>/sh_config.lua`, `sv_*.lua`, un `cl_<module>.lua` par pièce (comme le Lac noir, pas un seul `cl_scene.lua`) ; sons dans `sound/<nom>/` envoyés par `resource.AddFile`.
- Droits : `IsAdmin` + SteamID listés dans `sh_config`, revérifiés côté serveur ; convar d'accès. Joueurs qui arrivent en cours : état envoyé après `PlayerInitialSpawn`.
- État partagé (A2, 26/11/2026) : le serveur tient l'état complet et un numéro de version ; il l'envoie aux joueurs dans la boîte qui n'ont pas la dernière version (relevé toutes les 0,5 s) : celui qui arrive ou entre dans la boîte est rattrapé ; le client redemande l'état à `InitPostEntity`. Sons rejoués seulement si l'événement vient de partir.
- Ancre par motif de props et commandes `ancre` (MJ) et `diag` (joueur) : voir `pieges-lua.md`.
- Messages (règle d'Adrien, 26/11/2026) : JAMAIS de notification à l'écran (chat en haut à gauche, `chat.AddText`, `notification.*`, `PrintMessage` en `HUD_PRINTTALK`/`HUD_PRINTCENTER`) : seulement la console (`ply:PrintMessage(HUD_PRINTCONSOLE, …)` pour le MJ, `print`/`MsgC` côté serveur et client). Vérifier par grep avant de livrer.
- Commandes : lancer, stop, séquence suivante/précédente/N, effacer (avec confirmation dans les 15 s). README avec `bind` suggérés, jamais imposés.
- Toujours livrer (règle d'Adrien, A2, 26/11/2026) : (1) la liste complète des commandes, dans le README et dans un `COMMANDES.md` à part, en tableau « nom | arguments | qui peut la taper | ce qu'elle fait | exemple », plus la même liste dans la note OPTIMUS du build ; (2) une commande d'effacement TOTAL à double confirmation en 10 s (`<nom>_tout_effacer`) : supprime les props du build repéré et sa gravure (jamais ceux d'un autre build), vide l'état, les timers et les hooks côté serveur, et chez tous les clients les effets, particules, ClientsideModels, sons, maillages et ambiance ; le `diag` montre ensuite « aucun build, rien d'actif ». Distinguer clairement dans le README remise à zéro de séquence, retrait du build et effacement total. Test au banc : un build voisin reste intact, 0 hook ni timer restant.
- Comment faire l'effacement total (A2, PR creations-evo #7, 26/11/2026, testé au banc : 79/79 retirés, 6 parasites intacts, 0/28 hook) :
  - **Retrait par plan** : générer depuis la scène du dupe un `sv_plan.lua` (modèle + position relative à la tête) et ne retirer que les props à leur place (tolérance 4 u, chaque prop pris une fois). Jamais « les modèles du dupe dans la boîte » : un build voisin aux mêmes modèles y passerait.
  - **Hooks client par registre** : `C.hook(ev, nom, fn)` à la place de `hook.Add` (note et pose), `C.surExtinction(fn)` pour le nettoyage de chaque fichier (ClientsideModel:Remove, Mesh:Destroy, RenderOverride et SetNoDraw rendus, état vidé), en fin de fichier. `C.eteindreTout()` retire tous les hooks notés ; `C.rallumer()` les remet quand le serveur renvoie une ancre. `C.hooksActifs()` sert au `diag` (n/total).
  - **Serveur en veille** : timer de relais et hook `OnEntityCreated` créés par `C.reveiller()`, retirés par `C.endormir()` ; toute commande MJ appelle `C.reveiller()` (après un nouveau collage, `etat` suffit). Message réseau `NET_TOUT` en `net.Broadcast` (pas seulement la boîte).
  - Limite : un `sound.Play` déjà parti ne s'arrête pas (2 s) ; le dire dans le README.
- Adrien a l'autorisation du staff pour un addon serveur ; le test final se fait sur EVO par le staff.

## Livraison
- Dossier `<création>/` dans `Drien95/creations-evo` (README, dupe.txt, scenario.md, addon) par PR.
- Vérifier qu'une PR n'est pas déjà mergée avant d'y pousser ; sinon nouvelle PR depuis main.
- Avant de livrer (A2, 26/11/2026, question d'Adrien) : dupe figé (aucune clé `Frozen`), rien de mobile donc pas de bruit de props ni de soudure utile, collisions vérifiées au banc par trace (assises qui portent, décor traversable), puis perma par le staff (PermaProps).
- Map protégée par son vendeur (Hueco) : pas de test local, ne jamais contourner. Recréer la zone sur flatgrass pour juger.

## Dépôt public (Liberación de Varen, 01/12/2026)
- `creations-evo` est public : **aucun SteamID ni nom** dans la livraison. `AUTORISES` livré vide avec deux exemples factices (le staff remplit, le README le dit) ; le script d'assemblage retire les noms et refuse tout reste du banc (assert). Contrôler aussi les exemples du `COMMANDES.md`.
- Scénario et phrases du MJ deviennent lisibles par tous : le signaler à Adrien avant l'envoi.
- **Le mode auto peut refuser le push et la PR** (fuite vers un dépôt public), même après « on commit ». Ne pas contourner : faire le commit local, puis Adrien écrit l'autorisation de push dans le fil, ajoute une règle de permission, ou lance git lui-même depuis le dossier du dépôt.
- Vidéo pour Discord : **moins de 20 Mo**. H.264 720p en deux passes, 470 kbit/s vidéo + 96 kbit/s AAC = 18,2 Mo pour 4 min 18.

## Test de fin standard (Sumii, 28/11/2026 : wipe et visibilité vérifiés à la livraison)
À écrire dès la 1re pièce jouable (étape 13 de `build-evo`), à rejouer à chaque lot, pas à la fin. Gabarit : `build-evo/modeles/test-de-fin.md`.
- **Wipe** : effacer puis recoller au même endroit ; props et décor script reviennent, `diag` dit « rien d'actif » après l'effacement, un build voisin est intact, 0 hook ni timer.
- **Visibilité à 2 places** (MJ + joueur) : ce qui est réservé au MJ n'apparaît pas chez le joueur ; le joueur de la scène n'est ni admin ni MJ ; un joueur hors boîte ne voit ni n'entend rien.
- **Coût** : une commande de mesure (ms par image, dessins, 1 % pire) lancée par hook avant d'optimiser.
