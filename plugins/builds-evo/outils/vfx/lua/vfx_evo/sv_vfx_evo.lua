-- vfx_evo : commandes serveur (admins et console seulement). Le serveur ne dessine rien : il annonce le sort à tous.
--   vfx_eveil <joueur|moi> [couleur|"r g b"] [tenue s]   lance l'Éveil (tenue 0 = jusqu'à vfx_fin)
--   vfx_fin <joueur|tout>                                fin propre (le pilier s'érode, les rochers retombent)
--   vfx_stop                                             ARRÊT D'URGENCE : tout s'éteint tout de suite chez tous
local NOM = "vfx_evo"
local RECETTE = include("vfx_evo/sh_recette_eveil.lua")
util.AddNetworkString(NOM)

local prochainId = 0
local parJoueur = {}            -- ent -> id du sort en cours

local function autorise(ply)
  return not IsValid(ply) or ply:IsAdmin()
end

local function dire(ply, texte)
  if IsValid(ply) then ply:PrintMessage(HUD_PRINTCONSOLE, "[vfx_evo] " .. texte) else print("[vfx_evo] " .. texte) end
end

local function trouverJoueur(ply, nom)
  if not nom or nom == "" or nom == "moi" then return ply end
  nom = string.lower(nom)
  for _, p in ipairs(player.GetAll()) do
    if string.find(string.lower(p:Nick()), nom, 1, true) then return p end
  end
end

local function lireCouleur(args, i)
  local a = args[i]
  if not a then return RECETTE.couleurs[RECETTE.couleurDefaut], i end
  if RECETTE.couleurs[string.lower(a)] then return RECETTE.couleurs[string.lower(a)], i + 1 end
  local r, g, b = tonumber(args[i]), tonumber(args[i + 1]), tonumber(args[i + 2])
  if r and g and b then
    return { math.Clamp(math.floor(r), 0, 255), math.Clamp(math.floor(g), 0, 255), math.Clamp(math.floor(b), 0, 255) }, i + 3
  end
  return RECETTE.couleurs[RECETTE.couleurDefaut], i + 1
end

local function finir(id)
  net.Start(NOM)
  net.WriteUInt(2, 2)
  net.WriteUInt(id, 16)
  net.Broadcast()
end

concommand.Add("vfx_eveil", function(ply, _, args)
  if not autorise(ply) then return end
  local cible = trouverJoueur(ply, args[1])
  if not IsValid(cible) then dire(ply, "joueur introuvable : " .. tostring(args[1])) return end
  local couleur, i = lireCouleur(args, 2)
  local tenue = math.Clamp(tonumber(args[i]) or 0, 0, 120)
  if parJoueur[cible] then finir(parJoueur[cible]) end
  prochainId = (prochainId + 1) % 65536
  parJoueur[cible] = prochainId
  net.Start(NOM)
  net.WriteUInt(1, 2)
  net.WriteUInt(prochainId, 16)
  net.WriteString(RECETTE.nom)
  net.WriteEntity(cible)
  net.WriteVector(cible:GetPos())
  net.WriteDouble(CurTime())
  net.WriteUInt(couleur[1], 8)
  net.WriteUInt(couleur[2], 8)
  net.WriteUInt(couleur[3], 8)
  net.WriteUInt(math.random(1, 65535), 16)
  net.WriteFloat(tenue)
  net.Broadcast()
  dire(ply, "Éveil lancé sur " .. cible:Nick() .. (tenue > 0 and (" pour " .. tenue .. " s") or " (vfx_fin pour finir)"))
end)

concommand.Add("vfx_fin", function(ply, _, args)
  if not autorise(ply) then return end
  if args[1] == "tout" then
    for ent, id in pairs(parJoueur) do finir(id) end
    parJoueur = {}
    return
  end
  local cible = trouverJoueur(ply, args[1])
  if IsValid(cible) and parJoueur[cible] then
    finir(parJoueur[cible])
    parJoueur[cible] = nil
  end
end)

concommand.Add("vfx_stop", function(ply)
  if not autorise(ply) then return end
  parJoueur = {}
  net.Start(NOM)
  net.WriteUInt(3, 2)
  net.Broadcast()
  dire(ply, "ARRÊT D'URGENCE : tous les effets vfx_evo sont éteints")
end)

hook.Add("PlayerDisconnected", NOM, function(p) parJoueur[p] = nil end)
