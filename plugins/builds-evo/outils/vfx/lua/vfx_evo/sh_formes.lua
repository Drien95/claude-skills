-- vfx_evo : GÉNÉRATEUR DE FORMES (pur : math et tables, aucune fonction GMod).
-- Réutilisable par tout sort ou build : le jeu (include), l'aperçu et la CLI (vfx.py formes, MCP vfx_formes) lisent ce fichier.
-- Une forme = { v = {{x,y,z}...}, f = {{i,j,k}...} } : faces en sens direct, normale sortante (z en haut, unités Source).
-- Formes : roche (rocher manga, validé 05/12/2026), prisme, plaques (sol fracturé, Voronoï), dalle (pierre qui jaillit),
-- anneauPics (anneau à pics), lame (lame qui sort du sol). Toutes déterministes par graine.
local F = {}

-- Hasard déterministe (Park-Miller), identique à N.alea du noyau.
function F.alea(graine)
  local s = (math.floor(graine) % 2147483646) + 1
  return function(a, b)
    s = (s * 16807) % 2147483647
    local r = (s - 1) / 2147483646
    if a then return a + (b - a) * r end
    return r
  end
end

local function normer(x, y, z)
  local l = math.sqrt(x * x + y * y + z * z)
  if l < 1e-9 then return 0, 0, 1 end
  return x / l, y / l, z / l
end

local PHI = (1 + math.sqrt(5)) / 2
local ICO_V = { {-1, PHI, 0}, {1, PHI, 0}, {-1, -PHI, 0}, {1, -PHI, 0}, {0, -1, PHI}, {0, 1, PHI},
  {0, -1, -PHI}, {0, 1, -PHI}, {PHI, 0, -1}, {PHI, 0, 1}, {-PHI, 0, -1}, {-PHI, 0, 1} }
local ICO_F = { {1, 12, 6}, {1, 6, 2}, {1, 2, 8}, {1, 8, 11}, {1, 11, 12}, {2, 6, 10}, {6, 12, 5}, {12, 11, 3}, {11, 8, 7},
  {8, 2, 9}, {4, 10, 5}, {4, 5, 3}, {4, 3, 7}, {4, 7, 9}, {4, 9, 10}, {5, 10, 6}, {3, 5, 12}, {7, 3, 11}, {9, 7, 8}, {10, 9, 2} }
local OCT_V = { {1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1} }
local OCT_F = { {1, 3, 5}, {3, 2, 5}, {2, 4, 5}, {4, 1, 5}, {3, 1, 6}, {2, 3, 6}, {4, 2, 6}, {1, 4, 6} }

-- Rocher manga facetté : icosaèdre (20 faces) ou octaèdre (8, éclat) aux sommets bousculés, aplati.
-- Rend { v = {{x,y,z}...} rayon ~1, f = {{i,j,k}...} (sens direct, normale sortante) }.
function F.roche(graine, eclat)
  local r = F.alea(graine)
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

-- coupe d'un polygone convexe (liste {x,y}) par le demi-plan des points plus proches de p que de q (Sutherland-Hodgman)
function F.couperMediatrice(poly, px, py, qx, qy)
  local mx, my, nx, ny = (px + qx) / 2, (py + qy) / 2, qx - px, qy - py
  local function d(v) return (v[1] - mx) * nx + (v[2] - my) * ny end   -- < 0 : côté de p
  local out, n = {}, #poly
  for i = 1, n do
    local A, B = poly[i], poly[i % n + 1]
    local da, db = d(A), d(B)
    if da <= 0 then out[#out + 1] = A end
    if (da < 0 and db > 0) or (da > 0 and db < 0) then
      local k = da / (da - db)
      out[#out + 1] = { A[1] + (B[1] - A[1]) * k, A[2] + (B[2] - A[2]) * k }
    end
  end
  return out
end

-- oriente chaque face vers l'extérieur (solide convexe ou presque : normale opposée au centre)
function F.orienter(v, f)
  local cx, cy, cz = 0, 0, 0
  for _, p in ipairs(v) do cx, cy, cz = cx + p[1], cy + p[2], cz + p[3] end
  cx, cy, cz = cx / #v, cy / #v, cz / #v
  for i, t in ipairs(f) do
    local a, b, c = v[t[1]], v[t[2]], v[t[3]]
    local ux, uy, uz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
    local wx, wy, wz = c[1] - a[1], c[2] - a[2], c[3] - a[3]
    local nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
    local gx, gy, gz = (a[1] + b[1] + c[1]) / 3 - cx, (a[2] + b[2] + c[2]) / 3 - cy, (a[3] + b[3] + c[3]) / 3 - cz
    if nx * gx + ny * gy + nz * gz < 0 then f[i] = { t[1], t[3], t[2] } end
  end
  local taille = 0
  for _, p in ipairs(v) do taille = taille + math.sqrt((p[1] - cx) ^ 2 + (p[2] - cy) ^ 2 + (p[3] - cz) ^ 2) end
  return { cx, cy, cz }, taille / #v
end

-- prisme : section bas (z = zb) et section haut (z par sommet), polygones convexes de même nombre de sommets
function F.prisme(bas, haut)
  local v, f, n = {}, {}, #bas
  for i = 1, n do v[i] = bas[i]; v[n + i] = haut[i] end
  for i = 2, n - 1 do f[#f + 1] = { 1, i, i + 1 }; f[#f + 1] = { n + 1, n + i, n + i + 1 } end
  for i = 1, n do
    local j = i % n + 1
    f[#f + 1] = { i, j, n + j }; f[#f + 1] = { i, n + j, n + i }
  end
  return v, f
end


-- Sol fracturé : cellules de Voronoï des germes, coupées dans un contour convexe, rétrécies de « jeu » (la fente).
-- p = { contour = {{x,y}...} convexe, germes = {{x,y}...}, jeu = u } -> liste { poly = {{x,y}...}, cx, cy, rayon }
function F.plaques(p)
  local out = {}
  for i, g in ipairs(p.germes) do
    local poly = p.contour
    for j, h in ipairs(p.germes) do
      if j ~= i and #poly >= 3 then poly = F.couperMediatrice(poly, g[1], g[2], h[1], h[2]) end
    end
    if #poly >= 3 then
      local cx, cy = 0, 0
      for _, q in ipairs(poly) do cx, cy = cx + q[1], cy + q[2] end
      cx, cy = cx / #poly, cy / #poly
      local ray = 0
      for _, q in ipairs(poly) do ray = ray + math.sqrt((q[1] - cx) ^ 2 + (q[2] - cy) ^ 2) end
      ray = ray / #poly
      if ray > (p.jeu or 0) * 2.5 then
        local k = 1 - (p.jeu or 0) / ray
        local res = {}
        for q, v in ipairs(poly) do res[q] = { cx + (v[1] - cx) * k, cy + (v[2] - cy) * k } end
        out[#out + 1] = { poly = res, cx = cx, cy = cy, rayon = ray }
      end
    end
  end
  return out
end

-- Contour convexe irrégulier (cratère, cercle au sol) : n côtés, rayon tiré dans [rmin, rmax].
function F.contour(r, n, rmin, rmax)
  local c = {}
  for i = 1, n do
    local ang = (i - 1 + r(-0.3, 0.3)) / n * math.pi * 2
    local R = r(rmin, rmax)
    c[i] = { math.cos(ang) * R, math.sin(ang) * R }
  end
  return c
end

-- Plaque épaisse (prisme) d'un polygone de sol : dessous à -ep, dessus à +haut. Rend v, f orientées.
function F.plaque(poly, ep, haut, ox, oy)
  local bas, hh = {}, {}
  for q, p in ipairs(poly) do bas[q] = { p[1] - (ox or 0), p[2] - (oy or 0), -ep }; hh[q] = { p[1] - (ox or 0), p[2] - (oy or 0), haut } end
  local v, f = F.prisme(bas, hh)
  F.orienter(v, f)
  return { v = v, f = f }
end

-- Dalle : prisme effilé (pointe = {min,max} du rapport haut/bas : 0,3 aiguille, 0,8 bloc) à 4 ou 5 côtés, base enterrée, sommet taillé en biais (facettes). Base au pied (z = 0).
function F.dalle(r, largeur, hauteur, pointe)
  local ns = r() < 0.5 and 4 or 5
  local bas, haut = {}, {}
  local rot, aplat = r(0, 6.283), r(0.55, 0.85)
  local pt = r(pointe and pointe[1] or 0.25, pointe and pointe[2] or 0.55)
  for q = 1, ns do
    local a = rot + (q - 1 + r(-0.18, 0.18)) / ns * math.pi * 2
    local rq = largeur * r(0.8, 1.15)
    local x, y = math.cos(a) * rq, math.sin(a) * rq * aplat
    bas[q] = { x, y, -hauteur * 0.25 }
    haut[q] = { x * pt, y * pt, hauteur * r(0.72, 1.0) }
  end
  local v, f = F.prisme(bas, haut)
  F.orienter(v, f)
  return { v = v, f = f }
end

-- Anneau à pics : n pics (pyramides à 4 faces) posés sur un anneau horizontal de rayon R, pointe vers l'extérieur.
function F.anneauPics(n, R, longueur, epaisseur)
  local v, f = {}, {}
  for i = 1, n do
    local a = (i - 1) / n * math.pi * 2
    local da = math.pi / n * 0.8
    local b = #v
    local function p(ang, rr, z) v[#v + 1] = { math.cos(ang) * rr, math.sin(ang) * rr, z } end
    p(a - da, R, 0); p(a, R, epaisseur); p(a + da, R, 0); p(a, R, -epaisseur); p(a, R + longueur, 0)
    local tris = { { 1, 2, 5 }, { 2, 3, 5 }, { 3, 4, 5 }, { 4, 1, 5 }, { 1, 4, 3 }, { 1, 3, 2 } }
    local sous = { v = { v[b + 1], v[b + 2], v[b + 3], v[b + 4], v[b + 5] }, f = {} }
    for k, t in ipairs(tris) do sous.f[k] = { t[1], t[2], t[3] } end
    F.orienter(sous.v, sous.f)
    for _, t in ipairs(sous.f) do f[#f + 1] = { b + t[1], b + t[2], b + t[3] } end
  end
  return { v = v, f = f }
end

-- Lame qui sort du sol : losange effilé, base enterrée, courbée vers l'extérieur (x).
function F.lame(hauteur, largeur, epaisseur, courbe, tranches)
  tranches = tranches or 5
  local v, f = {}, {}
  for k = 0, tranches do
    local u = k / tranches
    local w = largeur * (1 - u) ^ 0.8
    local x = courbe * u * u
    local z = -hauteur * 0.2 + hauteur * 1.2 * u
    v[#v + 1] = { x - w * 0.15, -w, z }; v[#v + 1] = { x + epaisseur * (1 - u), 0, z }
    v[#v + 1] = { x - w * 0.15, w, z }; v[#v + 1] = { x - epaisseur * (1 - u), 0, z }
  end
  for k = 0, tranches - 1 do
    local a, b = k * 4, (k + 1) * 4
    for j = 1, 4 do
      local j2 = j % 4 + 1
      f[#f + 1] = { a + j, a + j2, b + j2 }; f[#f + 1] = { a + j, b + j2, b + j }
    end
  end
  f[#f + 1] = { 1, 3, 2 }; f[#f + 1] = { 1, 4, 3 }
  -- orientation par face : normale opposée à l'axe central de la tranche
  for i, t in ipairs(f) do
    local A, B, C = v[t[1]], v[t[2]], v[t[3]]
    local ux, uy, uz = B[1] - A[1], B[2] - A[2], B[3] - A[3]
    local wx, wy, wz = C[1] - A[1], C[2] - A[2], C[3] - A[3]
    local nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
    local mz = (A[3] + B[3] + C[3]) / 3
    local uu = (mz + hauteur * 0.2) / (hauteur * 1.2)
    local gx, gy = (A[1] + B[1] + C[1]) / 3 - courbe * uu * uu, (A[2] + B[2] + C[2]) / 3
    local gz = (i > #f - 2) and -1 or 0
    if nx * gx + ny * gy + nz * gz < 0 then f[i] = { t[1], t[3], t[2] } end
  end
  return { v = v, f = f }
end

-- Bilan d'une forme (pour le contrôle), valable aussi pour plusieurs pièces et les formes creuses :
-- arêtes_incoherentes = arêtes orientées vues deux fois dans le même sens (faces voisines de sens contraires),
-- volume = volume signé (> 0 : normales sortantes). Une forme saine : 0 arête incohérente, volume > 0.
function F.bilan(forme)
  local vu, incoh, vol = {}, 0, 0
  for _, t in ipairs(forme.f) do
    for k = 1, 3 do
      local i, j = t[k], t[k % 3 + 1]
      local cle = i .. ">" .. j
      if vu[cle] then incoh = incoh + 1 end
      vu[cle] = true
    end
    local a, b, c = forme.v[t[1]], forme.v[t[2]], forme.v[t[3]]
    vol = vol + (a[1] * (b[2] * c[3] - b[3] * c[2]) - a[2] * (b[1] * c[3] - b[3] * c[1]) + a[3] * (b[1] * c[2] - b[2] * c[1])) / 6
  end
  return { sommets = #forme.v, triangles = #forme.f, aretes_incoherentes = incoh, volume = vol,
    mal_orientees = (incoh > 0 or vol <= 0) and 1 or 0 }
end

return F
