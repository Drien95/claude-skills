"""Banc différentiel d'econome : sans hook, hook d'origine, hook corrigé.

Chaque commande est lancée comme Claude Code le fait : `eval <commande> && pwd -P >| <fichier cwd>`
(forme lue dans le binaire de Claude Code 2.1.337). On compare ce que Claude voit, le code de retour
et le dossier courant mémorisé pour la commande suivante.

Usage : python diff_econome.py <hooks origine> <hooks corrigé> <dossier de travail>
"""
import json
import os
import shlex
import subprocess
import sys
import tempfile

ORIG, NEUF, CWD = sys.argv[1], sys.argv[2], sys.argv[3]
CFG = tempfile.mkdtemp(prefix="eco cfg é ")  # espace et accent dans le chemin, comme un profil Windows
os.environ["CLAUDE_CONFIG_DIR"] = CFG

CORPUS = [
    # (nom, commande, doit rester identique à "sans hook" ?)
    ("ls", "ls", True),
    ("echo simple", "echo bonjour", True),
    ("sortie vide", "true", True),
    ("échec court", "ls /nexiste/pas", True),
    ("code 5", "sh -c 'exit 5'", True),
    ("guillemets simples", "echo 'a b' \"c d\"", True),
    ("apostrophe", "echo \"l'arbre\"", True),
    ("heredoc", "cat <<'FIN'\nligne 1\nligne 2\nFIN", True),
    ("variables", "X=3; echo $((X*2))", True),
    ("pipe", "printf 'a\\nb\\n' | sort -r", True),
    ("&& et ||", "false || echo repli && echo suite", True),
    ("accents utf-8", "echo 'éèà ç €'", True),
    ("stderr court", "echo err >&2", True),
    ("cd relatif", "cd plugins", True),
    ("cd puis ls", "cd plugins && ls", True),
    ("cd absolu", "cd /tmp", True),
    ("pushd", "pushd plugins >/dev/null && pwd", True),
    ("fonction", "f(){ echo dans f; }; f", True),
    ("sous-shell exit", "(exit 4); echo apres $?", True),
    ("trap utilisateur", "trap 'echo fin-utilisateur' EXIT; echo corps", True),
    ("accolade seule", "{ echo a; }\necho b", True),
    ("commentaire final", "echo x # commentaire", True),
    ("arrière-plan &", "sleep 0.1 & wait; echo ok", True),
    ("sortie 5999 car", "python3 -c \"print('x'*5998)\"", True),
    ("binaire", "head -c 300 /bin/ls | od -c | head -3", True),
    ("CRLF", "printf 'a\\r\\nb\\r\\n'", True),
    # longues : doivent être résumées
    ("git log --stat", "git log --stat", False),
    ("grep large", "grep -rn 'def ' plugins", False),
    ("fichier 20 Ko", "cat plugins/builds-evo/skills/effets-scene-lua/references/pieges-lua.md", False),
    ("JSON minifié", "python3 -c \"import json; print(json.dumps({'k'+str(i): 'v'*50 for i in range(2000)}))\"", False),
    ("erreur au milieu", "python3 -c \"[print('l', i) for i in range(500)]; print('Traceback: BOOM'); [print('l', i) for i in range(500)]\"", False),
    ("long puis exit 3", "seq 1 3000; exit 3", False),
    ("set -e et échec", "set -e; seq 1 3000; false; echo jamais", False),
    ("long puis cd", "seq 1 3000; cd plugins", False),
    ("long + trap utilisateur", "trap 'echo fin-utilisateur' EXIT; seq 1 3000", False),
]


def emballer(hooks, cmd):
    if hooks is None:
        return cmd
    ev = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}})
    p = subprocess.run([sys.executable, os.path.join(hooks, "coupe_sorties.py")], input=ev,
                       capture_output=True, text=True)
    if not p.stdout.strip():
        return cmd
    return json.loads(p.stdout)["hookSpecificOutput"]["updatedInput"]["command"]


def comme_claude_code(cmd):
    fcwd = tempfile.mktemp()
    script = "eval %s && pwd -P >| %s" % (shlex.quote(cmd), shlex.quote(fcwd))
    p = subprocess.run(["bash", "-c", script], cwd=CWD, capture_output=True)
    cwd = open(fcwd).read().strip() if os.path.exists(fcwd) else "(non mémorisé)"
    return (p.stdout + p.stderr).decode("utf-8", "replace"), p.returncode, cwd


def main():
    regressions = []
    print(f"{'cas':26} | sans hook: car rc cwd | origine: car rc cwd | corrigé: car rc cwd")
    for nom, cmd, identique in CORPUS:
        b = comme_claude_code(cmd)
        o = comme_claude_code(emballer(ORIG, cmd))
        n = comme_claude_code(emballer(NEUF, cmd))
        cw = lambda r: os.path.basename(r[2]) or r[2]
        print(f"{nom:26} | {len(b[0]):7} {b[1]:3} {cw(b):10} | {len(o[0]):7} {o[1]:3} {cw(o):10} | {len(n[0]):6} {n[1]:3} {cw(n):10}")
        pb = []
        if n[1] != b[1]:
            pb.append("code de retour %s au lieu de %s" % (n[1], b[1]))
        if n[2] != b[2]:
            pb.append("cwd %s au lieu de %s" % (n[2], b[2]))
        if identique and n[0] != b[0]:
            pb.append("sortie différente de sans hook")
        if not identique and len(n[0]) > 6500:
            pb.append("sortie longue non résumée (%d car)" % len(n[0]))
        if not identique and len(n[0]) == 0:
            pb.append("sortie vide")
        if "BOOM" in b[0] and "BOOM" not in n[0]:
            pb.append("ligne d'erreur perdue")
        if "fin-utilisateur" in b[0] and "fin-utilisateur" not in n[0]:
            pb.append("trap de l'utilisateur pas lancé")
        # régression = le corrigé fait pire que l'origine sur un point
        pire = [x for x in pb if not (
            ("cwd" in x and o[2] == n[2]) or ("code" in x and o[1] == n[1]) or
            ("différente" in x and o[0] == n[0]) or ("trap" in x and "fin-utilisateur" not in o[0]))]
        for x in pb:
            regressions.append((nom, x, "RÉGRESSION" if x in pire else "déjà dans l'origine"))
    print()
    if not regressions:
        print("Aucun écart avec l'exécution sans hook.")
    for nom, x, statut in regressions:
        print(f"[{statut}] {nom} : {x}")


main()
