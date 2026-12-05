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

-- ---------- formes ----------
local PHI = (1 + math.sqrt(5)) / 2
local ICO_V = { {-1, PHI, 0}, {1, PHI, 0}, {-1, -PHI, 0}, {1, -PHI, 0}, {0, -1, PHI}, {0, 1, PHI},
  {0, -1, -PHI}, {0, 1, -PHI}, {PHI, 0, -1}, {PHI, 0, 1}, {-PHI, 0, -1}, {-PHI, 0, 1} }
local ICO_F = { {1, 12, 6}, {1, 6, 2}, {1, 2, 8}, {1, 8, 11}, {1, 11, 12}, {2, 6, 10}, {6, 12, 5}, {12, 11, 3}, {11, 8, 7},
  {8, 2, 9}, {4, 10, 5}, {4, 5, 3}, {4, 3, 7}, {4, 7, 9}, {4, 9, 10}, {5, 10, 6}, {3, 5, 12}, {7, 3, 11}, {9, 7, 8}, {10, 9, 2} }
local OCT_V = { {1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1} }
local OCT_F = { {1, 3, 5}, {3, 2, 5}, {2, 4, 5}, {4, 1, 5}, {3, 1, 6}, {2, 3, 6}, {4, 2, 6}, {1, 4, 6} }

-- Rocher manga facetté : icosaèdre (20 faces) ou octaèdre (8, éclat) aux sommets bousculés, aplati.
-- Rend { v = {{x,y,z}...} rayon ~1, f = {{i,j,k}...} (sens direct, normale sortante) }.
function N.roche(graine, eclat)
  local r = N.alea(graine)
  local V, F = ICO_V, ICO_F
  if eclat then V, F = OCT_V, OCT_F end
  local sx, sy, sz = 1, r(0.7, 1.0), r(0.55, 0.85)
  local v = {}
  for i, p in ipairs(V) do
    local x, y, z = normer(p[1], p[2], p[3])
    local k = r(0.72, 1.12)
    v[i] = { x * k * sx, y * k * sy, z * k * sz }
  end
  local f = {}
  for i, t in ipairs(F) do
    -- normale sortante : si elle pointe vers le centre, on inverse l'ordre
    local a, b, c = v[t[1]], v[t[2]], v[t[3]]
    local ux, uy, uz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
    local wx, wy, wz = c[1] - a[1], c[2] - a[2], c[3] - a[3]
    local nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
    if nx * (a[1] + b[1] + c[1]) + ny * (a[2] + b[2] + c[2]) + nz * (a[3] + b[3] + c[3]) < 0 then
      f[i] = { t[1], t[3], t[2] }
    else
      f[i] = { t[1], t[2], t[3] }
    end
  end
  return { v = v, f = f }
end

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
    r, g, b = r * 0.4 + couleur[1] * 0.6, g * 0.4 + couleur[2] * 0.6, b * 0.4 + couleur[3] * 0.6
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

-- Fissures du sol : lignes brisées radiales, fixes pour un lancer (graine).
function N.fissures(rec, graine)
  local o = rec.onde
  local r = N.alea(graine * 7 + 3)
  local liste = {}
  for i = 1, o.fissures do
    local ang = (i - 1) / o.fissures * math.pi * 2 + r(-0.25, 0.25)
    local long = r(0.45, 1.0) * o.longueurFissure
    local pts = { { math.cos(ang) * 14, math.sin(ang) * 14 } }
    local n = 5
    for k = 1, n do
      local d = 14 + long * k / n
      local a2 = ang + r(-0.22, 0.22)
      pts[#pts + 1] = { math.cos(a2) * d, math.sin(a2) * d }
    end
    liste[i] = { pts = pts, largeur = r(2.5, 6) }
  end
  return liste
end

-- État complet à l'instant t. Rend nil quand le sort est fini.
function N.eveil(rec, t, tFin, graine)
  local a, e, f, debFin = phases(rec, t, tFin)
  if debFin and t >= debFin + rec.temps.fin then return nil end
  local T = rec.temps
  local tE = T.anticipation                          -- instant de l'explosion
  local vie = (1 - entree(f))
  local S = { a = a, e = e, f = f, phase = (t < tE and "anticipation") or (e < 1 and "explosion") or (f > 0 and "fin") or "tenue" }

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

  -- onde au sol : anneau qui part à l'explosion ; fissures qui restent
  local O = rec.onde
  local u = borne((t - tE) / O.duree)
  S.onde = { rayon = O.rayonMax * sortie(u), alpha = (t >= tE and u < 1) and (1 - u) or 0 }
  S.fissures = { alpha = (t >= tE and 1 or 0) * vie, echelle = sortie(borne((t - tE) / 0.25)) }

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

  -- éclairs : régénérés toutes les « periode » s ; plus nombreux à l'explosion
  local E = rec.eclairs
  S.eclairs = {}
  if t >= tE and f < 0.7 then
    local k = math.floor(t / E.periode)
    local re = N.alea(graine * 31 + k)
    local nb = (e < 1) and E.nombre + 2 or E.nombre
    for b = 1, nb do
      local ang = re(0, 6.283)
      local x0, y0, z0 = math.cos(ang) * 8, math.sin(ang) * 8, re(15, 60)
      local d = re(0.5, 1.0) * E.rayon
      local x1, y1, z1 = math.cos(ang + re(-0.6, 0.6)) * d, math.sin(ang + re(-0.6, 0.6)) * d, z0 + re(0.2, 1.0) * E.hauteur
      local pts = {}
      local lg = math.sqrt((x1 - x0) ^ 2 + (y1 - y0) ^ 2 + (z1 - z0) ^ 2)
      for s = 0, E.segments do
        local u2 = s / E.segments
        local amp = (s == 0 or s == E.segments) and 0 or lg * 0.14
        pts[#pts + 1] = { x0 + (x1 - x0) * u2 + re(-amp, amp), y0 + (y1 - y0) * u2 + re(-amp, amp), z0 + (z1 - z0) * u2 + re(-amp, amp) }
      end
      S.eclairs[b] = { pts = pts, alpha = (re() < 0.25) and 0.5 or 1 }
    end
  end
  return S
end

return N
