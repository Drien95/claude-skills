#!/usr/bin/env python3
"""Coupe-sorties (PreToolUse sur Bash). Repris du projet GMod (R002), 01/12/2026.

Entoure la commande : sa sortie complète part dans un fichier, puis resume_sortie.py n'affiche
que le début, les lignes d'erreur et la fin quand elle dépasse RESUME_SEUIL (6 000 caractères).
Le code de retour de la commande est conservé.
Fichiers : <CLAUDE_CONFIG_DIR ou ~/.claude>/econome/sorties/ (hors des dépôts : rien à commiter),
les 200 plus récents sont gardés.

Pas d'emballage si : commande lancée en arrière-plan, commande qui commence par "#brut",
qui contient déjà "| head" ou "| tail", COUPE_SORTIES=0, ou mode auto (voir ci-dessous).

Mode auto : le classifieur contrôle la commande écrite par Claude, pas celle que renvoie un hook ;
une réécriture sans décision de permission est refusée (« a hook changed this call's input after
auto mode reviewed it », doc Claude Code, hooks, updatedInput in auto mode). On ne réécrit donc pas
quand permission_mode vaut "auto" (COUPE_SORTIES_AUTO=1 pour le forcer). Répondre "allow" à la place
sauterait le contrôle du classifieur : exclu.
"""
import os
import shlex
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
GARDER = 200


def a_emballer(entree):
    c = (entree.get("command") or "").strip()
    if not c or os.environ.get("COUPE_SORTIES") == "0" or entree.get("run_in_background"):
        return False
    if c.startswith("#brut"):
        return False
    return not any(m in c for m in ("| head", "| tail", "|head", "|tail"))


def dossier_sorties():
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    d = os.path.join(base, "econome", "sorties")
    os.makedirs(d, exist_ok=True)
    try:
        vieux = sorted(os.listdir(d))[:-GARDER]
        for nom in vieux:
            os.remove(os.path.join(d, nom))
    except OSError:
        pass
    return d.replace("\\", "/")


def main():
    ev = commun.lire_evenement()
    if ev.get("tool_name") != "Bash":
        return 0
    entree = dict(ev.get("tool_input") or {})
    if ev.get("permission_mode") == "auto" and os.environ.get("COUPE_SORTIES_AUTO") != "1":
        return 0
    if not a_emballer(entree):
        return 0
    fichier = "%s/%s-%d.log" % (dossier_sorties(), time.strftime("%Y%m%d-%H%M%S"), os.getpid())
    q = shlex.quote
    py = (sys.executable or "python").replace("\\", "/")
    resume = "%s %s %s" % (q(py), q(ICI + "/resume_sortie.py"), q(fichier))
    # - Piège EXIT : le résumé s'affiche même si la commande sort par "exit" ou "set -e"
    #   (sinon Claude ne voit rien, seulement le code de retour).
    # - Le piège n'est retiré que s'il est encore le nôtre : un trap EXIT posé par la commande reste.
    # - Fin par "( exit $__rc )" et non "exit" : Claude Code enchaîne "eval <commande> && pwd -P"
    #   pour retenir le dossier courant ; un "exit" final sautait ce pwd (cd jamais retenu).
    entree["command"] = (
        "exec 8>&1 9>&2\n"
        "trap '__rc=$?; trap - EXIT; exec 1>&8 2>&9; %s; exit $__rc' EXIT\n"
        "__eco_trap=$(trap -p EXIT)\n"
        "{\n%s\n} > %s 2>&1\n__rc=$?\n"
        "[ \"$(trap -p EXIT)\" != \"$__eco_trap\" ] || trap - EXIT\n"
        "exec 8>&- 9>&-\n"
        "%s\n( exit $__rc )"
        % (resume.replace("'", "'\\''"), entree["command"], q(fichier), resume))
    return commun.remplacer_entree(entree)


if __name__ == "__main__":
    sys.exit(main())
