# Décor dessiné par script, solide, 0 prop (Liberación de Varen, 01/12/2026)

Dune, sable de bord, rochers, ruines et dunes de bord : tout est en `Mesh` côté client, et une entité invisible à coque
sur mesure porte les joueurs. Demande d'Adrien : « on le traversait », tout doit être solide et optimisé à fond.
Code de référence : `sites/varen-liberacion/effets/` (`varen_solide.lua` = fabrique commune, `varen_p2_solide.lua`,
`varen_p1_collision.lua`, `collision.py`).

## La fabrique
- Une classe `scripted_ents.Register` par matière, fichier **partagé** (serveur et clients). `ENT:Draw()` vide.
- Coque : `PhysicsInitMultiConvex(coques)`, `SetCollisionBounds`, `SetSolid(SOLID_VPHYSICS)`,
  `SetMoveType(MOVETYPE_NONE)`, `EnableCustomCollisions(true)`, `phys:EnableMotion(false)`, `phys:SetMaterial(...)`
  (`sand`, `rock`, `concrete`, `metal` : sons d'impact). Modèle porteur : `models/hunter/plates/plate025x025.mdl`.
- **Le client bâtit la même coque** (sinon sa prédiction traverse) : `UpdateTransmitState` = `TRANSMIT_ALWAYS`, `Think`
  client (1 s) qui rebâtit et replace la physique. Coques rangées par pavés (640 à 960 u) dans un ordre trié, identique
  des deux côtés ; l'entité ne reçoit que le numéro de pavé par `NetworkVar`.
- Intouchable : `PhysgunPickup`, `GravGunPickupAllowed`, `CanProperty`, `CanTool` renvoient false.
- Posées par le serveur quand le prop repère est collé (`OnEntityCreated` puis timer de 2 s : la teinte arrive après la
  création), retirées par `CallOnRemove`. Aucun hook périodique côté serveur.
- **Conséquence : un addon serveur est obligatoire.** Un script client seul ne rend rien solide. Le dire au cahier.

## Règle d'abord : la collision est ce qu'on voit (Adrien, 05/12 et 06/12/2026)
- Vu : Iker, 43 % du sol solide s'écartait du sol dessiné ; des semaines de reprises. Cause : collision faite à part, après coup.
- Règle : dès la greybox, **un seul générateur** sort le maillage dessiné ET les coques ; aucune collision à la main, aucun écart toléré (même pas la marge de pente ci-dessous si le contrôle la voit).
- Contrôle : exporter les deux maillages (OBJ ou JSON, Z en haut) puis `python outils/controle_collision.py visible.obj collision.obj` : refuse s'il reste un point où l'on flotte, s'enfonce, ou marche sur du vide visible. À chaque version, avant le banc.

## Découper en coques
- Triangles de la surface extrudés vers le bas jusque sous le sol (fond à -24) : convexes par construction.
- Deux triangles presque coplanaires (écart au plan < 2,5 u) = **une** coque à 8 sommets.
- Maille entièrement sous le seuil (4 u dune, 5,5 u sable de bord) : pas de coque.
- Sable dessiné aligné sur le sol solide : la hull joueur (32 u) porte par son bord amont, donc on **descend la coque
  avec la pente** : `z - min(11, 13 x pente)`. Sans ça les pieds flottent sur les pentes.
- Forme sculptée (rochers) : relever la géométrie au banc, puis générer un fichier Lua de données (`collision.py`),
  avec des points témoins pour la vérification.

## Le mouvement reste dans le dessin
Coques fixes. Sable qui coule, gerbes, ondulations : seulement les maillages et les particules clients.

## Bruits de pas par matière (pas de bruit de prop)
Les plaques du dupe sonnent comme du carrelage. `hook PlayerFootstep` partagé, limité à la boîte (repère local) :
choisir la liste (`player/footsteps/sand1-4.wav` ou `concrete1-4.wav`) d'après la place et la classe sous les pieds
(`GetGroundEntity`), `EmitSound(..., 70, 100, volume, CHAN_BODY, 0, 0, SERVER and filtre or nil)`, puis `return true`.

## Vérifier au banc (obligatoire, par commandes de banc jamais livrées)
- **Toujours `util.TraceHull` avec la hull joueur** (-16,-16,0 à 16,16,72, `MASK_PLAYERSOLID`), jamais un rayon seul :
  le rayon passe dans les jointures.
- Grille sur toute la boîte (pas de 70 u) : sol dessiné contre sol solide, compter les points où les pieds s'enfoncent
  de plus de 10 u, ceux sans rien dessous, et le pire écart, zone par zone.
- **Toutes les pierres** : un point témoin par pierre, aucune traversable de haut ; chaque rocher de plus de 40 u arrête
  une hull qui arrive de côté. Résultats Varen : ruines 156 sur 156, rochers de bord 1 070 faces sur 1 070.
- Traversées à pied par un bot (vrai déplacement du jeu) et coût d'une trace joueur sur le décor.

## Ciel peint, voile et rendu encre
- **Aucun voile ni cylindre translucide debout** autour de l'aire de jeu : il passe devant la lune et fait un dôme.
- Aucune surface plate translucide au-dessus d'un sable ondulé (damier).
- Lune peinte posée juste devant le mur de fermeture, le long du regard, avec une marge pour que ni le bas ni le haut du
  disque ne traversent mur ou plafond.
- Sous un étalonnage contrasté, peindre la lune **entre 60 et 205** : plus claire, elle devient un rond blanc. En règle
  générale, valeurs de départ sous 0,94.
- Rendu « encre » noir et blanc à contours blancs (`varen_encre_cl.lua`, validé par Adrien, activé par défaut) :
  `DrawColorModify` (contraste 1,24, couleur 0,04, luminosité -0,05) ; copie de l'écran dans une cible, l'image moins
  elle-même décalée de `max(1, floor(ScrH() / 700 + 0.5))` px (`BLENDFUNC_REVERSE_SUBTRACT`), seuil 26 contre le grain,
  deux directions opposées, bords rajoutés 2 fois en additif ; `DrawBloom` léger. Réglable chez chacun : 0 noir et blanc
  doux, 1 encre, 2 encre sans halo (moins coûteux). Seulement pour qui est dans la boîte.
