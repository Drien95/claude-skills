"""Faux `claude` pour les tests : simule plugin list/enable/disable/install, mcp add/get/remove."""
import json, os, sys
f = os.environ["FAUX_ETAT"]
e = json.load(open(f))
a = sys.argv[1:]
e["appels"].append({"args": a, "cwd": os.getcwd()})
code = 0
if a[:2] == ["plugin", "list"]:
    print(json.dumps(e["plugins"]))
elif a[:2] in (["plugin", "enable"], ["plugin", "disable"]):
    for p in e["plugins"]:
        if p["id"] == a[2]:
            p["enabled"] = a[1] == "enable"
elif a[:2] == ["plugin", "install"]:
    e["plugins"].append({"id": a[2], "scope": "user", "enabled": True})
elif a[:2] == ["plugin", "marketplace"]:
    pass
elif a[:2] == ["plugin", "uninstall"]:
    e["plugins"] = [p for p in e["plugins"] if p["id"] != a[2]]
elif a[:2] == ["mcp", "get"]:
    code = 0 if (a[2] in e["mcp"].get("user", {}) or a[2] in e["mcp"].get("local:" + os.getcwd(), {})) else 1
elif a[:2] == ["mcp", "add"]:
    # comme le vrai claude : nom avant les options, -e variadique
    nom = a[2]
    if nom.startswith("-"):
        print("Invalid environment variable format"); sys.exit(1)
    scope = a[a.index("-s") + 1]
    fin = a.index("--")
    env = dict(x.split("=", 1) for x in a[a.index("-s") + 2:fin] if x != "-e")
    cmd = a[fin + 1]; args = a[fin + 2:]
    cle = scope if scope == "user" else "local:" + os.getcwd()
    d = {"command": cmd, "args": args}
    if env: d["env"] = env
    e["mcp"].setdefault(cle, {})[nom] = d
    if scope == "user":
        cj = json.load(open(e["claude_json"])); cj.setdefault("mcpServers", {})[nom] = d; json.dump(cj, open(e["claude_json"], "w"))
elif a[:2] == ["mcp", "remove"]:
    scope = a[a.index("-s") + 1]
    cle = scope if scope == "user" else "local:" + os.getcwd()
    e["mcp"].get(cle, {}).pop(a[2], None)
    if scope == "user":
        cj = json.load(open(e["claude_json"])); cj.get("mcpServers", {}).pop(a[2], None); json.dump(cj, open(e["claude_json"], "w"))
json.dump(e, open(f, "w"))
sys.exit(code)
