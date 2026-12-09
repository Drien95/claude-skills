# claude-skills : consignes pour Claude

Repo privé d'Adrien : catalogue de plugins Claude Code (`.claude-plugin/marketplace.json`), un dossier par plugin dans `plugins/`. Adrien écrit en français : réponds en français.

- Ne jamais commit sur `main` : branche + PR, Adrien merge (voir CONTRIBUTING.md).
- Toute modification d'un plugin : ligne dans `CHANGELOG.md` sous « Non publié ».
- Versions : `plugin.json` et l'entrée du `marketplace.json` toujours égales (monter `plugin.json`, puis `python 40_outils/derives.py`), et montées (au moins le patch) à chaque PR qui touche un plugin : le cache des plugins est rangé par version, sans montée les fils gardent l'ancien code.
- `SKILL.md` = une page ; le détail dans `references/`. Ne pas renuméroter les fiches 01 à 21 (elles se citent par numéro).
- Un hook = un script Python (bibliothèque standard, Windows) + ses tests dans `50_tests/`.
- Avant chaque push : `python 40_outils/ci_locale.py` (les étapes de `ci.toml`, les mêmes que la CI GitHub ; le hook `pre-push` la lance, `derives.py --installer` le pose). Fils cloud : le hook n'y tourne pas, la lancer à la main. Avant une PR : aussi `claude plugin validate plugins/builds-evo`.
- Ouvrir une PR : `python 40_outils/pr.py "titre" --corps corps.md --login Drien95 ...` fait tout en un appel (main fusionné, CI locale, commit, push, PR, assignation, attente de la CI, verdict PRÊTE ou PAS PRÊTE). `--a-jour` seul fusionne main : les fichiers générés en conflit sont régénérés (`[fusion]` de `ci.toml`).
- Messages de commit : `type(sujet): résumé`, 100 caractères au plus (norme `econome:norme-git`) ; le hook `commit-msg` refuse le reste et la CI contrôle les commits de la PR.
- Une PR change `CHANGELOG.md` ou ajoute un fragment `changelog.d/` quand elle touche un plugin ; `40_outils/pr.py` écrit le fragment seul s'il manque (où `ci.toml` l'exige).
- Pas de secret ni de clé d'API.
