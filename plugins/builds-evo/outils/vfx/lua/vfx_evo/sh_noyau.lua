-- vfx_evo : noyau PUR du sort (aucune fonction GMod, seulement math et tables).
-- La même source sert au jeu (cl_vfx_evo.lua) et à l'aperçu de Claude (vfx.py la fait tourner par LuaJIT/lupa) :
-- ce que montre l'aperçu est exactement ce que calcule le jeu. Tout est fonction du temps t (aucun état intégré).
-- Repère : unités Source, z en haut, origine = pieds du lanceur au début du sort.
local N = {}

-- ---------- outils ----------
-- Hasard déterministe (Park-Miller) : exact en double, identique en Lua, Python et JS.
function N.alea(graine)
  local s = (math.floor(graine) % 2147483646) + 1
  return function(a, b)
    s = (s * 16807) % 2147483647
    local r = (s - 1) / 2147483646
    if a then return a + (b - a) * r end
    return r
  end
end

local function borne(x) if x < 0 then return 0 elseif x > 1 then return 1 end return x end
local function sortie(x) x = borne(x); local y = 1 - x; return 1 - y * y * y end     -- ease-out cubique
local function entree(x) x = borne(x); return x * x * x end                         -- ease-in cubique
N.borne, N.sortie, N.entree = borne, sortie, entree

local function normer(x, y, z)
  local l = math.sqrt(x * x + y * y + z * z)
  if l < 1e-9 then return 0, 0, 1 end
  return x / l, y / l, z / l
end
N.normer = normer

-- rotation d'un point autour d'un axe unitaire (Rodrigues), angle en radians
function N.tourner(px, py, pz, ax, ay, az, a)
  local c, s = math.cos(a), math.sin(a)
  local d = (ax * px + ay * py + az * pz) * (1 - c)
  return px * c + (ay * pz - az * py) * s + ax * d,
         py * c + (az * px - ax * pz) * s + ay * d,
         pz * c + (ax * py - ay * px) * s + az * d
end

-- ---------- formes : générateur partagé sh_formes.lua ----------
local Fo = include("vfx_evo/sh_formes.lua")
N.formes = Fo
N.roche = Fo.roche          -- rocher manga facetté (validé 05/12/2026)

-- Ton manga (1 clair, 2 moyen, 3 ombre teintée) d'une face selon sa normale monde.
function N.ton(nx, ny, nz, lum)
  local d = nx * lum[1] + ny * lum[2] + nz * lum[3]
  if d > 0.45 then return 1 elseif d > -0.15 then return 2 end
  return 3
end

-- ---------- peinture de la texture du pilier ----------
-- Liste de triangles {x1,y1,x2,y2,x3,y3, r,g,b,a} sur une toile L x H (y vers le bas), qui se répète en v.
-- Traînées verticales à pointe (dents de scie), trois couches emboîtées : bord couleur sombre, couleur, cœur blanc.
function N.peindrePilier(tex, couleur)
  local r = N.alea(tex.graine)
  local L, H = tex.largeur, tex.hauteur
  local cr, cg, cb = couleur[1], couleur[2], couleur[3]
  local couches = {
    { 1.0, cr * 0.45, cg * 0.45, cb * 0.45 },
    { 0.62, cr, cg, cb },
    { 0.26, 255, 255 * 0.5 + cg * 0.5, 255 * 0.5 + cb * 0.5 },
  }
  local tris = {}
  local function tri(x1, y1, x2, y2, x3, y3, c)
    tris[#tris + 1] = { x1, y1, x2, y2, x3, y3, c[2], c[3], c[4], 255 }
  end
  for _ = 1, tex.trainees do
    local x = r(0, L)
    local w = r(tex.largeurMin, tex.largeurMax)
    local bas = r(0, H)
    local long = r(0.3, 0.8) * H
    local pointe = r(0.6, 1.6) * w
    for _, c in ipairs(couches) do
      local hw = w * c[1] * 0.5
      local lc = long * (0.55 + 0.45 * c[1])
      for _, dy in ipairs({ -H, 0, H }) do                 -- copies pour la répétition verticale
        local yb, yh = bas + dy, bas + dy - lc
        if yb > 0 and yh - pointe < H then
          tri(x - hw, yh, x + hw, yh, x + hw, yb, c)
          tri(x - hw, yh, x + hw, yb, x - hw, yb, c)
          tri(x - hw, yh, x, yh - pointe * c[1], x + hw, yh, c)
        end
      end
    end
  end
  return tris
end

-- Lueur ronde douce (halo, étincelles) : disques concentriques gris, du bord sombre au centre clair.
-- pixels gris d'une texture embarquée (hex « rrggbb... » 1 octet par pixel) -> tableau 1..L*H, ligne par ligne
function N.pixels(t)
  local out, px = {}, t.px
  for k = 1, t.L * t.H do out[k] = tonumber(px:sub(2 * k - 1, 2 * k), 16) end
  return out
end

function N.peindreLueur(taille)
  local tris, c, n, nb = {}, taille / 2, 24, 14
  for k = 1, nb do
    local rr = c * (1 - (k - 1) / nb)
    local x = (k - 1) / (nb - 1)
    local v = math.floor(255 * x * x)
    for s = 0, n - 1 do
      local a1, a2 = s / n * math.pi * 2, (s + 1) / n * math.pi * 2
      tris[#tris + 1] = { c, c, c + math.cos(a1) * rr, c + math.sin(a1) * rr, c + math.cos(a2) * rr, c + math.sin(a2) * rr, v, v, v, 255 }
    end
  end
  return tris
end

-- Couleur d'une face de rocher : 3 tons selon la lumière ; l'ombre prend la teinte du sort ; reflet du pilier côté sort.
-- (nx,ny,nz) normale monde ; (cx,cy) direction horizontale unitaire du rocher vers le pilier.
function N.couleurFace(R, nx, ny, nz, cx, cy, couleur)
  local k = N.ton(nx, ny, nz, R.lumiere)
  local t = R.tons[k]
  local r, g, b = t[1], t[2], t[3]
  if k == 3 then r, g, b = r * 0.65 + couleur[1] * 0.35 * 0.5, g * 0.65 + couleur[2] * 0.35 * 0.5, b * 0.65 + couleur[3] * 0.35 * 0.5 end
  if nx * cx + ny * cy > 0.55 then
    local k = R.reflet or 0.6                  -- part de la couleur du sort sur les faces tournées vers le pilier
    r, g, b = r * (1 - k) + couleur[1] * k, g * (1 - k) + couleur[2] * k, b * (1 - k) + couleur[3] * k
  end
  return math.floor(r), math.floor(g), math.floor(b)
end

-- ---------- le sort « Éveil » ----------
-- Phases : anticipation -> explosion -> tenue (boucle) -> fin. tFin = instant (s) où la fin est demandée, nil = tenue.
local function phases(rec, t, tFin)
  local T = rec.temps
  local a = borne(t / T.anticipation)
  local e = borne((t - T.anticipation) / T.explosion)
  local debFin = tFin and math.max(tFin, T.anticipation + T.explosion) or nil
  local f = debFin and borne((t - debFin) / T.fin) or 0
  return a, e, f, debFin
end

function N.dureeTotale(rec, tFin)
  local T = rec.temps
  return math.max(tFin, T.anticipation + T.explosion) + T.fin
end

-- ---------- cratère v4 : sol fracturé (Voronoï), dalles qui jaillissent, cassures nettes ----------
-- Solide = { v = sommets locaux (autour du pivot), f = faces (sens direct, normale sortante), pivot = {x,y,z},
-- axe = axe de bascule unitaire, c = centre local, taille = rayon moyen, sorte = "plaque"|"dalle"|"caillou" }.
-- À l'instant t, chaque solide n'a que deux nombres : angle (rad, autour de axe) et dz (u) -> N.poser.

function N.cratere(rec, graine)
  local C = rec.cratere
  local r = N.alea(graine * 7 + 3)
  local G = { solides = {}, fissures = {} }
  local B = C.bord
  G.fond = Fo.contour(r, B.cotes, B.rayon[1], B.rayon[2])
  -- germes de Voronoï en anneaux
  local germes = {}
  for _, an in ipairs(C.anneaux) do
    local dec = r(0, 6.283)
    for k = 1, an[2] do
      local ang = dec + (k - 1) / an[2] * math.pi * 2 + r(-0.25, 0.25) / an[2] * 6
      local rr = an[1] > 0 and an[1] * r(0.85, 1.12) or 0
      germes[#germes + 1] = { math.cos(ang) * rr, math.sin(ang) * rr }
    end
  end
  -- plaques : le bord intérieur se lève (bourrelet), pivot sur le bord extérieur
  for _, pl in ipairs(Fo.plaques({ contour = G.fond, germes = germes, jeu = C.jeu })) do
    local cx, cy, ray = pl.cx, pl.cy, pl.rayon
    local d = math.sqrt(cx * cx + cy * cy)
    local ux, uy = 1, 0
    if d > 1e-3 then ux, uy = cx / d, cy / d end
    local pvx, pvy = cx + ux * ray * 0.9, cy + uy * ray * 0.9
    local forme = Fo.plaque(pl.poly, C.epaisseur, r(0.4, 1.6), pvx, pvy)
    local c, taille = Fo.orienter(forme.v, forme.f)
    local bord = borne((d - C.rInterieur) / (B.rayon[1] - C.rInterieur))
    local dedans = d < C.rInterieur
    G.solides[#G.solides + 1] = { sorte = "plaque", v = forme.v, f = forme.f, c = c, taille = taille,
      pivot = { pvx, pvy, 0 }, axe = { -uy, ux, 0 },             -- tangente : angle > 0 lève le bord intérieur
      bascule = dedans and math.rad(r(-3, 3)) or math.rad(r(C.bascule[1], C.bascule[2])) * (0.5 + 0.5 * bord),
      leve = dedans and r(-1, 0) or r(C.soulevement[1], C.soulevement[2]) * bord,
      retard = d / B.rayon[2] * C.propagation, profond = C.epaisseur + 3 }
  end
  -- dalles : pierres qui jaillissent du bord, penchées vers l'extérieur (angle > 0)
  local D = C.dalles
  local dec = r(0, 6.283)
  for i = 1, D.nombre do
    local ang = dec + (i - 1 + r(-0.3, 0.3)) / D.nombre * math.pi * 2
    local rr = r(D.rayon[1], D.rayon[2])
    local h = r(D.hauteur[1], D.hauteur[2])
    local forme = Fo.dalle(r, r(D.largeur[1], D.largeur[2]), h, D.pointe)
    local c, taille = Fo.orienter(forme.v, forme.f)
    local ux, uy = math.cos(ang), math.sin(ang)
    G.solides[#G.solides + 1] = { sorte = "dalle", v = forme.v, f = forme.f, c = c, taille = taille,
      pivot = { ux * rr, uy * rr, 0 }, axe = { -uy, ux, 0 },
      bascule = math.rad(r(D.bascule[1], D.bascule[2])), retard = r(D.retard[1], D.retard[2]), profond = h * 1.05 }
  end
  -- cailloux posés au pied des dalles
  local K = C.cailloux
  for i = 1, K.nombre do
    local ang = r(0, 6.283)
    local rr = r(D.rayon[1] - 10, B.rayon[2] + 10)
    local t = r(K.taille[1], K.taille[2])
    local F = Fo.roche(graine * 977 + i, r() < 0.5)
    local v = {}
    for q, p in ipairs(F.v) do v[q] = { p[1] * t, p[2] * t, p[3] * t * 0.7 } end
    local ux, uy = math.cos(ang), math.sin(ang)
    G.solides[#G.solides + 1] = { sorte = "caillou", v = v, f = F.f, c = { 0, 0, 0 }, taille = t,
      pivot = { ux * rr, uy * rr, t * 0.2 }, axe = { -uy, ux, 0 }, bascule = r(-0.6, 0.6),
      retard = r(0.05, 0.2), profond = t * 2 }
  end
  -- cassures hors du cratère : lignes brisées qui partent des sommets du bord, une branche chacune
  local Fi = C.fissures
  for i = 1, Fi.nombre do
    local s = G.fond[math.floor((i - 1) * #G.fond / Fi.nombre) + 1]
    local ang = math.atan2(s[2], s[1])
    local long = r(Fi.longueur[1], Fi.longueur[2])
    local pts, n = { { s[1] * 0.92, s[2] * 0.92 } }, 6
    local x, y = pts[1][1], pts[1][2]
    for _ = 1, n do
      local a2 = ang + r(-0.45, 0.45)
      x, y = x + math.cos(a2) * long / n, y + math.sin(a2) * long / n
      pts[#pts + 1] = { x, y }
    end
    G.fissures[#G.fissures + 1] = { pts = pts, largeur = Fi.largeur * r(0.7, 1.2) }
    local m = pts[math.floor(n / 2) + 1]
    local ab = ang + (r() < 0.5 and -1 or 1) * r(0.5, 0.9)
    local bp, bx, by = { { m[1], m[2] } }, m[1], m[2]
    for _ = 1, 3 do
      local a2 = ab + r(-0.4, 0.4)
      bx, by = bx + math.cos(a2) * long * 0.12, by + math.sin(a2) * long * 0.12
      bp[#bp + 1] = { bx, by }
    end
    G.fissures[#G.fissures + 1] = { pts = bp, largeur = Fi.largeur * 0.5 }
  end
  return G
end

-- easeOutBack : dépasse puis revient (jaillissement)
local function ressort(x) x = borne(x); local y = x - 1; return 1 + 2.70158 * y * y * y + 1.70158 * y * y end

-- (angle, dz) de chaque solide du cratère à l'instant t
function N.cratereEtat(rec, G, t, tE, debFin)
  local C, out = rec.cratere, {}
  local fin = debFin and entree(borne((t - debFin) / (rec.temps.fin * 0.8))) or 0
  for i, s in ipairs(G.solides) do
    local ang, dz = 0, 0
    if s.sorte == "dalle" then
      local m = (t - tE - s.retard) / C.dalles.montee
      local k = m <= 0 and 0 or ressort(m)
      ang = s.bascule * (0.6 + 0.4 * borne(m * 1.5))
      dz = -s.profond * (1 - k)
    elseif s.sorte == "plaque" then
      local m = (t - tE - s.retard) / C.montee
      local k = m <= 0 and 0 or ressort(m)
      ang, dz = s.bascule * k, s.leve * k
      if m <= 0 then dz = -s.profond end
    else
      local m = (t - tE - s.retard) / 0.15
      ang, dz = s.bascule, m <= 0 and -s.profond or 0
    end
    dz = dz - s.profond * fin
    out[i] = { ang, dz }
  end
  return out
end

-- sommets monde (relatifs à l'origine) d'un solide posé ; gonfle > 1 pour la coque de contour
function N.poser(s, ang, dz, gonfle)
  local P, a, c, pv = {}, s.axe, s.c, s.pivot
  for i, p in ipairs(s.v) do
    local x, y, z = p[1], p[2], p[3]
    if gonfle then x, y, z = c[1] + (x - c[1]) * gonfle, c[2] + (y - c[2]) * gonfle, c[3] + (z - c[3]) * gonfle end
    x, y, z = N.tourner(x, y, z, a[1], a[2], a[3], ang)
    P[i] = { x + pv[1], y + pv[2], z + pv[3] + dz }
  end
  return P
end

-- État complet à l'instant t. Rend nil quand le sort est fini.
function N.eveil(rec, t, tFin, graine)
  local a, e, f, debFin = phases(rec, t, tFin)
  if debFin and t >= debFin + rec.temps.fin then return nil end
  local T = rec.temps
  local tE = T.anticipation                          -- instant de l'explosion
  local vie = (1 - entree(f))
  local S = { t = t, a = a, e = e, f = f, phase = (t < tE and "anticipation") or (e < 1 and "explosion") or (f > 0 and "fin") or "tenue" }

  -- pilier : jaillit (ease-out + dépassement), pulse, s'érode par le haut à la fin
  local P = rec.pilier
  local depasse = 1 + 0.45 * math.sin(math.pi * e) * (1 - e * 0.3)
  S.pilier = {
    hauteur = P.hauteur * sortie(e) * (1 - sortie(f)),
    bas = P.hauteur * 0.12 * entree(f),
    rayon = depasse * (1 + 0.05 * math.sin(t * 9.0)) * (e > 0 and 1 or 0),
    alpha = (e > 0 and 1 or 0) * vie,
    defil = t,
  }
  -- contour du lanceur : monte avec l'anticipation
  S.contour = { alpha = sortie(a) * vie, gonfle = rec.contour.gonfle + 0.012 * math.sin(t * 11) }
  -- secousse : petite pendant l'anticipation, coup à l'explosion
  S.secousse = (t < tE and 1.5 * a or 0) + ((e > 0 and e < 1) and 6 or 0)

  -- onde au sol v4 : choc bref à bord net ; cassures et fond du cratère qui restent
  local O = rec.onde
  local u = borne((t - tE) / O.duree)
  S.onde = { rayon = O.rayonMax * sortie(u), alpha = (t >= tE and u < 1) and (1 - u * u) or 0 }
  S.fissures = { alpha = (t >= tE and 1 or 0) * vie, echelle = sortie(borne((t - tE) / rec.cratere.fissures.croissance)) }
  S.debFin = debFin

  -- rochers : enterrés, éjectés à l'explosion, flottent en tournant, retombent à la fin
  local R = rec.roches
  local r = N.alea(graine * 13 + 1)
  S.roches = {}
  for i = 1, R.nombre do
    local ang = (i - 1) / R.nombre * math.pi * 2 + r(-0.3, 0.3)
    local rayon = r(R.rayonMin, R.rayonMax)
    local taille = r(R.tailleMin, R.tailleMax)
    local haut = r(R.hauteurMin, R.hauteurMax)
    local ax, ay, az = normer(r(-1, 1), r(-1, 1), r(-1, 1))
    local tour = r(0.5, 1.5) * R.tour * (r() < 0.5 and -1 or 1)
    local retard = r(0, 0.25)
    local phi = r(0, 6.28)
    local m = borne((t - tE - retard) / R.montee)
    local z = -taille + (haut + taille) * sortie(m) + R.flotte * math.sin(t * 1.3 + phi) * borne(m * 2)
    local rr = rayon * (0.6 + 0.4 * sortie(m))
    local ech = taille
    if debFin then
      local zf0 = -taille + (haut + taille) * sortie(borne((debFin - tE - retard) / R.montee))
      local tau = math.max(0, t - debFin)
      local zc = zf0 - 0.5 * R.gravite * tau * tau
      if zc < -taille * 0.2 then zc = -taille * 0.2 end
      z = math.min(z, zc)
      ech = taille * (1 - entree(borne((f - 0.6) / 0.4)))
    end
    if t < tE + retard then ech = 0 end
    S.roches[i] = { x = math.cos(ang) * rr, y = math.sin(ang) * rr, z = z, ax = ax, ay = ay, az = az,
      angle = t * tour * math.pi * 2, echelle = ech, forme = i }
  end

  -- débris : convergent pendant l'anticipation, puis spirale montante (éclats rocheux + étincelles)
  local D = rec.debris
  local rd = N.alea(graine * 17 + 5)
  S.debris = {}
  for i = 1, D.nombre do
    local ang0 = rd(0, 6.283)
    local rad = rd(0.4, 1.0) * D.rayon
    local decal = rd(0, 1)
    local eclat = i <= math.floor(D.nombre * D.partEclats)
    local taille = rd(D.tailleMin, D.tailleMax) * (eclat and 1 or 0.8)
    local x, y, z, al
    if t < tE then
      local k = 1 - 0.7 * entree(a)
      x, y, z, al = math.cos(ang0) * rad * 1.6 * k, math.sin(ang0) * rad * 1.6 * k, 4 + 10 * decal, a
    else
      local age = ((t - tE) / D.vie + decal) % 1
      local an = ang0 + age * math.pi * 2 * D.tours
      local rr = rad * (0.35 + 0.65 * age)
      x, y, z = math.cos(an) * rr, math.sin(an) * rr, age * D.montee
      al = math.sin(math.pi * age) * vie
    end
    S.debris[i] = { x = x, y = y, z = z, taille = taille, alpha = al, eclat = eclat, forme = 100 + i, angle = t * 4 + i }
  end

  -- éclairs v3 (05/12/2026 ; v1 « cheap », v2 « pas propre ») : forme Lightning Beams (MIT), coups brefs, salve à l'explosion.
  -- Chaque trait : pts, l (largeur relative par point), alpha, u0 (décalage de texture).
  S.eclairs = N.eclairs(rec, t, tE, e, f, graine)
  return S
end

-- ---------- éclairs v3 : algorithme porté de Lightning Beams ----------
-- Port GLua de LightningBolt.lua (Lightning Beams, Copyright (c) 2020 Samy, licence MIT : outils/vfx/sources/lightning-beams-LICENSE.txt) :
-- points le long du trajet, chaque point écarté de la courbe par du bruit de Perlin en couches (angle de roulis, inclinaison,
-- rayon nul aux deux bouts « ExtrudeCenter »), épaisseur bruitée par point, impulsion d'opacité qui part de la source.

-- bruit de Perlin 3D (algorithme « improved noise » de Ken Perlin), permutation tirée une fois
local PERM = {}
do
  local r, p = N.alea(1337), {}
  for k = 0, 255 do p[k] = k end
  for k = 255, 1, -1 do local m = math.floor(r() * (k + 1)); p[k], p[m] = p[m], p[k] end
  for k = 0, 511 do PERM[k] = p[k % 256] end
end
local function fondu(t) return t * t * t * (t * (t * 6 - 15) + 10) end
local function lin(t, a, b) return a + t * (b - a) end
local function grad(h, x, y, z)
  h = h % 16
  local u = h < 8 and x or y
  local v = h < 4 and y or ((h == 12 or h == 14) and x or z)
  return ((h % 2) == 0 and u or -u) + ((math.floor(h / 2) % 2) == 0 and v or -v)
end
function N.bruit(x, y, z)          -- environ [-0,5 ; 0,5] comme math.noise de Roblox
  local X, Y, Z = math.floor(x) % 256, math.floor(y) % 256, math.floor(z) % 256
  x, y, z = x - math.floor(x), y - math.floor(y), z - math.floor(z)
  local u, v, w = fondu(x), fondu(y), fondu(z)
  local A, B = PERM[X] + Y, PERM[X + 1] + Y
  local AA, AB, BA, BB = PERM[A] + Z, PERM[A + 1] + Z, PERM[B] + Z, PERM[B + 1] + Z
  local n = lin(w, lin(v, lin(u, grad(PERM[AA], x, y, z), grad(PERM[BA], x - 1, y, z)),
                          lin(u, grad(PERM[AB], x, y - 1, z), grad(PERM[BB], x - 1, y - 1, z))),
                   lin(v, lin(u, grad(PERM[AA + 1], x, y, z - 1), grad(PERM[BA + 1], x - 1, y, z - 1)),
                          lin(u, grad(PERM[AB + 1], x, y - 1, z - 1), grad(PERM[BB + 1], x - 1, y - 1, z - 1))))
  n = n * 0.5
  if n < -0.5 then return -0.5 elseif n > 0.5 then return 0.5 end
  return n
end
local function entre(x, y, z, a, b) return a + (b - a) * (N.bruit(x, y, z) + 0.5) end
local function extrudeCentre(u) return math.exp(-5000 * (u - 0.5) ^ 10) end
local function impulsion(u, t, s, k, f, mn, mx)    -- DiscretePulse
  local o = k / (2 * f) - math.abs((u - t * s + 0.5 * k) / f)
  if o < mn then return mn elseif o > mx then return mx end
  return o
end

-- repère orthonormé autour de l'axe d (comme CFrame.new(b0, b1))
local function repere(dx, dy, dz)
  local fx, fy, fz = normer(dx, dy, dz)
  local ax, ay, az = 0, 0, 1
  if math.abs(fz) > 0.95 then ax, ay, az = 1, 0, 0 end
  local rx, ry, rz = normer(fy * az - fz * ay, fz * ax - fx * az, fx * ay - fy * ax)
  local ux, uy, uz = ry * fz - rz * fy, rz * fx - rx * fz, rx * fy - ry * fx
  return fx, fy, fz, rx, ry, rz, ux, uy, uz
end

-- un trait Lightning Beams entre a et b ; age = temps depuis la frappe ; rn = graine du trait
local function foudre(E, a, b, n, age, rn, rayonMax)
  local pts, l = { { a[1], a[2], a[3] } }, { 0 }
  local spd, freq = E.vitesseAnim, E.frequence
  local pb = { a[1], a[2], a[3] }
  local sOp = 1 / E.arrivee
  for i = 1, n do
    local u = i / n
    local in1 = (spd * -age) + freq * 10 * u - 0.2 + rn * 4
    local in2 = 5 * ((spd * 0.01 * -age) / 10 + freq * u) + rn * 4
    local roulis = entre(5 * in1, 1.5, in2, 0, 0.1 * 2 * math.pi) + entre(0.5 * in1, 1.5, 0.1 * in2, 0, 0.9 * 2 * math.pi)
    local rayon = entre(3.4, in2, in1, 0, rayonMax) * extrudeCentre(u)
    local epais = entre(2.3, in2, in1, E.epaisseurMin, 1)
    local cb = { a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u }
    local q
    if i < n then
      local fx, fy, fz, rx, ry, rz, ux, uy, uz = repere(cb[1] - pb[1], cb[2] - pb[2], cb[3] - pb[3])
      local incl = math.acos(math.min(1, math.max(-1, entre(in2, in1, 2.7, 0, 1))))
      local cr, sr, ci, si = math.cos(roulis), math.sin(roulis), math.cos(incl), math.sin(incl)
      -- avant incliné de « incl » dans la direction de roulis
      local ox, oy, oz = rx * cr + ux * sr, ry * cr + uy * sr, rz * cr + uz * sr
      local dx, dy, dz = fx * ci + ox * si, fy * ci + oy * si, fz * ci + oz * si
      q = { pb[1] + dx * rayon, pb[2] + dy * rayon, pb[3] + dz * rayon }
    else
      q = cb
    end
    local op = impulsion(u, age, sOp, 1e6, E.fondu, 0, 1)
    pts[#pts + 1] = q
    l[#l + 1] = epais * op
    pb = cb
  end
  l[1] = l[2]
  return pts, l
end

-- un coup : trait principal + branches ; flash au premier instant ; fondu sec en fin de vie
local function coup(E, re, a, b, age, vie, liste)
  local al = age < vie * 0.7 and 1 or 1 - (age - vie * 0.7) / (vie * 0.3)
  local flash = age < 0.035 and E.eclat or 1
  local dx, dy, dz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
  local lg = math.sqrt(dx * dx + dy * dy + dz * dz)
  local pts, l = foudre(E, a, b, E.points, age, re(0, 50), lg * E.amplitude)
  for k = 1, #l do l[k] = l[k] * flash end
  liste[#liste + 1] = { pts = pts, l = l, alpha = al, rang = 0, u0 = re() }
  for _ = 1, E.branches do
    local i0 = math.floor(#pts * re(0.2, 0.6)) + 1
    local p = pts[i0]
    local bl = lg * re(E.longueurBranche[1], E.longueurBranche[2])
    local ux, uy, uz = normer(dx + re(-1, 1) * lg, dy + re(-1, 1) * lg, dz + re(-0.6, 0.6) * lg)
    local q = { p[1] + ux * bl, p[2] + uy * bl, p[3] + uz * bl }
    local bp, bw = foudre(E, p, q, math.floor(E.points / 2), age - 0.012, re(0, 50), bl * E.amplitude)
    for k = 1, #bw do bw[k] = bw[k] * l[i0] * E.largeurBranche end
    liste[#liste + 1] = { pts = bp, l = bw, alpha = al, rang = 1, u0 = re() }
  end
end

function N.eclairs(rec, t, tE, e, f, graine)
  local E, liste = rec.eclairs, {}
  if t < tE or f >= 0.7 then return liste end
  -- éclairs verticaux le long du pilier (captures EVO V2) : départ près du sol, arrivée haut au-dessus du lanceur
  local function vertical(re, age, vie)
    local ang = re(0, 6.283)
    local r0, r1 = re(E.pied[1], E.pied[2]), re(E.ecart[1], E.ecart[2])
    local ang1 = ang + re(-0.35, 0.35)
    coup(E, re, { math.cos(ang) * r0, math.sin(ang) * r0, re(0, 25) },
      { math.cos(ang1) * r1, math.sin(ang1) * r1, re(E.tete[1], E.tete[2]) }, age, vie, liste)
  end
  local Sv = E.salve
  if t - tE < Sv.vie then
    local re = N.alea(graine * 53 + 7)
    for _ = 1, Sv.nombre do vertical(re, t - tE, Sv.vie) end
  end
  -- coups isolés : chaque canal frappe une fois par cycle, à un instant tiré, puis se tait
  for c = 1, E.canaux do
    local dec = (c - 1) / E.canaux * E.cycle
    local tt = t - tE - Sv.vie - dec
    if tt >= 0 then
      local k = math.floor(tt / E.cycle)
      local re = N.alea(graine * 31 + c * 1009 + k * 7)
      local age = tt - k * E.cycle - re(0, E.cycle - E.vie)
      if age >= 0 and age < E.vie then vertical(re, age, E.vie) end
    end
  end
  return liste
end

return N
