"""Aiguilleur : choisit les plugins et serveurs MCP d'un projet, sans modèle.

Tout ce que l'aiguilleur ajoute dans un projet est noté dans l'état central
(~/.aiguilleur/etat.json) pour pouvoir être retiré exactement.
"""
import fnmatch
import json
import os
import shutil
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))


def dossier_etat():
    base = os.environ.get("AIGUILLEUR_ETAT") or os.path.join(os.path.expanduser("~"), ".aiguilleur")
    os.makedirs(base, exist_ok=True)
    return base


def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        return defaut


def ecrire_json(chemin, donnees):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, chemin)


def conf():
    return lire_json(os.path.join(ICI, "profils.json"), {})


def chemin_etat():
    return os.path.join(dossier_etat(), "etat.json")


def lire_etat():
    return lire_json(chemin_etat(), {})


def ecrire_etat(etat):
    ecrire_json(chemin_etat(), etat)


def catalogue_mcp():
    """Définitions des serveurs MCP, relevées par alleger.py dans ~/.claude.json."""
    return lire_json(os.path.join(dossier_etat(), "catalogue_mcp.json"), {})


def plugins_installes():
    """Identifiants installés (installed_plugins.json), ou None si illisible : alors pas de filtre."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    d = lire_json(os.path.join(base, "plugins", "installed_plugins.json"), None)
    if not isinstance(d, dict) or not isinstance(d.get("plugins"), dict):
        return None
    return set(d["plugins"])


def _noter_creation(projet, fiche):
    """Retient si settings.local.json n'existait pas, pour le retirer s'il redevient vide."""
    if not os.path.exists(os.path.join(projet, ".claude", "settings.local.json")):
        fiche["local_cree"] = True


def cle(projet):
    return os.path.normcase(os.path.normpath(os.path.abspath(projet)))


def _meme(a, b):
    return cle(a) == cle(b)


def est_eligible(projet, c):
    """Un dossier de projet : listé, sous une racine, ou dépôt git. Jamais le dossier perso."""
    projet = os.path.abspath(projet)
    if _meme(projet, os.path.expanduser("~")) or _meme(projet, os.path.dirname(projet)):
        return False
    if os.path.basename(projet) in c.get("dossiers", {}):
        return True
    parent = os.path.dirname(projet)
    if any(_meme(parent, r) for r in c.get("racines", [])):
        return True
    return os.path.isdir(os.path.join(projet, ".git"))


def _fichiers(projet, profondeur=2, maxi=3000):
    vus = 0
    for racine, dossiers, fichiers in os.walk(projet):
        niveau = racine[len(projet):].count(os.sep)
        dossiers[:] = [d for d in dossiers if not d.startswith(".") and d not in ("node_modules", "venv", ".venv", "__pycache__")]
        if niveau >= profondeur:
            dossiers[:] = []
        for f in fichiers:
            vus += 1
            if vus > maxi:
                return
            yield f


def choisir_profils(projet, c):
    nom = os.path.basename(os.path.abspath(projet))
    if nom in c.get("dossiers", {}):
        return list(c["dossiers"][nom])
    noms = list(_fichiers(projet))
    choix = []
    for regle in c.get("detection", []):
        if any(fnmatch.filter(noms, motif) for motif in regle["si"]):
            for p in regle["profils"]:
                if p not in choix:
                    choix.append(p)
    return choix


def outils_des_profils(noms, c):
    plugins, mcp = [], []
    for n in noms:
        p = c.get("profils", {}).get(n, {})
        plugins += [x for x in p.get("plugins", []) if x not in plugins]
        mcp += [x for x in p.get("mcp", []) if x not in mcp]
    return plugins, mcp


def _exclure_de_git(projet, chemins):
    info = os.path.join(projet, ".git", "info")
    if not os.path.isdir(os.path.join(projet, ".git")):
        return
    os.makedirs(info, exist_ok=True)
    f = os.path.join(info, "exclude")
    deja = open(f, encoding="utf-8").read().splitlines() if os.path.exists(f) else []
    ajout = [c for c in chemins if c not in deja]
    if ajout:
        with open(f, "a", encoding="utf-8", newline="\n") as h:
            if deja and deja[-1] != "":
                h.write("\n")
            h.write("\n".join(ajout) + "\n")


def _fiche(etat, projet):
    return etat.setdefault(cle(projet), {"chemin": os.path.abspath(projet), "profils": [],
                                         "plugins": [], "plugins_coupes": [],
                                         "mcp": [], "mcp_coupes": [], "reglages": []})


def activer_plugin(projet, ident, etat):
    reglages = os.path.join(projet, ".claude", "settings.local.json")
    fiche = _fiche(etat, projet)
    _noter_creation(projet, fiche)
    r = lire_json(reglages, {})
    actifs = r.setdefault("enabledPlugins", {})
    if ident in fiche["plugins_coupes"]:
        fiche["plugins_coupes"].remove(ident)
        actifs.pop(ident, None)
    if actifs.get(ident) is True:
        return False
    if ident not in actifs:
        fiche["plugins"].append(ident)
    actifs[ident] = True
    ecrire_json(reglages, r)
    _exclure_de_git(projet, [".claude/settings.local.json"])
    return True


def couper_plugin(projet, ident, etat):
    reglages = os.path.join(projet, ".claude", "settings.local.json")
    r = lire_json(reglages, {})
    actifs = r.setdefault("enabledPlugins", {})
    fiche = _fiche(etat, projet)
    if ident in fiche["plugins"]:
        fiche["plugins"].remove(ident)
        actifs.pop(ident, None)
    else:
        if actifs.get(ident) is False:
            return False
        if ident not in actifs:
            fiche["plugins_coupes"].append(ident)
        actifs[ident] = False
    if not actifs:
        r.pop("enabledPlugins")
    ecrire_json(reglages, r)
    return True


def args_mcp_add(nom, d, scope):
    if d.get("type", "stdio") == "stdio" and "command" in d:
        # le nom avant les options : -e prend plusieurs valeurs et avalerait le nom
        args = ["mcp", "add", nom, "-s", scope]
        for k, v in (d.get("env") or {}).items():
            args += ["-e", "%s=%s" % (k, v)]
        return args + ["--", d["command"]] + list(d.get("args", []))
    return ["mcp", "add-json", "-s", scope, nom, json.dumps(d)]


def chemin_claude_json():
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return os.path.join(base, ".claude.json") if base else os.path.join(os.path.expanduser("~"), ".claude.json")


def _fiche_cj(cj, projet):
    for chemin, f in (cj.get("projects") or {}).items():
        if isinstance(f, dict) and cle(chemin) == cle(projet):
            return f
    return cj.setdefault("projects", {}).setdefault(os.path.abspath(projet).replace("\\", "/"), {})


def mcp_hors_projet(projet):
    """Serveurs MCP déclarés hors du projet (niveau utilisateur ou local dans .claude.json) : ceux que
    disabledMcpjsonServers ne coupe pas."""
    cj = lire_json(chemin_claude_json(), {}) or {}
    noms = set((cj.get("mcpServers") or {}).keys()) | set((_fiche_cj(dict(cj), projet).get("mcpServers") or {}).keys())
    return noms


def desactiver_mcp_projet(projet, nom, oui):
    """Bascule /mcp pour ce dossier : projects[dossier].disabledMcpServers dans .claude.json de la config."""
    chemin = chemin_claude_json()
    cj = lire_json(chemin, {}) or {}
    f = _fiche_cj(cj, projet)
    liste = f.setdefault("disabledMcpServers", [])
    if oui == (nom in liste):
        return False
    if oui:
        liste.append(nom)
    else:
        liste.remove(nom)
    ecrire_json(chemin, cj)
    return True


def activer_mcp(projet, nom, etat, cat):
    """Ajoute le serveur au niveau local du projet (dans ~/.claude.json, rien dans le dépôt)."""
    fiche = _fiche(etat, projet)
    if nom in mcp_hors_projet(projet):
        gardes = fiche.setdefault("mcp_gardes", [])
        if nom not in gardes:
            gardes.append(nom)  # voulu ici : nettoyer ne le recoupe pas
        if nom in fiche.setdefault("mcp_desactives", []):
            fiche["mcp_desactives"].remove(nom)
        return desactiver_mcp_projet(projet, nom, False)
    if nom not in cat:
        raise KeyError("serveur MCP inconnu du catalogue : %s" % nom)
    fiche = _fiche(etat, projet)
    reglages = os.path.join(projet, ".claude", "settings.local.json")
    r = lire_json(reglages, {})
    coupes = r.get("disabledMcpjsonServers", [])
    if nom in fiche["mcp_coupes"] and nom in coupes:
        coupes.remove(nom)
        fiche["mcp_coupes"].remove(nom)
        if not coupes:
            r.pop("disabledMcpjsonServers")
        ecrire_json(reglages, r)
        return True
    if nom in fiche["mcp"]:
        return False
    if claude("mcp", "get", nom, cwd=projet).returncode == 0:
        return False
    claude(*args_mcp_add(nom, cat[nom], "local"), cwd=projet, verifier=True)
    fiche["mcp"].append(nom)
    return True


def couper_mcp(projet, nom, etat):
    fiche = _fiche(etat, projet)
    if nom in fiche["mcp"]:
        claude("mcp", "remove", nom, "-s", "local", cwd=projet)
        fiche["mcp"].remove(nom)
        return True
    if nom in fiche.get("mcp_gardes", []):
        fiche["mcp_gardes"].remove(nom)
    if nom in mcp_hors_projet(projet):
        # serveur utilisateur : disabledMcpjsonServers ne le touche pas (essai du 08/12), il faut le /mcp du dossier
        if desactiver_mcp_projet(projet, nom, True):
            fiche.setdefault("mcp_desactives", []).append(nom)
            return True
        return False
    reglages = os.path.join(projet, ".claude", "settings.local.json")
    r = lire_json(reglages, {})
    coupes = r.setdefault("disabledMcpjsonServers", [])
    if nom in coupes:
        return False
    _noter_creation(projet, fiche)
    coupes.append(nom)
    fiche["mcp_coupes"].append(nom)
    ecrire_json(reglages, r)
    _exclure_de_git(projet, [".claude/settings.local.json"])
    return True


# Réglages que le profil impose dans settings.local.json même si settings.json (suivi par git) en fixe un autre :
# le local passe avant le projet, et un effortLevel de projet à medium gardait la session en medium (RECHERCHE_GMOD).
LOCAUX_SEULS = ("effortLevel",)


def _ajouter_a_la_liste(local, fiche, cle_r, k, valeurs):
    """Listes (permissions.deny) : Claude Code les additionne entre fichiers, on ajoute ce qui manque au local,
    sauf les outils qu'Adrien a repris (fiche « rendus »)."""
    deja = local.get(cle_r, {}).get(k, [])
    neufs = [v for v in valeurs if v not in deja and v not in fiche.get("rendus", [])]
    if neufs:
        local.setdefault(cle_r, {}).setdefault(k, []).extend(neufs)
        fiche["reglages"] += [[cle_r, k, v] for v in neufs]
    return ["%s=%s" % (k, v) for v in neufs]


def poser_reglages(projet, reglages, etat, anciennes=None):
    """Pose des réglages (model, env...) seulement s'ils manquent partout dans le projet ;
    effortLevel seulement s'il manque dans settings.local.json (il l'emporte sur settings.json).
    Une variable env de settings.local.json restée à une ancienne valeur par défaut (`anciennes`) est remplacée.
    De même pour un réglage simple (effortLevel) que l'aiguilleur a posé lui-même, une seule fois par dossier :
    remis à la main ensuite, il est gardé."""
    fiche = _fiche(etat, projet)
    fiche.setdefault("reglages", [])
    _noter_creation(projet, fiche)
    partage = lire_json(os.path.join(projet, ".claude", "settings.json"), {})
    chemin = os.path.join(projet, ".claude", "settings.local.json")
    local = lire_json(chemin, {})
    poses = []
    for cle_r, valeur in reglages.items():
        if isinstance(valeur, dict):
            for k, v in valeur.items():
                if isinstance(v, list):
                    poses += _ajouter_a_la_liste(local, fiche, cle_r, k, v)
                    continue
                perimee = local.get(cle_r, {}).get(k) in (anciennes or {}).get(k, [])
                if perimee:
                    local[cle_r][k] = v
                    poses.append("%s=%s" % (k, v))
                if k in partage.get(cle_r, {}) or k in local.get(cle_r, {}):
                    continue
                local.setdefault(cle_r, {})[k] = v
                fiche["reglages"].append([cle_r, k])
                poses.append("%s=%s" % (k, v))
        elif ([cle_r] in fiche["reglages"] and local.get(cle_r) in (anciennes or {}).get(cle_r, [])
              and cle_r not in fiche.get("migres", [])):
            local[cle_r] = valeur
            fiche.setdefault("migres", []).append(cle_r)
            poses.append("%s=%s" % (cle_r, valeur))
        elif cle_r not in local and (cle_r in LOCAUX_SEULS or cle_r not in partage):
            local[cle_r] = valeur
            fiche["reglages"].append([cle_r])
            poses.append("%s=%s" % (cle_r, valeur))
    if poses:
        ecrire_json(chemin, local)
        _exclure_de_git(projet, [".claude/settings.local.json"])
    return poses


def retirer_reglages(projet, fiche):
    chemin = os.path.join(projet, ".claude", "settings.local.json")
    if not fiche.get("reglages") or not os.path.exists(chemin):
        return
    local = lire_json(chemin, {})
    for r in fiche["reglages"]:
        if len(r) == 3:
            liste = local.get(r[0], {}).get(r[1], [])
            if r[2] in liste:
                liste.remove(r[2])
            if not liste:
                local.get(r[0], {}).pop(r[1], None)
            if r[0] in local and not local[r[0]]:
                local.pop(r[0])
        elif len(r) == 2:
            local.get(r[0], {}).pop(r[1], None)
            if r[0] in local and not local[r[0]]:
                local.pop(r[0])
        else:
            local.pop(r[0], None)
    fiche["reglages"] = []
    ecrire_json(chemin, local)


def appliquer_profils(projet, noms, etat, c=None, cat=None, avec_mcp=True):
    c = c or conf()
    cat = catalogue_mcp() if cat is None else cat
    plugins, mcp = outils_des_profils(noms, c)
    fiche = _fiche(etat, projet)
    fiche["profils"] = noms
    faits, manquants = [], []
    installes = plugins_installes()
    for p in plugins:
        if installes is not None and p not in installes:
            manquants.append("%s (non installé)" % p.split("@")[0])
            continue
        if activer_plugin(projet, p, etat):
            faits.append(p.split("@")[0])
    faits += poser_reglages(projet, reglages_des_profils(noms, c), etat)
    for s in mcp:
        if not avec_mcp:
            manquants.append(s)
            continue
        if s not in cat:
            manquants.append("%s (absent de ta config MCP)" % s)
            continue
        try:
            if activer_mcp(projet, s, etat, cat):
                faits.append("mcp:" + s)
        except Exception as e:  # un serveur qui refuse ne bloque pas le reste du profil
            manquants.append("%s (%s)" % (s, str(e).splitlines()[-1][:120]))
    return faits, manquants


def retirer_tout(projet, etat):
    fiche = etat.get(cle(projet))
    if not fiche:
        return
    retirer_reglages(projet, fiche)
    for p in list(fiche["plugins"]) + list(fiche["plugins_coupes"]):
        reglages = os.path.join(projet, ".claude", "settings.local.json")
        r = lire_json(reglages, {})
        r.get("enabledPlugins", {}).pop(p, None)
        if "enabledPlugins" in r and not r["enabledPlugins"]:
            r.pop("enabledPlugins")
        ecrire_json(reglages, r)
    for s in list(fiche["mcp"]):
        couper_mcp(projet, s, etat)
    for s in list(fiche.get("mcp_desactives", [])):
        desactiver_mcp_projet(projet, s, False)
    reglages = os.path.join(projet, ".claude", "settings.local.json")
    r = lire_json(reglages, {})
    coupes = r.get("disabledMcpjsonServers", [])
    for s in fiche["mcp_coupes"]:
        if s in coupes:
            coupes.remove(s)
    if "disabledMcpjsonServers" in r and not coupes:
        r.pop("disabledMcpjsonServers")
    if os.path.exists(reglages):
        if not r and fiche.get("local_cree"):
            os.remove(reglages)
            try:
                os.rmdir(os.path.dirname(reglages))
            except OSError:
                pass
        else:
            ecrire_json(reglages, r)
    etat.pop(cle(projet), None)


def commande_claude():
    """Chemin du lanceur claude (claude.cmd sur Windows)."""
    if os.environ.get("AIGUILLEUR_CLAUDE"):
        return os.environ["AIGUILLEUR_CLAUDE"]
    noms = ("claude.exe", "claude.cmd", "claude") if os.name == "nt" else ("claude",)
    for n in noms:
        trouve = shutil.which(n)
        if trouve:
            return trouve
    return "claude"


def claude(*args, verifier=False, cwd=None):
    cmd = commande_claude()
    base = [cmd] if not cmd.lower().endswith(".py") else [sys.executable, cmd]
    env = dict(os.environ)
    env.pop("CLAUDECODE", None)
    res = subprocess.run(base + list(args), capture_output=True, text=True, cwd=cwd,
                         encoding="utf-8", errors="replace", env=env)
    if verifier and res.returncode != 0:
        raise RuntimeError("claude %s : %s" % (" ".join(args), (res.stderr or res.stdout).strip()))
    return res


# --- Modèle et effort imposés, bandeau de démarrage, journal des sessions ---

IMPOSES = ("model", "effortLevel", "advisorModel", "skillOverrides", "permissions", "env")


def reglages_des_profils(noms, c):
    reglages = {k: dict(v) if isinstance(v, dict) else v for k, v in c.get("reglages_communs", {}).items()}
    for n in noms:
        for k, v in c.get("profils", {}).get(n, {}).get("reglages", {}).items():
            if isinstance(v, dict):
                reglages.setdefault(k, {}).update(v)
            else:
                reglages[k] = v
    return reglages


def cible(noms, c):
    """Modèle et effort voulus par les profils : (modele ou None, effort ou None)."""
    r = reglages_des_profils(noms, c)
    return r.get("model"), r.get("effortLevel")


def effort_du_sujet(projet, c):
    """Effort posé par 40_outils/demarrer.py pour le sujet (profils.json, efforts_sujets) : pas un écart."""
    local = lire_json(os.path.join(projet, ".claude", "settings.local.json"), {}) or {}
    effort = local.get("effortLevel")
    return effort if effort in c.get("efforts_sujets", {}).values() else None


def cible_conseiller(noms, c):
    return reglages_des_profils(noms, c).get("advisorModel")


def outils_retirables(c):
    """Outils intégrés qu'un profil retire du contexte (permissions.deny sans parenthèses)."""
    return sorted({o for p in c.get("profils", {}).values()
                   for o in p.get("reglages", {}).get("permissions", {}).get("deny", [])})


def rendre_outil(projet, nom, etat):
    """Redonne un outil retiré par le profil, pour ce dossier, jusqu'à « couper »."""
    chemin = os.path.join(projet, ".claude", "settings.local.json")
    local = lire_json(chemin, {})
    refus = local.get("permissions", {}).get("deny", [])
    if nom not in refus:
        return False
    refus.remove(nom)
    ecrire_json(chemin, local)
    fiche = _fiche(etat, projet)
    fiche.setdefault("rendus", []).append(nom)
    fiche["reglages"] = [r for r in fiche.get("reglages", []) if r != ["permissions", "deny", nom]]
    return True


def reprendre_outil(projet, nom, etat):
    fiche = _fiche(etat, projet)
    fiche["rendus"] = [o for o in fiche.get("rendus", []) if o != nom]
    return bool(poser_reglages(projet, {"permissions": {"deny": [nom]}}, etat))


def versions_plugins(projet):
    """{nom court: version installée pour ce dossier, sinon pour l'utilisateur}."""
    d = lire_json(os.path.join(dossier_config(), "plugins", "installed_plugins.json"), {}) or {}
    versions = {}
    for ident, entrees in (d.get("plugins") or {}).items():
        ici = [e for e in entrees if e.get("projectPath") and _meme(e["projectPath"], projet)]
        choix = ici or [e for e in entrees if e.get("scope") == "user"]
        if choix and choix[-1].get("version") not in (None, "unknown"):
            versions[ident.split("@")[0]] = choix[-1]["version"]
    return versions


def plugins_versionnes(projet):
    versions = versions_plugins(projet)
    return [("%s %s" % (p, versions[p])) if p in versions else p for p in plugins_actifs(projet)]


def imposer(projet, noms, etat, c):
    """À chaque démarrage : repose modèle et effort du profil s'ils manquent dans le projet."""
    r = reglages_des_profils(noms, c)
    voulu = {k: r[k] for k in IMPOSES if k in r}
    return poser_reglages(projet, voulu, etat, c.get("anciennes_valeurs")) if voulu else []


def dossier_config():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def couches(projet):
    """Réglages du plus faible au plus fort : utilisateur, projet, local."""
    return [("utilisateur", lire_json(os.path.join(dossier_config(), "settings.json"), {}) or {}),
            ("projet", lire_json(os.path.join(projet, ".claude", "settings.json"), {}) or {}),
            ("local", lire_json(os.path.join(projet, ".claude", "settings.local.json"), {}) or {})]


def nom_modele(m):
    if isinstance(m, dict):
        m = m.get("id") or m.get("display_name") or m.get("name")
    return str(m) if m else ""


def famille(m):
    m = (m or "").lower()
    if m.startswith("opusplan"):
        return "opusplan"
    return next((k for k in ("fable", "opus", "sonnet", "haiku") if k in m), m)


def modele_effort(projet, entree):
    """Modèle et effort de la session qui démarre, avec leur source. Rien n'est inventé :
    sans réglage, on dit « défaut du compte »."""
    cs = couches(projet)
    modele, source = nom_modele(entree.get("model")), "session"
    if not modele and os.environ.get("ANTHROPIC_MODEL"):
        modele, source = os.environ["ANTHROPIC_MODEL"], "ANTHROPIC_MODEL"
    if not modele:
        for nom, r in reversed(cs):
            if r.get("model"):
                modele, source = str(r["model"]), "réglage " + nom
                break
    if not modele:
        modele, source = "", "par défaut du compte (Opus sur Max) si tu n'as pas choisi --model ou /model"
    effort, s_effort = os.environ.get("CLAUDE_CODE_EFFORT_LEVEL"), "CLAUDE_CODE_EFFORT_LEVEL"
    if not effort:
        fam = famille(modele) or "opus"
        for nom, r in reversed(cs):
            par_modele = [v.get("effortLevel") for k, v in (r.get("modelSettings") or {}).items()
                          if isinstance(v, dict) and v.get("effortLevel") and (k == modele or famille(k) == fam)]
            if par_modele:
                effort, s_effort = par_modele[0], "réglage %s (par modèle)" % nom
                break
            # au niveau utilisateur, effortLevel est ignoré pour les modèles 5.5 et suivants
            if r.get("effortLevel") and nom != "utilisateur":
                effort, s_effort = r["effortLevel"], "réglage " + nom
                break
    if not effort:
        effort, s_effort = "medium", "défaut du modèle"
    return modele, source, effort, s_effort


def plugins_actifs(projet):
    actifs = {}
    for _, r in couches(projet):
        for k, v in (r.get("enabledPlugins") or {}).items():
            actifs[k] = v is True
    return sorted(k.split("@")[0] for k, v in actifs.items() if v)


def conseiller(projet):
    """Conseiller (/advisor) actif pour ce dossier : modèle ou 'aucun'."""
    if os.environ.get("CLAUDE_CODE_DISABLE_ADVISOR_TOOL"):
        return "coupé"
    for _, r in reversed(couches(projet)):
        if "advisorModel" in r:
            m = str(r["advisorModel"] or "")
            return m if m.lower() not in ("", "off", "none") else "aucun"
    return "aucun"


def mcp_actifs(projet):
    """Serveurs MCP chargés dans ce dossier : utilisateur et local (.claude.json de la config), projet (.mcp.json),
    moins ceux coupés par disabledMcpjsonServers."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    cj = lire_json(os.path.join(base, ".claude.json") if base else os.path.join(os.path.expanduser("~"), ".claude.json"), {}) or {}
    noms = set((cj.get("mcpServers") or {}).keys())
    for chemin, fiche in (cj.get("projects") or {}).items():
        if isinstance(fiche, dict) and cle(chemin) == cle(projet):
            noms |= set((fiche.get("mcpServers") or {}).keys())
    coupes = set()
    for _, r in couches(projet):
        coupes |= set(r.get("disabledMcpjsonServers") or [])
    noms |= set((lire_json(os.path.join(projet, ".mcp.json"), {}) or {}).get("mcpServers", {}).keys()) - coupes
    for chemin, fiche in (cj.get("projects") or {}).items():
        if isinstance(fiche, dict) and cle(chemin) == cle(projet):
            noms -= set(fiche.get("disabledMcpServers") or [])
    return sorted(noms)


def session_distante():
    """Session pilotée à distance : pont Remote Control, app de bureau, ou serveur `claude remote-control` du terminal
    (entrypoint sdk-cli, constaté le 08/12/2026 : sans pont ni claude-desktop, d'où un bandeau jamais montré)."""
    ep = os.environ.get("CLAUDE_CODE_ENTRYPOINT") or ""
    return bool(os.environ.get("CLAUDE_CODE_BRIDGE_SESSION_ID")) or ep.startswith("claude-desktop") or ep == "sdk-cli"


def bandeau(projet, entree, noms, c, poses_maintenant=(), avant=None, carte=None):
    """(ligne pour Adrien, contexte pour le modèle ou '') ; contexte seulement en cas d'écart ou à distance.
    avant : modèle et effort lus AVANT d'écrire les réglages (la session en cours a démarré avec eux)."""
    modele, src_m, effort, src_e = avant or modele_effort(projet, entree)
    v_modele, v_effort = cible(noms, c)
    v_effort = effort_du_sujet(projet, c) or v_effort
    config = os.path.basename(os.path.normpath(dossier_config()))
    distance = session_distante()
    ligne = "Aiguilleur : modèle %s, effort %s (%s), conseiller %s, profil %s, plugins : %s, MCP : %s, config %s%s." % (
        "%s (%s)" % (modele, src_m) if modele else src_m, effort, src_e, conseiller(projet), "+".join(noms) or "aucun",
        ", ".join(plugins_versionnes(projet)) or "aucun", ", ".join(mcp_actifs(projet)) or "aucun",
        config, ", Remote Control" if distance else "")
    ecarts = []
    if v_modele and famille(modele) != famille(v_modele):
        ecarts.append("le profil demande le modèle %s : %s" % (v_modele, (
            "le démarrage ne dit pas le modèle de la session ; si /model n'affiche pas %s, tape /model %s" % (v_modele, v_modele)
            if not modele else "tape /model %s" % v_modele)))
    if v_effort and effort != v_effort:
        ecarts.append("le profil demande l'effort %s : tape /effort %s" % (v_effort, v_effort))
    v_conseil = cible_conseiller(noms, c)
    if v_conseil and famille(conseiller(projet)) != famille(v_conseil):
        ecarts.append("le profil demande le conseiller %s : tape /advisor %s" % (v_conseil, v_conseil))
    coupes = [p for p in poses_maintenant if p.startswith("coupé:")]
    if coupes:
        ecarts.append("hors profil, coupé pour ce dossier dès la prochaine session : %s (« active X » pour en garder un)"
                      % ", ".join(p[6:] for p in coupes))
    if any(p.startswith(("model", "effortLevel", "advisorModel")) for p in poses_maintenant):
        ecarts.append("réglage posé à l'instant, il vaut dès la prochaine session")
    retires = [p[5:] for p in poses_maintenant if p.startswith("deny=")]
    if retires:
        ecarts.append("outils retirés pour alléger le contexte dès la prochaine session : %s (« active X » pour en "
                      "reprendre un)" % ", ".join(retires))
    if any(p.startswith("disableClaudeAiConnectors") for p in poses_maintenant):
        ecarts.append("connecteurs claude.ai (Gmail, Drive, Docs...) coupés pour ce dossier dès la prochaine session "
                      "(terminal ; l'app de bureau les garde)")
    retard = retard_passation(projet)
    if retard and retard[1]:
        ecarts.append("passation en retard : %d commit(s) depuis la dernière mise à jour de %s, la faire avant de "
                      "commencer" % (len(retard[1]), retard[0]))
    if carte is not None:
        carte.update(titre=os.path.basename(os.path.abspath(projet)).replace("_", " · ").upper(),
                     modele=(modele[:1].upper() + modele[1:]) if modele else "Modèle inconnu", effort=effort or "",
                     detail="conseiller %s · profil %s" % (conseiller(projet), " + ".join(noms) or "aucun"),
                     puces=plugins_versionnes(projet) + ["MCP " + m for m in mcp_actifs(projet)], ecarts=list(ecarts))
    c_actif = conseiller(projet)
    if effort in ("xhigh", "max"):
        mode = "code subtil (%s)" % effort
    elif c_actif not in ("aucun", "coupé"):
        mode = "grande tâche (conseiller %s)" % c_actif
    else:
        mode = "courant"
    if src_e != "CLAUDE_CODE_EFFORT_LEVEL":
        # le hook de démarrage ne reçoit pas l'effort réel (ni --effort, ni le choix de l'app) : estimation
        ligne += " Effort estimé d'après les réglages ; le réel : ligne d'état ou tableau de bord."
    ligne += (" Outils : « active blender » ou « coupe X » à Claude (skill outils)."
              " Mode %s. Bascule : code subtil (calculs, collisions, équilibrage) /effort xhigh ; "
              "longue tâche à enjeu (DA, architecture) /advisor opus ; retour /effort %s et /advisor off."
              % (mode, v_effort or "medium"))
    if ecarts:
        ligne += " ÉCART : " + " ; ".join(ecarts) + "."
    contexte = ""
    # l'app de bureau et le serveur terminal n'affichent pas le systemMessage des hooks : le modèle le dit
    if ecarts or distance:
        contexte = (ligne + " Dis cette ligne à Adrien en une phrase au début de ta première réponse"
                    + (", et propose la commande." if ecarts else "."))
    return ligne, contexte


def journal_session(entree):
    """Résumé d'une session lu dans son transcript (0 jeton) : jetons, modèles, durée, passation."""
    vus, modeles = set(), {}
    t = {"entree": 0, "cache_ecrit": 0, "cache_lu": 0, "sortie": 0}
    debut = fin = None
    passation, contexte_fin = False, 0
    conseil_ids, conseil = set(), {"jetons": 0, "modeles": {}}
    contexte_debut = None
    outils = []
    chemin = entree.get("transcript_path")
    if chemin and os.path.exists(chemin):
        with open(chemin, encoding="utf-8", errors="replace") as f:
            for l in f:
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                ts = d.get("timestamp")
                if ts:
                    debut = debut or ts
                    fin = ts
                m = d.get("message") if isinstance(d.get("message"), dict) else {}
                for bloc in m.get("content") or []:
                    if isinstance(bloc, dict) and bloc.get("type") == "server_tool_use" and bloc.get("name") == "advisor":
                        if bloc.get("id") not in conseil_ids:
                            conseil_ids.add(bloc.get("id"))
                    if isinstance(bloc, dict) and bloc.get("type") == "tool_use":
                        e = json.dumps(bloc.get("input") or {}, ensure_ascii=False).lower()
                        if "passation" in e and (bloc.get("name") in ("Skill", "Edit", "Write", "MultiEdit")):
                            passation = True
                        cmd = (bloc.get("input") or {}).get("command") if isinstance(bloc.get("input"), dict) else None
                        if isinstance(cmd, str) and "outils.py" in cmd:
                            import re as _re
                            mo = _re.search(r"outils\.py\"?\s+(activer|couper|profil)\s+([^\n&|;]+)", cmd)
                            if mo:
                                outils.append("%s %s" % (mo.group(1), mo.group(2).strip()))
                if d.get("type") != "assistant" or not m.get("usage") or m.get("id") in vus:
                    continue
                vus.add(m.get("id"))
                u = m["usage"]
                for it in u.get("iterations") or []:
                    if isinstance(it, dict) and it.get("type") == "advisor_message":
                        fam_c = famille(it.get("model"))
                        conseil["jetons"] += sum(it.get(k, 0) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                                               "cache_read_input_tokens", "output_tokens"))
                        conseil["modeles"][fam_c] = conseil["modeles"].get(fam_c, 0) + 1
                for k, src in (("entree", "input_tokens"), ("cache_ecrit", "cache_creation_input_tokens"),
                               ("cache_lu", "cache_read_input_tokens"), ("sortie", "output_tokens")):
                    t[k] += u.get(src, 0) or 0
                fam = famille(m.get("model"))
                modeles[fam] = modeles.get(fam, 0) + 1
                contexte_fin = sum(u.get(k, 0) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                if contexte_debut is None:
                    premiere = next((it for it in (u.get("iterations") or [])
                                     if isinstance(it, dict) and it.get("type") == "message"), None)
                    src = premiere or u  # avec le conseiller, le 1er message additionne plusieurs passages
                    contexte_debut = sum(src.get(k, 0) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                                       "cache_read_input_tokens"))
    duree = None
    try:
        from datetime import datetime
        f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
        duree = round((f(fin) - f(debut)).total_seconds() / 60, 1)
    except Exception:
        pass
    return {"session": entree.get("session_id"), "projet": entree.get("cwd"), "debut": debut, "fin": fin,
            "duree_min": duree, "fin_par": entree.get("reason"), "appels": len(vus), "modeles": modeles,
            "jetons": t, "contexte_debut": contexte_debut or 0, "contexte_fin": contexte_fin, "passation": passation,
            "passation_retard": _retard_nb(entree.get("cwd")),
            "outils": outils, "conseiller": {"appels": len(conseil_ids), "jetons": conseil["jetons"], "modeles": conseil["modeles"]},
            "config": os.path.basename(os.path.normpath(dossier_config())),
            "remote_control": session_distante(), "entrypoint": os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "?"}


def _retard_nb(projet):
    """Commits non couverts par la passation à la fin de la session (None : pas de passation suivie)."""
    try:
        r = retard_passation(projet) if projet else None
    except Exception:
        r = None
    return len(r[1]) if r else None


def ecrire_journal(ligne, projet=None):
    """Une ligne JSON par session : ~/.aiguilleur/journal.jsonl, et dans le projet s'il en a un."""
    cibles = [os.path.join(dossier_etat(), "journal.jsonl")]
    if projet and os.path.isdir(os.path.join(projet, ".claude")):
        cibles.append(os.path.join(projet, ".claude", "aiguilleur", "sessions.jsonl"))
        _exclure_de_git(projet, [".claude/aiguilleur/"])
    for c in cibles:
        os.makedirs(os.path.dirname(c), exist_ok=True)
        with open(c, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    return cibles


def hors_profil(projet, noms, c, etat):
    """Plugins activés au niveau utilisateur et serveurs MCP utilisateur qui ne font pas partie du socle ni des
    profils du dossier, et que le projet n'a pas choisis lui-même : ce qu'il faut couper pour un contexte léger."""
    plugins, mcp = outils_des_profils(noms, c)
    sans = set(x for n in noms for x in c.get("profils", {}).get(n, {}).get("sans", []))
    garder = (set(plugins) | set(c.get("socle", []))) - sans
    cs = couches(projet)
    utilisateur = cs[0][1].get("enabledPlugins") or {}
    choisis = set((cs[1][1].get("enabledPlugins") or {}).keys()) | set((cs[2][1].get("enabledPlugins") or {}).keys())
    p_out = sorted(k for k, v in utilisateur.items() if v is True and k not in garder and k not in choisis)
    fiche = etat.get(cle(projet), {})
    cj = lire_json(chemin_claude_json(), {}) or {}
    deja = set(_fiche_cj(dict(cj), projet).get("disabledMcpServers") or [])
    m_out = sorted(n for n in mcp_hors_projet(projet)
                   if n not in mcp and n not in deja and n not in fiche.get("mcp_gardes", []))
    return p_out, m_out


def nettoyer(projet, noms, etat, c):
    """Coupe pour ce dossier ce qui est hors profil (réversible : restaurer.cmd ou outils activer)."""
    p_out, m_out = hors_profil(projet, noms, c, etat)
    faits = []
    for p in p_out:
        if couper_plugin(projet, p, etat):
            faits.append(p.split("@")[0])
    for m in m_out:
        if couper_mcp(projet, m, etat):
            faits.append("mcp:" + m)
    return faits


# --- Passation automatique -------------------------------------------------------------------------

PASSATIONS = ("00_lire/passation.md", "docs/passation.md", "PASSATION.md", "docs/PASSATION.md", "passation.md")


def git(projet, *args):
    """Sortie de git dans le projet, ou None (pas de git, pas un dépôt, délai dépassé)."""
    try:
        r = subprocess.run(["git", "-C", projet] + list(args), capture_output=True, timeout=8,
                           encoding="utf-8", errors="replace")
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def fichier_passation(projet):
    """Chemin relatif de la passation du projet, ou None. AIGUILLEUR_PASSATION : autre chemin, ou 0 pour couper."""
    choix = os.environ.get("AIGUILLEUR_PASSATION")
    if choix == "0":
        return None
    for rel in ([choix] if choix else PASSATIONS):
        if os.path.isfile(os.path.join(projet, rel)):
            return rel.replace("\\", "/")
    return None


def retard_passation(projet):
    """Commits faits depuis le dernier commit qui touche la passation : (fichier, [« sha sujet »], modifiée non committée).
    None si le projet n'a pas de passation suivie par git."""
    rel = fichier_passation(projet)
    if not rel:
        return None
    derniere = (git(projet, "log", "-1", "--format=%H", "--", rel) or "").strip()
    if not derniere:
        return None
    log = git(projet, "log", "--no-merges", "--format=%h %s", "-n", "30", derniere + "..HEAD")
    if log is None:
        return None
    commits = [l.strip() for l in log.splitlines() if l.strip()]
    sale = bool((git(projet, "status", "--porcelain", "--", rel) or "").strip())
    return rel, commits, sale


def demande_passation(projet):
    """Texte qui demande la passation au modèle, ou '' si elle est à jour."""
    r = retard_passation(projet)
    if not r or not r[1]:
        return ""
    rel, commits, sale = r
    liste = " ; ".join(commits[:8]) + (" ; ..." if len(commits) > 8 else "")
    texte = ("Passation automatique (aiguilleur) : %d commit(s) depuis la dernière mise à jour de %s (%s). "
             % (len(commits), rel, liste))
    if sale:
        texte += "Elle est modifiée mais pas committée : relis-la, complète-la si besoin et committe-la. "
    else:
        texte += ("Mets-la à jour maintenant : date en tête, ce qui est fait, ce qui reste, prochaine étape, "
                  "2 Ko au plus, sans recopier l'historique ; puis committe-la seule. ")
    try:
        taille = os.path.getsize(os.path.join(projet, rel))
    except OSError:
        taille = 0
    if taille > 2048:
        texte += ("Elle fait %.1f Ko pour 2 Ko visés : condense-la (garde le fait, le reste, la prochaine étape ; "
                  "déplace le détail dans un document de docs/). " % (taille / 1024))
    texte += ("Si ces commits ne changent rien d'utile pour la session suivante, ajoute une ligne datée qui le dit "
              "et committe. Ensuite, finis ta réponse en une phrase.")
    return texte
