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


def activer_mcp(projet, nom, etat, cat):
    """Ajoute le serveur au niveau local du projet (dans ~/.claude.json, rien dans le dépôt)."""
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


def poser_reglages(projet, reglages, etat):
    """Pose des réglages (effortLevel, env...) seulement s'ils manquent partout dans le projet."""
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
                if k in partage.get(cle_r, {}) or k in local.get(cle_r, {}):
                    continue
                local.setdefault(cle_r, {})[k] = v
                fiche["reglages"].append([cle_r, k])
                poses.append("%s=%s" % (k, v))
        elif cle_r not in partage and cle_r not in local:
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
        if len(r) == 2:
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
    reglages = dict(c.get("reglages_communs", {}))
    for n in noms:
        for k, v in c.get("profils", {}).get(n, {}).get("reglages", {}).items():
            if isinstance(v, dict):
                reglages.setdefault(k, {}).update(v)
            else:
                reglages[k] = v
    faits += poser_reglages(projet, reglages, etat)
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
