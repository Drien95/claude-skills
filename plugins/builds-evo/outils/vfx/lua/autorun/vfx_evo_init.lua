-- vfx_evo : sorts façon anime dessinés en Lua (aucun fichier pour les joueurs). Chargement des deux côtés.
AddCSLuaFile("vfx_evo/sh_formes.lua")
AddCSLuaFile("vfx_evo/sh_noyau.lua")
AddCSLuaFile("vfx_evo/sh_recette_eveil.lua")
AddCSLuaFile("vfx_evo/sh_tex_eclair.lua")
AddCSLuaFile("vfx_evo/cl_vfx_evo.lua")
if SERVER then
  include("vfx_evo/sv_vfx_evo.lua")
else
  include("vfx_evo/cl_vfx_evo.lua")
end
