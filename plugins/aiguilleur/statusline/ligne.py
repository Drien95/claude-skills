"""Ligne d'état de l'aiguilleur (0 jeton : elle tourne sur le PC, mise à jour en continu).

Exemple :
  Sonnet 5.5 · high · conseiller aucun · contexte 34 % (68k) · ~1,20 $ (≈1,10 €) · 5 h 42 % (fin 18:00) · semaine 71 % !
  · sous-agents 2 · sessions 3 · cli .claude-gmod

Lit le JSON que Claude Code envoie (modèle, effort, contexte, coût, forfait), le conseiller dans les réglages,
les sous-agents dans le transcript (lecture incrémentale), les sessions ouvertes (transcripts écrits il y a
moins de 15 min). Une ligne d'état déjà installée avant (celle de builds-evo) est gardée en 1re ligne.
Installation : python installer.py (voir ce fichier). Euros : AIGUILLEUR_EUR_PAR_USD (défaut 0,86, à revoir).
"""
import json
import os
import subprocess
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))

FENETRE_SESSIONS = 15 * 60


def virgule(x, n=2):
    return ("%.*f" % (n, x)).replace(".", ",")


def alerte(v):
    return " !!" if v >= 90 else (" !" if v >= 70 else "")


def sous_agents(transcript):
    """Agent/Task lancés dans la session ; cache par session (taille lue, total) pour ne relire que la fin."""
    if not transcript or not os.path.exists(transcript):
        return 0
    import aiguilleur_lib as A
    cache_f = os.path.join(A.dossier_etat(), "ligne_cache.json")
    cache = A.lire_json(cache_f, {}) or {}
    c = cache.get(transcript) or {"pos": 0, "n": 0}
    taille = os.path.getsize(transcript)
    if taille < c["pos"]:
        c = {"pos": 0, "n": 0}
    if taille > c["pos"]:
        with open(transcript, "rb") as f:
            f.seek(c["pos"])
            bloc = f.read()
        fin = bloc.rfind(b"\n") + 1
        for l in bloc[:fin].splitlines():
            if b'"tool_use"' not in l:
                continue
            try:
                d = json.loads(l)
            except ValueError:
                continue
            for b in ((d.get("message") or {}).get("content") or []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task"):
                    c["n"] += 1
        c["pos"] += fin
        cache = {k: v for k, v in cache.items() if os.path.exists(k)}
        cache[transcript] = c
        try:
            A.ecrire_json(cache_f, cache)
        except OSError:
            pass
    return c["n"]


def sessions_ouvertes():
    """Transcripts écrits depuis moins de 15 min, dans toutes les configs connues (.claude, .claude-gmod...)."""
    maison = os.path.expanduser("~")
    bases = {os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(maison, ".claude")}
    try:
        bases |= {os.path.join(maison, d) for d in os.listdir(maison) if d.startswith(".claude")}
    except OSError:
        pass
    n, seuil = 0, time.time() - FENETRE_SESSIONS
    for b in bases:
        p = os.path.join(b, "projects")
        try:
            for dossier in os.scandir(p):
                if dossier.is_dir():
                    for f in os.scandir(dossier.path):
                        if f.name.endswith(".jsonl") and f.stat().st_mtime >= seuil:
                            n += 1
        except OSError:
            continue
    return n


def ligne(entree):
    import aiguilleur_lib as A
    projet = (entree.get("workspace") or {}).get("project_dir") or entree.get("cwd") or os.getcwd()
    m = []
    m.append((entree.get("model") or {}).get("display_name") or (entree.get("model") or {}).get("id") or "?")
    eff = (entree.get("effort") or {}).get("level")
    if eff:
        m.append(eff)
    try:
        m.append("conseiller " + A.conseiller(projet))
    except Exception:
        pass
    ctx = entree.get("context_window") or {}
    pct, tok = ctx.get("used_percentage"), ctx.get("total_input_tokens")
    if pct is not None or tok:
        m.append("contexte %s%s" % ("%d %%" % round(pct) if pct is not None else "?",
                                    " (%dk)" % round(tok / 1000) if tok else ""))
    cout = (entree.get("cost") or {}).get("total_cost_usd")
    if isinstance(cout, (int, float)):
        taux = float(os.environ.get("AIGUILLEUR_EUR_PAR_USD", "0.86"))
        m.append("~%s $ (≈%s €) éq. API" % (virgule(cout), virgule(cout * taux)))
    rl = entree.get("rate_limits") or {}
    for cle, nom in (("five_hour", "5 h"), ("seven_day", "semaine")):
        v = (rl.get(cle) or {}).get("used_percentage")
        if isinstance(v, (int, float)):
            t = "%s %d %%%s" % (nom, round(v), alerte(v))
            fin = (rl.get(cle) or {}).get("resets_at")
            if cle == "five_hour" and isinstance(fin, (int, float)):
                t += " (fin %s)" % time.strftime("%H:%M", time.localtime(fin))
            m.append(t)
    m.append("sous-agents %d" % sous_agents(entree.get("transcript_path")))
    m.append("sessions %d" % sessions_ouvertes())
    entree_cc = os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "?"
    config = os.path.basename(os.path.normpath(A.dossier_config()))
    m.append("%s %s%s" % (entree_cc, config, " RC" if os.environ.get("CLAUDE_CODE_BRIDGE_SESSION_ID") else ""))
    return " · ".join(m)


def sans_doublons(avant, entree):
    """Retire de la ligne d'avant ce que la nôtre affiche déjà (modèle, contexte, coût) ; '' s'il ne reste rien."""
    modele = (entree.get("model") or {})
    noms = {x for x in (modele.get("display_name"), modele.get("id")) if x}
    gardes = []
    for l in avant.splitlines():
        morceaux = [m for m in l.split(" · ") if m.strip() and m.strip() not in noms
                    and not m.strip().startswith("contexte ") and "éq. API" not in m]
        if morceaux:
            gardes.append(" · ".join(morceaux))
    return "\n".join(gardes)


def precedente(brut):
    """Sortie de la ligne d'état installée avant l'aiguilleur (builds-evo), gardée telle quelle.
    Un échec est écrit sur stderr (Claude Code ne l'affiche pas) pour pouvoir le diagnostiquer."""
    import aiguilleur_lib as A
    base = os.path.normcase(os.path.normpath(A.dossier_config()))
    lignes = A.lire_json(os.path.join(A.dossier_etat(), "lignes.json"), {}) or {}
    cmd = (lignes.get(base) or {}).get("command")
    if not cmd:
        if lignes:
            sys.stderr.write("ligne d'avant : aucune pour %s (connues : %s)\n" % (base, ", ".join(lignes)))
        return ""
    try:
        import shlex
        # sans cmd.exe : ses règles de guillemets cassent « "python.exe" "script.py" » sous Windows
        args = [a.strip('"') for a in shlex.split(cmd, posix=(os.name != "nt"))]
        r = subprocess.run(args, input=brut, capture_output=True, timeout=10)
    except Exception as e:
        sys.stderr.write("ligne d'avant : %r\n" % e)
        return ""
    if r.returncode != 0 or not r.stdout.strip():
        sys.stderr.write("ligne d'avant : code %s, %s\n" % (r.returncode, r.stderr.decode("utf-8", "replace")[-500:]))
    try:
        return r.stdout.decode("utf-8").strip()
    except UnicodeDecodeError:  # ligne d'avant écrite dans l'encodage de la console Windows
        return r.stdout.decode("cp1252", errors="replace").strip()


def main():
    brut = sys.stdin.buffer.read()
    try:
        entree = json.loads(brut.decode("utf-8", errors="replace") or "{}")
    except ValueError:
        entree = {}
    try:
        texte = ligne(entree)
    except Exception as e:  # une ligne d'état ne doit jamais planter
        texte = "aiguilleur : %s" % e
    avant = precedente(brut)
    if avant:
        avant = sans_doublons(avant, entree)
    sys.stdout.buffer.write(((avant + "\n") if avant else "").encode("utf-8") + texte.encode("utf-8"))


if __name__ == "__main__":
    main()
