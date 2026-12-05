-- Faux GMod pour contrôler un addon d'effets SANS lancer le jeu (vfx.py controler, par LuaJIT/lupa).
-- Remplace les bibliothèques GMod utilisées par vfx_evo par des doublures qui COMPTENT et VÉRIFIENT :
-- mesh.Begin/End équilibrés et nombre exact de sommets, couleurs 0-255, faisceaux complets, pochoir, cible de rendu,
-- cam 2D, matrices et MaterialOverride rendus à la fin, polygones horaires, appels de dessin par image.
-- Une erreur ici = une erreur ou un état GL laissé ouvert qui ferait planter ou baver le vrai jeu.
FAUX = { t = 0, image = 0, sys = 0, erreurs = {}, dessins = 0, materiaux = {}, rt = {}, hooks = {}, commandes = {},
  recepteurs = {}, envoyes = {}, lecture = {}, timers = {}, fichiers = {}, racine = "", modeles = 0, tris = 0, polys = 0 }

local function faute(m) FAUX.erreurs[#FAUX.erreurs + 1] = m end

-- ---------- types ----------
local VM = {}
VM.__index = VM
function Vector(x, y, z) return setmetatable({ x = x or 0, y = y or 0, z = z or 0 }, VM) end
VM.__add = function(a, b) return Vector(a.x + b.x, a.y + b.y, a.z + b.z) end
VM.__sub = function(a, b) return Vector(a.x - b.x, a.y - b.y, a.z - b.z) end
VM.__unm = function(a) return Vector(-a.x, -a.y, -a.z) end
VM.__mul = function(a, b) if type(a) == "number" then a, b = b, a end return Vector(a.x * b, a.y * b, a.z * b) end
function VM:DistToSqr(b) return (self.x - b.x) ^ 2 + (self.y - b.y) ^ 2 + (self.z - b.z) ^ 2 end
function VM:SetUnpacked(x, y, z)
  if x ~= x or y ~= y or z ~= z then faute("Vector:SetUnpacked reçoit NaN") end
  self.x, self.y, self.z = x, y, z
end
function VM:Length() return math.sqrt(self.x ^ 2 + self.y ^ 2 + self.z ^ 2) end

function Color(r, g, b, a) return { r = r, g = g, b = b, a = a or 255 } end
function Matrix()
  return { Translate = function() end, Scale = function() end }
end
local ANGLE = { Right = function() return Vector(0, -1, 0) end, Up = function() return Vector(0, 0, 1) end }
function EyeAngles() return ANGLE end
function EyePos() return Vector(-160, 40, 70) end

-- ---------- constantes ----------
RT_SIZE_LITERAL, MATERIAL_RT_DEPTH_NONE, IMAGE_FORMAT_RGBA8888 = 5, 2, 12
MATERIAL_TRIANGLES, MATERIAL_QUADS = 2, 4
MATERIAL_CULLMODE_CCW, MATERIAL_CULLMODE_CW = 0, 1
STENCIL_KEEP, STENCIL_REPLACE, STENCIL_ALWAYS, STENCIL_NOTEQUAL = 1, 3, 8, 6
MASK_SOLID_BRUSHONLY, HUD_PRINTCONSOLE = 16395, 2

-- ---------- matériaux ----------
local function objetMat(nom) return { nom = nom, GetName = function() return nom end, SetTexture = function() end } end
function CreateMaterial(nom, shader, params)
  if FAUX.materiaux[nom] and FAUX.materiaux[nom] ~= shader then faute("CreateMaterial « " .. nom .. " » recréé avec un autre shader") end
  FAUX.materiaux[nom] = shader
  return objetMat(nom)
end
function Material(nom) return objetMat(nom) end
function GetRenderTargetEx(nom, l, h)
  FAUX.rt[nom] = { l, h }
  return objetMat(nom)
end

-- ---------- render / mesh / cam / surface ----------
local G = { mesh = nil, maillage = 0, sommets = 0, pile = 0, cam2d = 0, pochoir = false, cull = MATERIAL_CULLMODE_CCW,
  faisceau = nil, override = false, matrices = 0, couleurEcrite = true, mat = nil }
FAUX.G = G
render = {}
function render.PushRenderTarget() G.pile = G.pile + 1 end
function render.PopRenderTarget() G.pile = G.pile - 1; if G.pile < 0 then faute("PopRenderTarget sans Push") end end
function render.Clear() end
function render.ClearStencil() end
function render.OverrideAlphaWriteEnable() end
function render.OverrideColorWriteEnable(e) G.couleurEcrite = not e end
function render.SetMaterial(m) G.mat = m end
function render.CullMode(m) G.cull = m end
function render.MaterialOverride(m) G.override = m ~= nil end
function render.SuppressEngineLighting() end
function render.SetColorModulation() end
function render.SetBlend() end
function render.SetStencilEnable(e) G.pochoir = e end
for _, n in ipairs({ "SetStencilWriteMask", "SetStencilTestMask", "SetStencilReferenceValue", "SetStencilFailOperation",
  "SetStencilZFailOperation", "SetStencilPassOperation", "SetStencilCompareFunction" }) do render[n] = function() end end
function render.StartBeam(n)
  if G.faisceau then faute("StartBeam alors qu'un faisceau est ouvert") end
  if not G.mat then faute("StartBeam sans render.SetMaterial") end
  G.faisceau = { n = n, ajout = 0 }
end
function render.AddBeam(pos, w, tc, col)
  if not G.faisceau then faute("AddBeam hors StartBeam") return end
  if type(col) ~= "table" or col.a ~= col.a then faute("AddBeam : couleur invalide") end
  G.faisceau.ajout = G.faisceau.ajout + 1
end
function render.EndBeam()
  if not G.faisceau then faute("EndBeam sans StartBeam") return end
  if G.faisceau.ajout ~= G.faisceau.n then faute(string.format("faisceau : %d points annoncés, %d ajoutés", G.faisceau.n, G.faisceau.ajout)) end
  G.faisceau = nil
  FAUX.dessins = FAUX.dessins + 1
end

local PAR = { [MATERIAL_TRIANGLES] = 3, [MATERIAL_QUADS] = 4 }
mesh = {}
function mesh.Begin(prim, n)
  if G.mesh then faute("mesh.Begin alors qu'un maillage est ouvert") end
  if not G.mat then faute("mesh.Begin sans render.SetMaterial") end
  if not PAR[prim] then faute("mesh.Begin : primitive inconnue") end
  if n < 1 or n > 32768 then faute("mesh.Begin : nombre de primitives hors limites (" .. n .. ")") end
  G.mesh = { attendu = n * (PAR[prim] or 3), vu = 0, prim = prim }
end
function mesh.Position(v) if not G.mesh then faute("mesh.Position hors Begin") end end
function mesh.TexCoord() end
function mesh.Color(r, g, b, a)
  for _, c in ipairs({ r, g, b, a }) do
    if type(c) ~= "number" or c ~= c or c < 0 or c > 255 or c ~= math.floor(c) then faute("mesh.Color hors 0-255 entier : " .. tostring(c)) return end
  end
end
function mesh.AdvanceVertex() if G.mesh then G.mesh.vu = G.mesh.vu + 1 end end
function mesh.End()
  if not G.mesh then faute("mesh.End sans Begin") return end
  if G.mesh.vu ~= G.mesh.attendu then faute(string.format("maillage : %d sommets annoncés, %d donnés", G.mesh.attendu, G.mesh.vu)) end
  FAUX.tris = FAUX.tris + G.mesh.vu / PAR[G.mesh.prim] * (G.mesh.prim == MATERIAL_QUADS and 2 or 1)
  G.mesh = nil
  FAUX.dessins = FAUX.dessins + 1
end

cam = {}
function cam.Start2D() G.cam2d = G.cam2d + 1 end
function cam.End2D() G.cam2d = G.cam2d - 1 end
surface = {}
function surface.SetDrawColor(r, g, b, a)
  for _, c in ipairs({ r, g, b, a }) do if type(c) ~= "number" or c ~= c then faute("SetDrawColor invalide") return end end
end
function surface.DrawRect(x, y, w, h)
  if G.pile < 1 or G.cam2d < 1 then faute("DrawRect hors cible de rendu / cam.Start2D") end
  FAUX.polys = FAUX.polys + 1
end
function surface.DrawPoly(p)
  if G.pile < 1 or G.cam2d < 1 then faute("DrawPoly hors cible de rendu / cam.Start2D") end
  local s = 0
  for i = 1, #p do local a, b = p[i], p[i % #p + 1]; s = s + (a.x * b.y - b.x * a.y) end
  if s < -1e-6 then faute("DrawPoly en sens antihoraire (rien ne serait dessiné)") end
  FAUX.polys = FAUX.polys + 1
end
draw = { NoTexture = function() end }

-- état GL qui doit être rendu à la fin de chaque hook de dessin
function FAUX.controlerEtat(ou)
  if G.mesh then faute(ou .. " : maillage laissé ouvert"); G.mesh = nil end
  if G.faisceau then faute(ou .. " : faisceau laissé ouvert"); G.faisceau = nil end
  if G.pile ~= 0 then faute(ou .. " : cible de rendu non rendue"); G.pile = 0 end
  if G.cam2d ~= 0 then faute(ou .. " : cam.Start2D non fermé"); G.cam2d = 0 end
  if G.pochoir then faute(ou .. " : pochoir (stencil) laissé actif"); G.pochoir = false end
  if G.cull ~= MATERIAL_CULLMODE_CCW then faute(ou .. " : CullMode non rendu"); G.cull = MATERIAL_CULLMODE_CCW end
  if G.override then faute(ou .. " : MaterialOverride non rendu"); G.override = false end
  if G.matrices ~= 0 then faute(ou .. " : EnableMatrix sans DisableMatrix"); G.matrices = 0 end
  if not G.couleurEcrite then faute(ou .. " : écriture couleur laissée coupée"); G.couleurEcrite = true end
end

-- ---------- entités ----------
local EM = {}
EM.__index = EM
function FAUX.entite(nom, pos, admin)
  return setmetatable({ nom = nom, pos = pos or Vector(0, 0, 0), admin = admin, troisieme = false }, EM)
end
function EM:IsValid() return not self.supprime end
function EM:GetPos() return self.pos end
function EM:ShouldDrawLocalPlayer() return self.troisieme end
function EM:IsDormant() return false end
function EM:GetNoDraw() return false end
function EM:OBBCenter() return Vector(0, 0, 36) end
function EM:DrawModel() FAUX.modeles = FAUX.modeles + 1; FAUX.dessins = FAUX.dessins + 1 end
function EM:EnableMatrix() G.matrices = 1 end
function EM:DisableMatrix() G.matrices = 0 end
function EM:IsAdmin() return self.admin end
function EM:Nick() return self.nom end
function EM:PrintMessage(_, t) FAUX.dernierMessage = t end
function IsValid(e) return e ~= nil and type(e) == "table" and e.IsValid ~= nil and e:IsValid() end
function LocalPlayer() return FAUX.moi end
player = { GetAll = function() return FAUX.joueurs or {} end }

-- ---------- temps, hooks, réseau, commandes ----------
function CurTime() return FAUX.t end
function SysTime() return os.clock() end
function FrameNumber() return FAUX.image end
hook = {}
function hook.Add(ev, nom, f) FAUX.hooks[ev] = FAUX.hooks[ev] or {}; FAUX.hooks[ev][nom] = f end
function hook.Remove(ev, nom) if FAUX.hooks[ev] then FAUX.hooks[ev][nom] = nil end end
function FAUX.appeler(ev, ...)
  for _, f in pairs(FAUX.hooks[ev] or {}) do f(...) end
end
-- hooks appelés à chaque image (ceux qui doivent se débrancher quand plus rien n'est actif)
local PAR_IMAGE = { PostDrawOpaqueRenderables = true, PostDrawTranslucentRenderables = true, PreDrawTranslucentRenderables = true,
  PreDrawOpaqueRenderables = true, Think = true, Tick = true, HUDPaint = true, RenderScreenspaceEffects = true,
  PreDrawHalos = true, CalcView = true, PostDrawEffects = true, PreDrawEffects = true }
function FAUX.nbHooks()
  local n = 0
  for ev, t in pairs(FAUX.hooks) do if PAR_IMAGE[ev] then for _ in pairs(t) do n = n + 1 end end end
  return n
end
concommand = { Add = function(nom, f) FAUX.commandes[nom] = f end }
function CreateClientConVar(nom, defaut)
  local v = defaut
  return { GetBool = function() return tonumber(v) ~= 0 end, GetFloat = function() return tonumber(v) end }
end
timer = { Create = function(nom, d, n, f) FAUX.timers[nom] = f end }
file = { CreateDir = function() end, Write = function(n, t) FAUX.fichiers[n] = t end }
util = {}
function util.AddNetworkString() end
function util.TraceLine(tr) return { Hit = true, HitPos = Vector(tr.start.x, tr.start.y, 0) } end
function util.ScreenShake() FAUX.secousses = (FAUX.secousses or 0) + 1 end
function util.TableToJSON() return "{}" end
math.Clamp = function(v, a, b) if v < a then return a elseif v > b then return b end return v end

net = {}
local enCours
function net.Receive(nom, f) FAUX.recepteurs[nom] = f end
function net.Start(nom) enCours = { nom = nom, valeurs = {} } end
local function ecrire(v) enCours.valeurs[#enCours.valeurs + 1] = v end
for _, n in ipairs({ "WriteUInt", "WriteString", "WriteEntity", "WriteVector", "WriteDouble", "WriteFloat" }) do
  net[n] = function(v) ecrire(v) end
end
function net.Broadcast() FAUX.envoyes[#FAUX.envoyes + 1] = enCours; enCours = nil end
local function lire() return table.remove(FAUX.lecture, 1) end
for _, n in ipairs({ "ReadUInt", "ReadString", "ReadEntity", "ReadVector", "ReadDouble", "ReadFloat" }) do net[n] = lire end
function FAUX.recevoir(nom, valeurs)
  FAUX.lecture = {}
  for i, v in ipairs(valeurs) do FAUX.lecture[i] = v end
  FAUX.recepteurs[nom]()
end

-- console du jeu : gardée à part (ne pollue pas la sortie de vfx.py)
FAUX.console = {}
function print(...)
  local t = {}
  for i = 1, select("#", ...) do t[i] = tostring(select(i, ...)) end
  FAUX.console[#FAUX.console + 1] = table.concat(t, "\t")
end

-- ---------- chargement ----------
function AddCSLuaFile() end
function include(chemin)
  local f, err = loadfile(FAUX.racine .. "/" .. chemin)
  if not f then error("include " .. chemin .. " : " .. tostring(err)) end
  return f()
end
