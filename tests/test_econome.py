"""Tests du plugin econome (coupe-sorties, gardes de lecture, d'agents, de modèle et de contexte)."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

def trouver_bash():
    """Sous Windows, le bash de Git (celui de Claude Code), pas celui de WSL (System32)."""
    if os.name == "nt":
        git = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
        return str(git) if git.is_file() else None
    return shutil.which("bash")


BASH = trouver_bash()
HOOKS = Path(__file__).resolve().parents[1] / "plugins" / "econome" / "hooks"


def lancer(script, ev, **env):
    e = dict(os.environ)
    for k in ("COUPE_SORTIES", "AGENTS_CHERS_OK", "AGENTS_MAX", "MODELE_LIBRE", "GARDE_ALERTE", "GARDE_BLOCAGE",
              "LECTURE_MAX_KO", "MODELE_SEUIL", "GARDE_BASE"):
        e.pop(k, None)
    e.update(env)
    r = subprocess.run([sys.executable, str(HOOKS / script)], input=json.dumps(ev).encode("utf-8"),
                       capture_output=True, timeout=20, env=e)
    sortie = r.stdout.decode("utf-8").strip()
    return r.returncode, (json.loads(sortie)["hookSpecificOutput"] if sortie.startswith("{") else sortie), r.stderr.decode("utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.env = {"CLAUDE_CONFIG_DIR": str(self.tmp / "config")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def journal(self, contexte, depart=None):
        """Journal à 1 réponse (contexte) ou à 2 réponses (depart puis contexte)."""
        f = self.tmp / "t.jsonl"
        tailles = [contexte] if depart is None else [depart, contexte]
        f.write_text("".join(json.dumps({"message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": t - 10,
                                                               "cache_creation_input_tokens": 0}}}) + "\n"
                             for t in tailles), encoding="utf-8")
        return str(f)


class CoupeSorties(Base):
    def test_emballe_sans_decision_de_permission(self):
        rc, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": {"command": "ls", "description": "x"}}, **self.env)
        self.assertEqual(rc, 0)
        self.assertNotIn("permissionDecision", s)
        self.assertEqual(s["updatedInput"]["description"], "x")
        self.assertIn("resume_sortie.py", s["updatedInput"]["command"])
        self.assertIn("econome/sorties", s["updatedInput"]["command"])

    def test_mode_auto_ne_reecrit_pas(self):
        # le classifieur du mode auto refuse une commande changée par un hook sans décision de permission
        ev = {"tool_name": "Bash", "permission_mode": "auto", "tool_input": {"command": "ls"}}
        rc, s, _ = lancer("coupe_sorties.py", ev, **self.env)
        self.assertEqual((rc, s), (0, ""))
        for mode in ("default", "acceptEdits", "plan"):
            rc, s, _ = lancer("coupe_sorties.py", dict(ev, permission_mode=mode), **self.env)
            self.assertIn("updatedInput", s, mode)
        rc, s, _ = lancer("coupe_sorties.py", ev, **dict(self.env, COUPE_SORTIES_AUTO="1"))
        self.assertIn("updatedInput", s)

    def test_exceptions(self):
        for entree, env in (({"command": "#brut ls"}, {}), ({"command": "ls | head -3"}, {}),
                            ({"command": "ls", "run_in_background": True}, {}), ({"command": "ls"}, {"COUPE_SORTIES": "0"})):
            rc, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": entree}, **dict(self.env, **env))
            self.assertEqual((rc, s), (0, ""), entree)

    @unittest.skipUnless(BASH, "bash de Git absent")
    def test_commande_emballee_resume_et_garde_le_code(self):
        cmd = "python -c \"import sys; print('ligne\\n' * 3000); print('Traceback boom'); sys.exit(3)\""
        _, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": {"command": cmd}}, **self.env)
        r = subprocess.run([BASH, "-c", s["updatedInput"]["command"]], capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 3)
        out = r.stdout.decode("utf-8")
        self.assertLess(len(out), 6000)
        self.assertIn("Sortie complète", out)
        self.assertIn("Traceback boom", out)

    @unittest.skipUnless(BASH, "bash de Git absent")
    def test_exit_et_set_e_gardent_le_resume(self):
        for cmd, code in (("seq 1 3000; exit 3", 3), ("set -e; seq 1 3000; false; echo apres", 1)):
            _, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": {"command": cmd}}, **self.env)
            r = subprocess.run([BASH, "-c", s["updatedInput"]["command"]], capture_output=True, timeout=30)
            self.assertEqual(r.returncode, code, cmd)
            out = r.stdout.decode("utf-8")
            self.assertIn("Sortie complète", out, cmd)
            self.assertIn("3000", out, cmd)

    @unittest.skipUnless(BASH, "bash de Git absent")
    def test_comme_claude_code_cwd_trap_crlf(self):
        """Claude Code lance `eval <commande> && pwd -P >| <fichier>` : le cd doit être retenu,
        le trap EXIT de la commande gardé, et une sortie courte rendue à l'identique."""
        cwd = self.tmp / "cwd.txt"
        (self.tmp / "sous").mkdir()
        for cmd, attendu_cwd in (("cd sous", "sous"), ("seq 1 3000; cd sous", "sous"), ("ls", None)):
            _, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": {"command": cmd}}, **self.env)
            script = "eval %s && pwd -P >| %s" % (shlex.quote(s["updatedInput"]["command"]), shlex.quote(cwd.as_posix()))
            r = subprocess.run([BASH, "-c", script], cwd=self.tmp, capture_output=True, timeout=30)
            self.assertEqual(r.returncode, 0, cmd)
            self.assertTrue(cwd.exists(), "dossier courant non retenu : " + cmd)
            if attendu_cwd:
                self.assertEqual(Path(cwd.read_text().strip()).name, attendu_cwd, cmd)
            cwd.unlink()
        for cmd, attendu in (("trap 'echo fin-utilisateur' EXIT; echo corps", "corps\nfin-utilisateur\n"),
                             ("printf 'a\\r\\nb\\r\\n'", "a\r\nb\r\n")):
            _, s, _ = lancer("coupe_sorties.py", {"tool_name": "Bash", "tool_input": {"command": cmd}}, **self.env)
            r = subprocess.run([BASH, "-c", s["updatedInput"]["command"]], capture_output=True, timeout=30)
            self.assertEqual(r.stdout.decode("utf-8"), attendu, cmd)

    def test_lignes_longues_coupees(self):
        sys.path.insert(0, str(HOOKS))
        from resume_sortie import resumer
        for texte in ('{"a":"' + "x" * 100000 + '"}', "\n".join("y" * 800 for _ in range(80))):
            out = resumer(texte, "f")
            self.assertLess(len(out), 7000)
            self.assertIn("Sortie complète", out)


class Lecture(Base):
    def test_gros_texte_refuse_image_libre(self):
        gros = self.tmp / "gros.md"
        gros.write_text("x" * 60 * 1024, encoding="utf-8")
        img = self.tmp / "planche.jpg"
        img.write_bytes(b"x" * 400 * 1024)
        _, s, _ = lancer("garde_lecture.py", {"tool_name": "Read", "tool_input": {"file_path": str(gros)}})
        self.assertEqual(s["permissionDecision"], "deny")
        for entree in ({"file_path": str(gros), "limit": 50}, {"file_path": str(img)}):
            self.assertEqual(lancer("garde_lecture.py", {"tool_name": "Read", "tool_input": entree})[1], "")
        self.assertEqual(lancer("garde_lecture.py", {"tool_name": "Read", "tool_input": {"file_path": str(gros)}},
                                LECTURE_MAX_KO="0")[1], "")


class Agents(Base):
    def test_modele_cher_refuse_sauf_critique_finale(self):
        _, s, _ = lancer("garde_agents.py", {"tool_name": "Agent", "tool_input": {"model": "opus"}}, **self.env)
        self.assertEqual(s["permissionDecision"], "deny")
        ev = {"tool_name": "Agent", "tool_input": {"model": "opus", "subagent_type": "builds-evo:critique-finale"}}
        self.assertEqual(lancer("garde_agents.py", ev, **self.env)[1], "")

    def test_plafond_seulement_si_regle(self):
        ev = {"tool_name": "Agent", "session_id": "s1", "tool_input": {"subagent_type": "builds-evo:passe-banc"}}
        for _ in range(5):
            self.assertEqual(lancer("garde_agents.py", ev, **self.env)[1], "")
        env = dict(self.env, AGENTS_MAX="2")
        ev["session_id"] = "s2"
        self.assertEqual(lancer("garde_agents.py", ev, **env)[1], "")
        self.assertEqual(lancer("garde_agents.py", ev, **env)[1], "")
        self.assertEqual(lancer("garde_agents.py", ev, **env)[1]["permissionDecision"], "deny")


class Modele(Base):
    def test_seuil(self):
        self.assertEqual(lancer("garde_modele.py", {"context_tokens": 10000})[0], 0)
        self.assertEqual(lancer("garde_modele.py", {"context_tokens": 50000})[0], 2)
        self.assertEqual(lancer("garde_modele.py", {"transcript_path": self.journal(50000)})[0], 2)
        self.assertEqual(lancer("garde_modele.py", {"context_tokens": 50000}, MODELE_LIBRE="1")[0], 0)


class Contexte(Base):
    def test_alerte_blocage_force(self):
        self.assertEqual(lancer("garde_contexte.py", {"prompt": "go", "transcript_path": self.journal(50000, 42000)})[:2], (0, ""))
        rc, s, _ = lancer("garde_contexte.py", {"prompt": "go", "transcript_path": self.journal(120000, 42000)})
        self.assertEqual(rc, 0)
        self.assertIn("garde de contexte", s)
        self.assertEqual(lancer("garde_contexte.py", {"prompt": "go", "transcript_path": self.journal(160000, 42000)})[0], 2)
        self.assertEqual(lancer("garde_contexte.py", {"prompt": "!force relais", "transcript_path": self.journal(160000, 42000)})[0], 0)
        self.assertEqual(lancer("garde_contexte.py", {"prompt": "go", "transcript_path": self.journal(160000, 42000)},
                                GARDE_BLOCAGE="250000")[0], 0)

    def test_seuils_decales_par_le_depart(self):
        """App de bureau : départ ~90k. Les seuils 100k/150k deviennent 145k/195k (décalage 45k)."""
        g = lambda ctx, depart: lancer("garde_contexte.py", {"prompt": "go", "transcript_path": self.journal(ctx, depart)})
        self.assertEqual(g(120000, 90000)[:2], (0, ""))           # avant : alerte dès le 1er message
        self.assertEqual(g(160000, 90000)[0], 0)                  # avant : bloqué à 150k
        self.assertIn("garde de contexte", g(150000, 90000)[1])   # alerte à 145k
        self.assertEqual(g(196000, 90000)[0], 2)                  # blocage à 195k
        self.assertEqual(g(160000, 42000)[0], 2)                  # terminal (départ 42k) : inchangé
        self.assertEqual(g(160000, 200000)[0], 0)                 # décalage plafonné à 60k : 210k > 160k
        self.assertEqual(g(215000, 200000)[0], 2)                 # 150k + 60k = 210k


if __name__ == "__main__":
    unittest.main()
