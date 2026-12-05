-- Recette du sort « Éveil » (cible validée 05/12/2026 : pilier d'aura, contour, cailloux manga, débris, éclairs, onde au sol).
-- Données pures : le jeu (cl_vfx_evo.lua) et l'aperçu (vfx.py apercu) lisent ce même fichier. Une version = un numéro.
return {
  nom = "eveil",
  version = 4,
  temps = { anticipation = 0.5, explosion = 0.2, fin = 1.0, tenueDefaut = 8 },
  couleurs = {                                   -- couleur du sort (défaut rouge) ; aussi « r g b » en commande
    rouge = { 255, 40, 36 }, violet = { 170, 70, 255 }, bleu = { 60, 140, 255 },
    blanc = { 235, 240, 255 }, vert = { 70, 255, 120 }, dore = { 255, 190, 60 },
  },
  couleurDefaut = "rouge",
  pilier = {
    hauteur = 520, segments = 16, alphaInterieur = 0.15,  -- alphaInterieur : vu de dedans (lanceur en 1re personne)
    couches = {                                  -- additif, du cœur vers l'extérieur
      { rayon = 14, evase = 1.0, defil = 1.7, repet = 1, intensite = 1.0 },
      { rayon = 26, evase = 1.15, defil = 1.15, repet = 2, intensite = 0.85 },
      { rayon = 40, evase = 1.45, defil = 0.75, repet = 3, intensite = 0.6 },
    },
    sombre = { rayon = 50, evase = 1.4, alpha = 120, teinte = 0.22 },   -- couche sombre normale derrière (lisible sur sable clair)
    halo = { taille = 150, nombre = 3, alpha = 70 },                     -- halo flou additif le long du pilier
  },
  texture = { largeur = 256, hauteur = 512, trainees = 34, largeurMin = 5, largeurMax = 20, graine = 7 },
  contour = { gonfle = 1.045, alpha = 200 },
  roches = {
    nombre = 12, rayonMin = 55, rayonMax = 140, tailleMin = 7, tailleMax = 22,
    hauteurMin = 40, hauteurMax = 170, montee = 0.9, flotte = 6, tour = 0.18, gravite = 900,
    epaisseurContour = 1.6,                      -- coque inversée noire (u)
    tons = { { 196, 178, 150 }, { 128, 112, 98 }, { 52, 34, 34 } },   -- clair, moyen, ombre (l'ombre prend la teinte du sort)
    lumiere = { 0.35, 0.25, 0.9 },
  },
  debris = { nombre = 30, partEclats = 0.4, vie = 1.4, rayon = 85, montee = 240, tours = 0.6, tailleMin = 2, tailleMax = 5 },
  eclairs = {                                    -- v3 : forme Lightning Beams (MIT) + textures Kenney (CC0), calée sur les captures EVO V2
    canaux = 4, cycle = 0.36, vie = 0.14,        -- chaque canal frappe une fois par cycle, puis se tait
    salve = { nombre = 6, vie = 0.2 },           -- coup groupé à l'explosion
    pied = { 30, 65 }, tete = { 300, 460 }, ecart = { 35, 95 },   -- éclairs VERTICAUX le long du pilier : départ près du sol, rayon, hauteur
    points = 30, amplitude = 0.075, frequence = 1.3, vitesseAnim = 7, epaisseurMin = 0.3,   -- réglages Lightning Beams
    arrivee = 0.04, fondu = 0.2,                 -- l'éclair part du sol et atteint le haut en 0,04 s
    branches = 3, longueurBranche = { 0.15, 0.35 }, largeurBranche = 0.6,
    eclat = 1.3,                                 -- sur-largeur du premier instant (flash)
    lueur = { largeur = 46, alpha = 0.45 },      -- additif, profil Kenney trace_01
    coeur = { largeur = 3.2 },                   -- blanc pur opaque, fin
    bande = { largeur = 24, repet = 110, blanc = 130, teinte = 0.5 },   -- additif, éclair fin Kenney spark_07 rosé (couleur × teinte + blanc)
  },
  -- v4 (05/12/2026, sol v1-v3 « affreux ») : choc bref à bord net, au lieu de l'anneau flou
  onde = { rayonMax = 300, duree = 0.28, epaisseur = 13 },
  -- v4 : cratère calé sur les captures EVO V2 (sol fendu net, grosses dalles sombres qui sortent de biais).
  -- Sol découpé en plaques (Voronoï) ; les plaques du bord basculent (bourrelet) ; des dalles jaillissent du bord.
  cratere = {
    bord = { rayon = { 138, 165 }, cotes = 11 },            -- contour convexe irrégulier du cratère
    anneaux = { { 0, 1 }, { 30, 6 }, { 62, 9 }, { 98, 12 }, { 136, 15 } },   -- germes de Voronoï (rayon, nombre)
    jeu = 2.4, epaisseur = 7,                               -- fente entre plaques (u), épaisseur d'une plaque
    rInterieur = 48, bascule = { 10, 30 }, soulevement = { 1, 8 },   -- plaques du bord : bascule (°) et soulèvement (u)
    montee = 0.24, propagation = 0.12,                      -- durée du soulèvement, retard du centre vers le bord (s)
    dalles = { nombre = 9, rayon = { 96, 140 }, largeur = { 13, 24 }, hauteur = { 30, 72 }, pointe = { 0.5, 0.8 }, bascule = { 14, 34 },
      montee = 0.2, retard = { 0.02, 0.14 } },              -- pierres qui jaillissent du bord, penchées vers l'extérieur
    cailloux = { nombre = 16, taille = { 2.5, 6 } },        -- éboulis au pied des dalles
    fond = { centre = 0.6, bord = 0.05 },                   -- fond vu par les fentes : couleur du sort × centre -> presque noir au bord
    fissures = { nombre = 8, longueur = { 60, 150 }, largeur = 5.5, croissance = 0.14 },   -- cassures nettes hors du cratère
    tons = { { 128, 112, 100 }, { 78, 68, 64 }, { 34, 26, 28 } }, reflet = 0.22,   -- terre : clair, moyen, ombre (plus sombre que les rochers volants)
    epaisseurContour = 1.4,
  },
  budget = { ms = 1.0, dessins = 40, distance = 4000 },
}
