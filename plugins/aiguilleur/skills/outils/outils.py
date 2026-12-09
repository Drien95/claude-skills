"""Outils à la demande pour le projet courant.

  python outils.py liste
  python outils.py activer <nom> [<nom>...]
  python outils.py couper  <nom> [<nom>...]
  python outils.py profil  <profil> [<profil>...]
  python outils.py nettoyer      (coupe ici ce qui est hors profil : plugins et serveurs MCP utilisateur)

<nom> : nom court de plugin (builds-evo), identifiant complet (builds-evo@drien95)
ou serveur MCP (mcp:blender ou blender).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import aiguilleur_lib as A  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def projet():
    return os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def resoudre(nom, c, cat):
    """Renvoie ('plugin', id) ou ('mcp', nom)."""
    if nom.startswith("mcp:"):
        return "mcp", nom[4:]
    retirable = [o for o in A.outils_retirables(c) if o.lower() == nom.lower()]
    if retirable:
        return "outil", retirable[0]
    connus = [k for k in c.get("catalogue", {}) if not k.startswith("mcp:")] + list(c.get("socle", []))
    for p in c.get("profils", {}).values():
        connus += [x for x in p.get("plugins", []) if x not in connus]
    if "@" in nom:
        return "plugin", nom
    trouves = [k for k in connus if k.split("@")[0] == nom]
    if len(trouves) == 1:
        return "plugin", trouves[0]
    if nom in cat or nom in A.mcp_hors_projet(projet()):
        return "mcp", nom
    raise SystemExit("Inconnu : %s. Lance `liste` pour voir le catalogue." % nom)


def liste(c, cat, etat):
    fiche = etat.get(A.cle(projet()), {})
    actifs = A.lire_json(os.path.join(projet(), ".claude", "settings.local.json"), {}).get("enabledPlugins", {})
    print("Projet : %s | profils : %s" % (projet(), "+".join(fiche.get("profils", [])) or "aucun"))
    print("Socle toujours actif : %s" % ", ".join(x.split("@")[0] for x in c.get("socle", [])))
    print("| Outil | Rôle | Ici |")
    print("|---|---|---|")
    for k, role in c.get("catalogue", {}).items():
        if k.startswith("mcp:"):
            ici = "oui" if k[4:] in fiche.get("mcp", []) else ("absent du catalogue MCP" if k[4:] not in cat else "non")
            print("| %s | %s | %s |" % (k, role, ici))
        else:
            ici = {True: "oui", False: "coupé"}.get(actifs.get(k), "socle" if k in c.get("socle", []) else "non")
            print("| %s | %s | %s |" % (k.split("@")[0], role, ici))
    print("| connecteurs claude.ai | Gmail, Drive, Docs, Sheets, Slides, Agenda | "
          "coupés par défaut ; pour une session : `set ENABLE_CLAUDEAI_MCP_SERVERS=true && claude` |")


def main(argv):
    if not argv or argv[0] not in ("liste", "activer", "couper", "profil", "nettoyer"):
        print(__doc__)
        return 2
    c, cat, etat = A.conf(), A.catalogue_mcp(), A.lire_etat()
    action, noms = argv[0], argv[1:]
    if action == "liste":
        liste(c, cat, etat)
        return 0
    if action == "nettoyer":
        noms_p = etat.get(A.cle(projet()), {}).get("profils") or A.choisir_profils(projet(), c)
        faits = A.nettoyer(projet(), noms_p, etat, c)
        A.ecrire_etat(etat)
        print("Coupé pour ce projet : %s" % (", ".join(faits) or "rien, tout est déjà dans le profil"))
        if faits:
            print("Pris en compte à la prochaine ouverture (plugins : /reload-plugins tout de suite).")
        return 0
    if not noms:
        print("Il manque le nom de l'outil.")
        return 2
    plugins, mcps, outils = [], [], []
    if action == "profil":
        inconnus = [n for n in noms if n not in c.get("profils", {})]
        if inconnus:
            print("Profils inconnus : %s. Connus : %s" % (", ".join(inconnus), ", ".join(c["profils"])))
            return 2
        faits, manquants = A.appliquer_profils(projet(), noms, etat, c, cat)
        plugins = [f for f in faits if not f.startswith("mcp:")]
        mcps = [f for f in faits if f.startswith("mcp:")]
        if manquants:
            print("Pas posés : %s" % ", ".join(manquants))
    else:
        for n in noms:
            genre, ident = resoudre(n, c, cat)
            if genre == "outil":
                if (A.rendre_outil if action == "activer" else A.reprendre_outil)(projet(), ident, etat):
                    outils.append(ident)
                continue
            if genre == "plugin" and action == "activer":
                installes = A.plugins_installes()
                if installes is not None and ident not in installes:
                    print("%s n'est pas installé : `claude plugin install %s --scope user`, puis `claude plugin "
                          "disable %s --scope user` pour qu'il reste coupé ailleurs." % (ident, ident, ident))
                    continue
            if genre == "plugin":
                fait = (A.activer_plugin if action == "activer" else A.couper_plugin)(projet(), ident, etat)
                if fait:
                    plugins.append(ident.split("@")[0])
            else:
                if action == "activer":
                    fait = A.activer_mcp(projet(), ident, etat, cat)
                else:
                    fait = A.couper_mcp(projet(), ident, etat)
                if fait:
                    mcps.append("mcp:" + ident)
    A.ecrire_etat(etat)
    verbe = "coupé" if action == "couper" else "activé"
    if not plugins and not mcps and not outils:
        print("Rien à faire : déjà dans cet état.")
        return 0
    print("%s pour ce projet : %s" % (verbe.capitalize(), ", ".join(plugins + mcps + outils)))
    if outils:
        print("Outils intégrés : pris en compte à la prochaine ouverture (claude --continue garde la conversation).")
    if plugins:
        print("Plugins : /reload-plugins pour les prendre en compte maintenant.")
    if mcps:
        print("Serveurs MCP : pris en compte à la prochaine ouverture (claude --continue garde la conversation).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
