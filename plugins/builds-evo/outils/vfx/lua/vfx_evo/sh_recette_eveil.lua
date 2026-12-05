-- Recette du sort « Éveil » (cible validée 05/12/2026 : pilier d'aura, contour, cailloux manga, débris, éclairs, onde au sol).
-- Données pures : le jeu (cl_vfx_evo.lua) et l'aperçu (vfx.py apercu) lisent ce même fichier. Une version = un numéro.
return {
  nom = "eveil",
  version = 1,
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
  eclairs = { nombre = 3, segments = 7, periode = 0.06, rayon = 80, hauteur = 220, coeur = 2.5, halo = 12 },
  onde = { rayonMax = 260, duree = 0.6, epaisseur = 26, fissures = 9, longueurFissure = 120 },
  budget = { ms = 1.0, dessins = 40, distance = 4000 },
}
