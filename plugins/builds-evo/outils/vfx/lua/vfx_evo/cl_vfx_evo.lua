-- vfx_evo : rendu client des sorts façon anime (tout en Lua, aucun fichier pour les joueurs).
-- Le calcul (positions, phases, peinture) est dans sh_noyau.lua ; ici on ne fait que dessiner, par lots :
-- un lot = un mesh.Begin = un appel de dessin. Hooks branchés seulement quand un sort est actif.
-- Commandes client : vfx_stop_local (arrêt d'urgence chez soi), vfx_evo_mesure [s] (ms et dessins par image),
-- vfx_evo_etat. ConVar client : vfx_evo_actif 0 (ne rien dessiner), vfx_evo_sens 1 (inverse l'ordre des faces si les
-- rochers sortent noirs ou à l'envers au banc).
local N = include("vfx_evo/sh_noyau.lua")
local RECETTES = { eveil = include("vfx_evo/sh_recette_eveil.lua") }
local TEX_ECLAIR = include("vfx_evo/sh_tex_eclair.lua")   -- Kenney Particle Pack, CC0
local NOM = "vfx_evo"

local cvActif = CreateClientConVar("vfx_evo_actif", "1", true, false, "0 = ne dessine aucun effet vfx_evo")
local cvSens = CreateClientConVar("vfx_evo_sens", "0", true, false, "1 = inverse l'ordre des faces des rochers")

-- Matériaux : un nom par version (GMod garde un matériau par nom jusqu'au redémarrage).
local MAT_ADD = CreateMaterial("vfx_evo_add_v1", "UnlitGeneric", { ["$basetexture"] = "vgui/white", ["$additive"] = "1", ["$vertexcolor"] = "1", ["$vertexalpha"] = "1", ["$nocull"] = "1" })
local MAT_TRANS = CreateMaterial("vfx_evo_trans_v1", "UnlitGeneric", { ["$basetexture"] = "vgui/white", ["$translucent"] = "1", ["$vertexcolor"] = "1", ["$vertexalpha"] = "1" })
local MAT_OPAQUE = CreateMaterial("vfx_evo_opaque_v1", "UnlitGeneric", { ["$basetexture"] = "vgui/white", ["$vertexcolor"] = "1" })
local MAT_ECLAIR = CreateMaterial("vfx_evo_eclair_v2", "UnlitGeneric", { ["$basetexture"] = "vgui/white", ["$translucent"] = "1", ["$vertexcolor"] = "1", ["$vertexalpha"] = "1", ["$nocull"] = "1" })
local MAT_CONTOUR = CreateMaterial("vfx_evo_contour_v1", "UnlitGeneric", { ["$basetexture"] = "vgui/white", ["$additive"] = "1", ["$model"] = "1" })

local actifs = {}          -- id -> instance
local branche = false
local textures = {}        -- nom -> matériau (pilier par couleur, lueur)
local stats = { dessins = 0, image = -1, ms = 0 }
local mesure = nil

-- ---------- textures peintes en cible de rendu (noms fixes) ----------
local function peindre(rt, tris)
  render.PushRenderTarget(rt)
  render.OverrideAlphaWriteEnable(true, true)
  render.Clear(0, 0, 0, 255, true, true)
  cam.Start2D()
  draw.NoTexture()
  local poly = { { x = 0, y = 0 }, { x = 0, y = 0 }, { x = 0, y = 0 } }
  for _, t in ipairs(tris) do
    local x1, y1, x2, y2, x3, y3 = t[1], t[2], t[3], t[4], t[5], t[6]
    -- surface.DrawPoly ne dessine que le sens horaire (écran, y vers le bas)
    if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) < 0 then x2, y2, x3, y3 = x3, y3, x2, y2 end
    poly[1].x, poly[1].y, poly[2].x, poly[2].y, poly[3].x, poly[3].y = x1, y1, x2, y2, x3, y3
    surface.SetDrawColor(t[7], t[8], t[9], t[10])
    surface.DrawPoly(poly)
  end
  cam.End2D()
  render.OverrideAlphaWriteEnable(false, false)
  render.PopRenderTarget()
end

local function materiauPeint(nom, L, H, tris)
  local rt = GetRenderTargetEx(nom, L, H, RT_SIZE_LITERAL, MATERIAL_RT_DEPTH_NONE, 0, 0, IMAGE_FORMAT_RGBA8888)
  peindre(rt, tris)
  local m = textures[nom]
  if not m then
    m = CreateMaterial(nom .. "_mat", "UnlitGeneric", { ["$basetexture"] = rt:GetName(), ["$additive"] = "1", ["$vertexcolor"] = "1", ["$vertexalpha"] = "1", ["$nocull"] = "1" })
    textures[nom] = m
  end
  m:SetTexture("$basetexture", rt)
  return m
end

-- textures d'éclair Kenney (CC0) : pixels repeints une fois par sort dans des cibles de rendu à noms fixes
local function materiauPixels(nom, t, travers)
  local rt = GetRenderTargetEx(nom, travers and 8 or t.L, travers and t.L or t.H, RT_SIZE_LITERAL, MATERIAL_RT_DEPTH_NONE, 0, 0, IMAGE_FORMAT_RGBA8888)
  local px = N.pixels(t)
  render.PushRenderTarget(rt)
  render.OverrideAlphaWriteEnable(true, true)
  render.Clear(0, 0, 0, 255, true, true)
  cam.Start2D()
  draw.NoTexture()
  for y = 0, t.H - 1 do
    for x = 0, t.L - 1 do
      local g = px[y * t.L + x + 1]
      if g > 0 then
        surface.SetDrawColor(g, g, g, 255)
        if travers then surface.DrawRect(0, x, 8, 1) else surface.DrawRect(x, y, 1, 1) end   -- profil : u le long, v en travers
      end
    end
  end
  cam.End2D()
  render.OverrideAlphaWriteEnable(false, false)
  render.PopRenderTarget()
  local m = textures[nom]
  if not m then
    m = CreateMaterial(nom .. "_mat", "UnlitGeneric", { ["$basetexture"] = rt:GetName(), ["$additive"] = "1", ["$vertexcolor"] = "1", ["$vertexalpha"] = "1", ["$nocull"] = "1" })
    textures[nom] = m
  end
  m:SetTexture("$basetexture", rt)
  return m
end

-- peint à chaque nouveau sort (une cible de rendu peut se vider : alt-tab, changement de résolution)
local function preparerTextures(I)
  local tex, c = I.rec.texture, I.couleur
  local nom = string.format("vfx_evo_pilier_%02x%02x%02x_v%d", c[1], c[2], c[3], I.rec.version)
  I.matPilier = materiauPeint(nom, tex.largeur, tex.hauteur, N.peindrePilier(tex, c))
  I.matLueur = materiauPeint("vfx_evo_lueur_v1", 64, 64, N.peindreLueur(64))
  I.matEclairBande = materiauPixels("vfx_evo_eclair_bande_v3", TEX_ECLAIR.bande, false)
  I.matEclairLueur = materiauPixels("vfx_evo_eclair_lueur_v3", TEX_ECLAIR.lueur, true)
end

-- ---------- lots de sommets (un lot = un dessin) ----------
local buf, nb = {}, 0
local V = Vector(0, 0, 0)
local function vider() nb = 0 end
local function sommet(x, y, z, u, v, r, g, b, a)
  local k = nb * 9
  nb = nb + 1
  buf[k + 1], buf[k + 2], buf[k + 3], buf[k + 4], buf[k + 5] = x, y, z, u, v
  buf[k + 6] = math.Clamp(math.floor(r), 0, 255)
  buf[k + 7] = math.Clamp(math.floor(g), 0, 255)
  buf[k + 8] = math.Clamp(math.floor(b), 0, 255)
  buf[k + 9] = math.Clamp(math.floor(a), 0, 255)
end
local function emettre(mat, quads)
  local par = quads and 4 or 3
  local n = math.floor(nb / par)
  if n < 1 then nb = 0 return end
  render.SetMaterial(mat)
  mesh.Begin(quads and MATERIAL_QUADS or MATERIAL_TRIANGLES, n)
  for i = 0, n * par - 1 do
    local k = i * 9
    V:SetUnpacked(buf[k + 1], buf[k + 2], buf[k + 3])
    mesh.Position(V)
    mesh.TexCoord(0, buf[k + 4], buf[k + 5])
    mesh.Color(buf[k + 6], buf[k + 7], buf[k + 8], buf[k + 9])
    mesh.AdvanceVertex()
  end
  mesh.End()
  nb = 0
  stats.dessins = stats.dessins + 1
end

-- quad face caméra
local function panneau(x, y, z, t, dr, du, r, g, b, a)
  local rx, ry, rz = dr.x * t, dr.y * t, dr.z * t
  local ux, uy, uz = du.x * t, du.y * t, du.z * t
  sommet(x - rx + ux, y - ry + uy, z - rz + uz, 0, 0, r, g, b, a)
  sommet(x + rx + ux, y + ry + uy, z + rz + uz, 1, 0, r, g, b, a)
  sommet(x + rx - ux, y + ry - uy, z + rz - uz, 1, 1, r, g, b, a)
  sommet(x - rx - ux, y - ry - uy, z - rz - uz, 0, 1, r, g, b, a)
end

-- ---------- pièces du sort ----------
local ANNEAUX = { { 0, 0.55 }, { 0.12, 1 }, { 0.72, 0.85 }, { 1, 0 } }   -- (fraction de hauteur, intensité) : fondu en haut

local function cylindre(ox, oy, oz, rayon, evase, H, bas, segs, repet, k, defil, coul)
  for s = 0, segs - 1 do
    local a1, a2 = s / segs * math.pi * 2, (s + 1) / segs * math.pi * 2
    local c1, s1, c2, s2 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2)
    local u1, u2 = s / segs * repet, (s + 1) / segs * repet
    for j = 1, #ANNEAUX - 1 do
      local f1, f2 = ANNEAUX[j][1], ANNEAUX[j + 1][1]
      local i1, i2 = ANNEAUX[j][2], ANNEAUX[j + 1][2]
      local z1, z2 = oz + bas + (H - bas) * f1, oz + bas + (H - bas) * f2
      local r1, r2 = rayon * (1 + (evase - 1) * f1), rayon * (1 + (evase - 1) * f2)
      local v1, v2 = (1 - f1) * k + defil, (1 - f2) * k + defil
      coul(i1) sommet(ox + c1 * r1, oy + s1 * r1, z1, u1, v1, coul.r, coul.g, coul.b, coul.a)
      sommet(ox + c2 * r1, oy + s2 * r1, z1, u2, v1, coul.r, coul.g, coul.b, coul.a)
      coul(i2) sommet(ox + c2 * r2, oy + s2 * r2, z2, u2, v2, coul.r, coul.g, coul.b, coul.a)
      sommet(ox + c1 * r2, oy + s1 * r2, z2, u1, v2, coul.r, coul.g, coul.b, coul.a)
    end
  end
end

local function dessinerPilier(I, S, ox, oy, oz, dedans)
  local P, p, c = I.rec.pilier, S.pilier, I.couleur
  if p.alpha <= 0.01 or p.hauteur < 2 then return end
  local al = p.alpha * (dedans and (P.alphaInterieur or 0.15) or 1)
  local tex = I.rec.texture
  -- couche sombre : faces arrière seules (le mur du fond), pour lire l'aura sur le sable clair sans voiler le lanceur
  local sb = P.sombre
  local coul = setmetatable({}, { __call = function(self, i)
    self.r, self.g, self.b, self.a = c[1] * sb.teinte, c[2] * sb.teinte, c[3] * sb.teinte, sb.alpha * i * al
  end })
  vider()
  if not dedans then                              -- vu de dedans, la couche sombre aveuglerait le lanceur
    cylindre(ox, oy, oz, sb.rayon * p.rayon, sb.evase, p.hauteur, p.bas, P.segments, 1, 1, 0, coul)
    render.CullMode(MATERIAL_CULLMODE_CW)
    emettre(MAT_TRANS, true)
    render.CullMode(MATERIAL_CULLMODE_CCW)
  end
  -- couches additives peintes qui défilent vers le haut
  for _, L in ipairs(P.couches) do
    local inten = L.intensite * al * 255
    local coulA = setmetatable({}, { __call = function(self, i) self.r, self.g, self.b, self.a = inten * i, inten * i, inten * i, 255 end })
    local hauteurTex = (2 * math.pi * L.rayon / L.repet) * tex.hauteur / tex.largeur
    cylindre(ox, oy, oz, L.rayon * p.rayon, L.evase, p.hauteur, p.bas, P.segments, L.repet, P.hauteur / hauteurTex, p.defil * L.defil, coulA)
  end
  emettre(I.matPilier, true)
end

-- sol v4 (translucide) : fond du cratère vu par les fentes, cassures nettes, choc bref à bord net
local function dessinerSol(I, S)
  local o, c, z = I.origine, I.couleur, I.sol
  local G, C = I.cratere, I.rec.cratere
  local fa = S.fissures.alpha
  if fa > 0.01 then
    vider()
    -- fond : éventail, lueur couleur au centre -> presque noir au bord
    local kc, kb = C.fond.centre, C.fond.bord
    local fond = G.fond
    for i = 1, #fond do
      local p, q = fond[i], fond[i % #fond + 1]
      local e = S.fissures.echelle
      sommet(o.x, o.y, z + 0.4, 0, 0, c[1] * kc, c[2] * kc, c[3] * kc, 255 * fa)
      sommet(o.x + q[1] * e, o.y + q[2] * e, z + 0.4, 0, 0, c[1] * kb + 8, c[2] * kb + 6, c[3] * kb + 6, 255 * fa)
      sommet(o.x + p[1] * e, o.y + p[2] * e, z + 0.4, 0, 0, c[1] * kb + 8, c[2] * kb + 6, c[3] * kb + 6, 255 * fa)
    end
    -- cassures : triangles effilés, presque noirs, bord net (aucun dégradé en travers)
    local e = S.fissures.echelle
    for _, F in ipairs(G.fissures) do
      local pts, n = F.pts, #F.pts
      local nVis = 1 + (n - 1) * e
      for k = 1, n - 1 do
        if k < nVis then
          local fin = math.min(1, nVis - k)
          local A, Bp = pts[k], pts[k + 1]
          local bx, by = A[1] + (Bp[1] - A[1]) * fin, A[2] + (Bp[2] - A[2]) * fin
          local dx, dy = by - A[2], -(bx - A[1])
          local l = math.sqrt(dx * dx + dy * dy) + 1e-6
          local w1 = F.largeur * (1 - (k - 1) / (n - 1)) * 0.5
          local w2 = F.largeur * (1 - math.min(k, nVis - 1) / (n - 1)) * 0.5
          if k + 1 >= n or fin < 1 then w2 = 0 end
          local ux, uy = dx / l, dy / l
          sommet(o.x + A[1] + ux * w1, o.y + A[2] + uy * w1, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
          sommet(o.x + bx + ux * w2, o.y + by + uy * w2, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
          sommet(o.x + bx - ux * w2, o.y + by - uy * w2, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
          sommet(o.x + A[1] - ux * w1, o.y + A[2] - uy * w1, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
          sommet(o.x + A[1] + ux * w1, o.y + A[2] + uy * w1, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
          sommet(o.x + bx - ux * w2, o.y + by - uy * w2, z + 0.6, 0, 0, 14, 9, 9, 255 * fa)
        end
      end
    end
    emettre(MAT_TRANS, false)
  end
  -- choc : anneau fin additif, bord intérieur net blanc, bord extérieur couleur
  if S.onde.alpha > 0.01 then
    local O = I.rec.onde
    local R, ep, n = S.onde.rayon, O.epaisseur, 40
    local bords = { { R - ep, 0.15, false }, { R - ep * 0.35, 1, true }, { R, 1, false }, { R + 1.5, 0, false } }
    vider()
    for s = 0, n - 1 do
      local a1, a2 = s / n * math.pi * 2, (s + 1) / n * math.pi * 2
      for j = 1, 3 do
        local ra, rb = math.max(0, bords[j][1]), math.max(0, bords[j + 1][1])
        local ia, ib = bords[j][2] * S.onde.alpha, bords[j + 1][2] * S.onde.alpha
        local wa, wb = bords[j][3] and 255 or 0, bords[j + 1][3] and 255 or 0
        local ra_, ga, ba = (wa > 0 and 255 or c[1]) * ia, (wa > 0 and 255 or c[2]) * ia, (wa > 0 and 255 or c[3]) * ia
        local rb_, gb, bb = (wb > 0 and 255 or c[1]) * ib, (wb > 0 and 255 or c[2]) * ib, (wb > 0 and 255 or c[3]) * ib
        sommet(o.x + math.cos(a1) * ra, o.y + math.sin(a1) * ra, z + 1, 0, 0, ra_, ga, ba, 255)
        sommet(o.x + math.cos(a2) * ra, o.y + math.sin(a2) * ra, z + 1, 0, 0, ra_, ga, ba, 255)
        sommet(o.x + math.cos(a2) * rb, o.y + math.sin(a2) * rb, z + 1, 0, 0, rb_, gb, bb, 255)
        sommet(o.x + math.cos(a1) * rb, o.y + math.sin(a1) * rb, z + 1, 0, 0, rb_, gb, bb, 255)
      end
    end
    emettre(MAT_ADD, true)
  end
end

-- cratère v4 (opaque) : plaques, dalles, cailloux ; coque noire puis remplissage 3 tons (même style que les rochers)
local function dessinerCratere(I, S)
  local o, G = I.origine, I.cratere
  local etat = N.cratereEtat(I.rec, G, S.t, I.rec.temps.anticipation, S.debFin)
  local Rs, c = I.Rsol, I.couleur
  local inverse = cvSens:GetBool()
  local ep = I.rec.cratere.epaisseurContour
  for passe = 1, 2 do
    local contour = passe == 1
    vider()
    for i, s in ipairs(G.solides) do
      local ang, dz = etat[i][1], etat[i][2]
      if dz > -s.profond + 0.5 then
        -- pose mise en cache : une fois posés, plaques et dalles ne bougent plus (aucun calcul par image)
        local cache = I.poses[i]
        if not cache or cache.ang ~= ang or cache.dz ~= dz then
          cache = { ang = ang, dz = dz }
          I.poses[i] = cache
        end
        local cle = contour and "coque" or "plein"
        local P = cache[cle]
        if not P then
          P = N.poser(s, ang, dz, contour and (1 + ep / s.taille) or nil)
          cache[cle] = P
        end
        local cols = (not contour) and cache.cols
        if not contour and not cols then
          cols = {}
          for k, f in ipairs(s.f) do
            local a, b, d = P[f[1]], P[f[2]], P[f[3]]
            local ux, uy, uz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
            local wx, wy, wz = d[1] - a[1], d[2] - a[2], d[3] - a[3]
            local nx, ny, nz = N.normer(uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx)
            local cx, cy = N.normer(-(a[1] + b[1] + d[1]), -(a[2] + b[2] + d[2]), 0)
            cols[k] = { N.couleurFace(Rs, nx, ny, nz, cx, cy, c) }
          end
          cache.cols = cols
        end
        for k, f in ipairs(s.f) do
          local a, b, d = P[f[1]], P[f[2]], P[f[3]]
          local r, g, bl = 0, 0, 0
          if cols then r, g, bl = cols[k][1], cols[k][2], cols[k][3] end
          if inverse then a, b, d = a, d, b end
          sommet(o.x + a[1], o.y + a[2], I.sol + a[3], 0, 0, r, g, bl, 255)
          sommet(o.x + d[1], o.y + d[2], I.sol + d[3], 0, 0, r, g, bl, 255)
          sommet(o.x + b[1], o.y + b[2], I.sol + b[3], 0, 0, r, g, bl, 255)
        end
      end
    end
    if contour then render.CullMode(MATERIAL_CULLMODE_CW) end
    emettre(MAT_OPAQUE, false)
    if contour then render.CullMode(MATERIAL_CULLMODE_CCW) end
  end
end

-- un rocher : coque noire (contour) ou remplissage 3 tons ; fx,fy,fz = position monde
local function roche(I, F, fx, fy, fz, ech, ax, ay, az, ang, contour)
  if ech < 0.3 then return end
  local R, c = I.rec.roches, I.couleur
  local gonfle = contour and (1 + R.epaisseurContour / ech) or 1
  local cx, cy = I.origine.x - fx, I.origine.y - fy
  local l = math.sqrt(cx * cx + cy * cy) + 1e-6
  cx, cy = cx / l, cy / l
  local inverse = cvSens:GetBool()
  local P = {}
  for i, p in ipairs(F.v) do
    local x, y, z = N.tourner(p[1], p[2], p[3], ax, ay, az, ang)
    P[i] = { fx + x * ech * gonfle, fy + y * ech * gonfle, fz + z * ech * gonfle }
  end
  for _, f in ipairs(F.f) do
    local a, b, d = P[f[1]], P[f[2]], P[f[3]]
    local r, g, bl = 0, 0, 0
    if not contour then
      local ux, uy, uz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
      local wx, wy, wz = d[1] - a[1], d[2] - a[2], d[3] - a[3]
      local nx, ny, nz = N.normer(uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx)
      r, g, bl = N.couleurFace(R, nx, ny, nz, cx, cy, c)
    end
    -- faces sortantes en sens direct dans le noyau ; Source voit de face le sens horaire : on émet a, d, b
    if inverse then a, b, d = a, d, b end
    sommet(a[1], a[2], a[3], 0, 0, r, g, bl, 255)
    sommet(d[1], d[2], d[3], 0, 0, r, g, bl, 255)
    sommet(b[1], b[2], b[3], 0, 0, r, g, bl, 255)
  end
end

local function dessinerRoches(I, S)
  local o = I.origine
  for passe = 1, 2 do
    local contour = passe == 1
    for _, q in ipairs(S.roches) do
      roche(I, I.formes[q.forme], o.x + q.x, o.y + q.y, I.sol + q.z, q.echelle, q.ax, q.ay, q.az, q.angle, contour)
    end
    for _, d in ipairs(S.debris) do
      if d.eclat and d.alpha > 0.05 then
        roche(I, I.formes[d.forme], o.x + d.x, o.y + d.y, I.sol + d.z, d.taille * math.min(1, d.alpha * 2), 0, 0.6, 0.8, d.angle, contour)
      end
    end
    -- coque : on ne montre que ses faces arrière (contour noir autour du rocher)
    if contour then render.CullMode(MATERIAL_CULLMODE_CW) end
    emettre(MAT_OPAQUE, false)
    if contour then render.CullMode(MATERIAL_CULLMODE_CCW) end
  end
end

local function dessinerLueurs(I, S, ox, oy, oz, ea)
  local c, P = I.couleur, I.rec.pilier
  local dr, du = ea:Right(), ea:Up()
  local p = S.pilier
  if p.alpha > 0.01 then
    for k = 1, P.halo.nombre do
      local h = p.bas + (p.hauteur - p.bas) * (k - 0.5) / P.halo.nombre
      local a = P.halo.alpha * p.alpha / 255
      panneau(ox, oy, oz + h, P.halo.taille * p.rayon, dr, du, c[1] * a, c[2] * a, c[3] * a, 255)
    end
  end
  for _, d in ipairs(S.debris) do
    if not d.eclat and d.alpha > 0.02 then
      local a = d.alpha
      panneau(I.origine.x + d.x, I.origine.y + d.y, I.sol + d.z, d.taille * 2.2, dr, du,
        (255 * 0.5 + c[1] * 0.5) * a, (255 * 0.5 + c[2] * 0.5) * a, (255 * 0.5 + c[3] * 0.5) * a, 255)
    end
  end
  emettre(I.matLueur, true)
end

-- éclairs v3 : rubans face caméra à sommets partagés, u le long (repet u par motif), v en travers. 3 dessins pour TOUS :
-- 1) lueur additive (profil Kenney trace_01) ; 2) cœur blanc fin opaque ; 3) bande additive rosée (Kenney spark_07) : comme les captures EVO V2.
local function ruban(b, ox, oy, oz, ex, ey, ez, demi, r, g, bl, a, repet)
  local pts, l, n = b.pts, b.l, #b.pts
  local lx, ly, lz, u0
  local u = b.u0 or 0
  for k = 1, n do
    local p = pts[k]
    local pa, pb = pts[k > 1 and k - 1 or 1], pts[k < n and k + 1 or n]
    local dx, dy, dz = pb[1] - pa[1], pb[2] - pa[2], pb[3] - pa[3]
    local x, y, z = ox + p[1], oy + p[2], oz + p[3]
    local cx, cy, cz = N.normer(dy * (ez - z) - dz * (ey - y), dz * (ex - x) - dx * (ez - z), dx * (ey - y) - dy * (ex - x))
    local w = demi * l[k]
    cx, cy, cz = cx * w, cy * w, cz * w
    if k > 1 then
      local q = pts[k - 1]
      local qx, qy, qz = ox + q[1], oy + q[2], oz + q[3]
      if repet then u = u + math.sqrt((x - qx) ^ 2 + (y - qy) ^ 2 + (z - qz) ^ 2) / repet end
      sommet(qx + lx, qy + ly, qz + lz, u0, 0, r, g, bl, a)
      sommet(x + cx, y + cy, z + cz, u, 0, r, g, bl, a)
      sommet(x - cx, y - cy, z - cz, u, 1, r, g, bl, a)
      sommet(qx - lx, qy - ly, qz - lz, u0, 1, r, g, bl, a)
    end
    lx, ly, lz, u0 = cx, cy, cz, u
  end
end

local function dessinerEclairs(I, S, ox, oy, oz)
  if #S.eclairs == 0 then return end
  local E, c = I.rec.eclairs, I.couleur
  local ep = EyePos()
  local ex, ey, ez = ep.x, ep.y, ep.z
  vider()
  for _, b in ipairs(S.eclairs) do
    local a = E.lueur.alpha * b.alpha
    ruban(b, ox, oy, oz, ex, ey, ez, E.lueur.largeur / 2, c[1] * a, c[2] * a, c[3] * a, 255)
  end
  emettre(I.matEclairLueur, true)
  vider()
  for _, b in ipairs(S.eclairs) do ruban(b, ox, oy, oz, ex, ey, ez, E.coeur.largeur / 2, 255, 255, 255, 255 * b.alpha) end
  emettre(MAT_ECLAIR, true)
  vider()
  for _, b in ipairs(S.eclairs) do
    local a = b.alpha
    ruban(b, ox, oy, oz, ex, ey, ez, E.bande.largeur / 2, (c[1] * E.bande.teinte + E.bande.blanc) * a, (c[2] * E.bande.teinte + E.bande.blanc) * a, (c[3] * E.bande.teinte + E.bande.blanc) * a, 255, E.bande.repet)
  end
  emettre(I.matEclairBande, true)
end

-- contour rouge du lanceur : silhouette au pochoir, puis coque gonflée additive seulement hors silhouette
local function dessinerContour(I, S)
  local ent = I.ent
  if not IsValid(ent) or S.contour.alpha <= 0.01 then return end
  if ent == LocalPlayer() and not ent:ShouldDrawLocalPlayer() then return end
  if ent:IsDormant() or ent:GetNoDraw() then return end
  local c = I.couleur
  render.SetStencilWriteMask(255)
  render.SetStencilTestMask(255)
  render.SetStencilReferenceValue(1)
  render.SetStencilFailOperation(STENCIL_KEEP)
  render.SetStencilZFailOperation(STENCIL_KEEP)
  render.ClearStencil()
  render.SetStencilEnable(true)
  render.SetStencilCompareFunction(STENCIL_ALWAYS)
  render.SetStencilPassOperation(STENCIL_REPLACE)
  render.OverrideColorWriteEnable(true, false)
  ent:DrawModel()
  render.OverrideColorWriteEnable(false, false)
  stats.dessins = stats.dessins + 1
  render.SetStencilCompareFunction(STENCIL_NOTEQUAL)
  render.SetStencilPassOperation(STENCIL_KEEP)
  local centre = ent:OBBCenter()
  render.MaterialOverride(MAT_CONTOUR)
  render.SuppressEngineLighting(true)
  for passe = 1, 2 do
    local g = S.contour.gonfle + (passe - 1) * 0.035
    local m = Matrix()
    m:Translate(centre)
    m:Scale(Vector(g, g, g))
    m:Translate(-centre)
    ent:EnableMatrix("RenderMultiply", m)
    local a = S.contour.alpha * I.rec.contour.alpha / 255 * (passe == 1 and 1 or 0.45)
    render.SetColorModulation(c[1] / 255 * a, c[2] / 255 * a, c[3] / 255 * a)
    ent:DrawModel()
    stats.dessins = stats.dessins + 1
  end
  ent:DisableMatrix("RenderMultiply")
  render.SetColorModulation(1, 1, 1)
  render.SuppressEngineLighting(false)
  render.MaterialOverride(nil)
  render.SetStencilEnable(false)
end

-- ---------- boucle ----------
local debrancher

local function etats()
  local lp = LocalPlayer()
  local liste = {}
  if not IsValid(lp) or not cvActif:GetBool() then return liste end
  local pos = lp:GetPos()
  for id, I in pairs(actifs) do
    local t = CurTime() - I.t0
    if not IsValid(I.ent) and not I.tFin then I.tFin = t end
    local S = N.eveil(I.rec, math.max(0, t), I.tFin, I.graine)
    if not S then
      actifs[id] = nil
    elseif pos:DistToSqr(I.origine) < I.rec.budget.distance ^ 2 then
      liste[#liste + 1] = { I = I, S = S }
      if S.secousse > 5 and not I.secoue then
        I.secoue = true
        util.ScreenShake(I.origine, 5, 30, 0.4, 600)   -- 1re personne seulement (une vue 3e personne l'écrase)
      end
    end
  end
  return liste
end

local function compter(debut)
  local img = FrameNumber()
  if img ~= stats.image then
    if mesure and stats.image >= 0 then
      mesure.images = mesure.images + 1
      mesure.ms = mesure.ms + stats.ms
      mesure.maxMs = math.max(mesure.maxMs, stats.ms)
      mesure.dessins = mesure.dessins + stats.dessinsImage
      mesure.maxDessins = math.max(mesure.maxDessins, stats.dessinsImage)
    end
    stats.image, stats.ms, stats.dessinsImage = img, 0, 0
  end
  stats.ms = stats.ms + (SysTime() - debut) * 1000
  stats.dessinsImage = stats.dessinsImage + stats.dessins
  stats.dessins = 0
end

local cacheEtats, cacheImage = {}, -1
local function etatsImage()
  local img = FrameNumber()
  if img ~= cacheImage then cacheEtats, cacheImage = etats(), img end
  return cacheEtats
end

local function opaque(profondeur, ciel)
  if profondeur or ciel then return end
  local debut = SysTime()
  for _, e in ipairs(etatsImage()) do dessinerCratere(e.I, e.S) dessinerRoches(e.I, e.S) end
  compter(debut)
end

local function translucide(profondeur, ciel)
  if profondeur or ciel then return end
  local debut = SysTime()
  local liste = etatsImage()
  local ea = EyeAngles()
  local lp = LocalPlayer()
  for _, e in ipairs(liste) do
    local I, S = e.I, e.S
    local p = IsValid(I.ent) and I.ent:GetPos() or I.origine
    local dedans = I.ent == lp and not lp:ShouldDrawLocalPlayer()
    dessinerSol(I, S)
    dessinerPilier(I, S, p.x, p.y, p.z, dedans)
    dessinerContour(I, S)
    if not dedans then dessinerEclairs(I, S, p.x, p.y, p.z) end   -- 1re personne du lanceur : éclairs collés à l'œil, illisibles
    dessinerLueurs(I, S, p.x, p.y, p.z, ea)
  end
  compter(debut)
  if next(actifs) == nil then debrancher() end
end

local function brancher()
  if branche then return end
  branche = true
  hook.Add("PostDrawOpaqueRenderables", NOM, opaque)
  hook.Add("PostDrawTranslucentRenderables", NOM, translucide)
end
debrancher = function()
  if not branche then return end
  branche = false
  hook.Remove("PostDrawOpaqueRenderables", NOM)
  hook.Remove("PostDrawTranslucentRenderables", NOM)
end

local function arreterTout()
  actifs = {}
  cacheEtats, cacheImage = {}, -1
  debrancher()
end

local function demarrer(id, nomRec, ent, origine, t0, couleur, graine, tenue)
  local rec = RECETTES[nomRec]
  if not rec then return end
  local tr = util.TraceLine({ start = origine + Vector(0, 0, 40), endpos = origine - Vector(0, 0, 300), mask = MASK_SOLID_BRUSHONLY })
  local I = { id = id, rec = rec, ent = ent, origine = origine, sol = tr.Hit and tr.HitPos.z or origine.z,
    t0 = t0, couleur = couleur, graine = graine, formes = {} }
  if tenue > 0 then I.tFin = rec.temps.anticipation + rec.temps.explosion + tenue end
  for i = 1, rec.roches.nombre do I.formes[i] = N.roche(graine * 101 + i, false) end
  for i = 1, rec.debris.nombre do I.formes[100 + i] = N.roche(graine * 101 + 100 + i, true) end
  I.cratere = N.cratere(rec, graine)
  I.poses = {}
  I.Rsol = { tons = rec.cratere.tons, lumiere = rec.roches.lumiere, reflet = rec.cratere.reflet }
  preparerTextures(I)
  actifs[id] = I
  brancher()
end

-- ---------- réseau et commandes ----------
net.Receive(NOM, function()
  local op = net.ReadUInt(2)
  if op == 3 then arreterTout() return end
  local id = net.ReadUInt(16)
  if op == 2 then
    local I = actifs[id]
    if I and not I.tFin then I.tFin = CurTime() - I.t0 end
    return
  end
  local nomRec = net.ReadString()
  local ent = net.ReadEntity()
  local origine = net.ReadVector()
  local t0 = net.ReadDouble()
  local couleur = { net.ReadUInt(8), net.ReadUInt(8), net.ReadUInt(8) }
  local graine = net.ReadUInt(16)
  local tenue = net.ReadFloat()
  demarrer(id, nomRec, ent, origine, t0, couleur, graine, tenue)
end)

concommand.Add("vfx_stop_local", function() arreterTout() print("[vfx_evo] tout est éteint chez toi") end)

concommand.Add("vfx_evo_etat", function()
  local n = 0
  for _ in pairs(actifs) do n = n + 1 end
  print(string.format("[vfx_evo] %d sort(s) actif(s), hooks %s", n, branche and "branchés" or "débranchés"))
end)

-- mesure sur N secondes : ms Lua par image (moyenne, max), dessins par image ; écrit data/vfx_evo/mesure.json
concommand.Add("vfx_evo_mesure", function(_, _, args)
  local duree = tonumber(args[1]) or 5
  mesure = { images = 0, ms = 0, maxMs = 0, dessins = 0, maxDessins = 0, debut = SysTime() }
  timer.Create("vfx_evo_mesure", duree, 1, function()
    local m = mesure
    mesure = nil
    if not m or m.images == 0 then print("[vfx_evo] mesure vide : aucun sort dessiné pendant la mesure") return end
    local r = { images = m.images, ms_moyen = m.ms / m.images, ms_max = m.maxMs, dessins_moyen = m.dessins / m.images,
      dessins_max = m.maxDessins, fps = m.images / (SysTime() - m.debut), budget_ms = RECETTES.eveil.budget.ms,
      budget_dessins = RECETTES.eveil.budget.dessins }
    file.CreateDir("vfx_evo")
    file.Write("vfx_evo/mesure.json", util.TableToJSON(r, true))
    print(string.format("[vfx_evo] %d images : %.3f ms moyen, %.3f ms max, %.1f dessins moyen, %d max, %.0f i/s",
      r.images, r.ms_moyen, r.ms_max, r.dessins_moyen, r.dessins_max, r.fps))
  end)
end)
