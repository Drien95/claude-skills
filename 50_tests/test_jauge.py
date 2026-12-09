"""Hook jauge (econome 0.10.0) : contexte réel tiré du journal, paliers, état, journal des tours."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / "plugins" / "econome" / "hooks"
sys.path.insert(0, str(HOOKS))
import jauge  # noqa: E402


def heure(s):
    return "2026-12-09T05:%02d:%02d.000Z" % divmod(s, 60)


def demande(s, texte="fais ceci"):
    return {"type": "user", "timestamp": heure(s), "message": {"role": "user", "content": [{"type": "text", "text": texte}]}}


def reponse(s, taille, requete, outil=None, cote=False):
    contenu = [{"type": "tool_use", "id": "t%d" % s, "name": "Bash", "input": {"command": "ls"}}] if outil else [{"type": "text", "text": "ok"}]
    e = {"type": "assistant", "timestamp": heure(s), "requestId": requete, "isSidechain": cote,
         "message": {"model": "claude-sonnet-5-5", "content": contenu,
                     "usage": {"input_tokens": 6, "cache_read_input_tokens": taille - 6 - 100, "cache_creation_input_tokens": 100,
                               "output_tokens": 50}}}
    return e


def resultat(s):
    return {"type": "user", "timestamp": heure(s),
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "x"}]}}


# Deux tours : le 1er (60 000 -> 64 000, 2 appels, 3 réponses dont une écrite sur 2 lignes), le 2e (64 500 -> 70 000, sans outil).
JOURNAL = [
    {"type": "system", "subtype": "init", "timestamp": heure(0)},
    demande(10),
    reponse(12, 60000, "r1", outil=True), reponse(12, 60000, "r1"),   # même requête, 2 lignes
    resultat(15),
    reponse(18, 62000, "r2", outil=True),
    reponse(18, 99999, "x", cote=True),                                  # sous-agent : ignoré
    resultat(40),
    reponse(42, 64000, "r3"),
    demande(100, "et maintenant ?"),
    reponse(104, 70000, "r4"),
]


class Base(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, ignore_errors=True)
        self.config = self.t / "config"
        self.journal = self.t / "j.jsonl"

    def ecrire(self, lignes):
        self.journal.write_text("".join(json.dumps(l) + "\n" for l in lignes), encoding="utf-8")

    def hook(self, *args, evenement=None, **env):
        ev = {"session_id": "abcd1234-0000", "transcript_path": str(self.journal)}
        ev.update(evenement or {})
        e = {k: v for k, v in os.environ.items() if k not in ("GARDE_ALERTE", "GARDE_BLOCAGE", "PASSATION_SEUIL", "JAUGE_VISIBLE")}
        e.update(CLAUDE_CONFIG_DIR=str(self.config), **env)
        r = subprocess.run([sys.executable, str(HOOKS / "jauge.py"), *args], input=json.dumps(ev).encode("utf-8"),
                           capture_output=True, env=e, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))
        sortie = r.stdout.decode("utf-8").strip()
        return json.loads(sortie) if sortie else None

    def etat(self):
        return json.loads((self.config / "econome" / "etat" / "abcd12340000.json").read_text(encoding="utf-8"))


class Contexte(Base):
    def test_lecture_de_fin_sans_sous_agent(self):
        self.ecrire(JOURNAL)
        self.assertEqual(jauge.contexte_fin(str(self.journal)), 70000)
        self.ecrire(JOURNAL[:7])  # dernière ligne = sous-agent à 99 999 : on garde 62 000
        self.assertEqual(jauge.contexte_fin(str(self.journal)), 62000)

    def test_journal_absent_ou_vide(self):
        self.assertEqual(jauge.contexte_fin(str(self.t / "nul.jsonl")), 0)
        self.journal.write_text("")
        self.assertEqual(jauge.contexte_fin(str(self.journal)), 0)
        self.assertIsNone(self.hook(evenement={"transcript_path": ""}))

    def test_gros_journal_lu_par_la_fin(self):
        gros = [reponse(1, 50000, "a")] + [{"type": "user", "timestamp": heure(2), "message": {"content": "y" * 3000}}] * 20000
        gros.append(reponse(5, 123456, "z"))
        self.ecrire(gros)  # ~60 Mo, usage le plus récent tout au bout
        self.assertGreater(self.journal.stat().st_size, 50_000_000)
        debut = time.time()
        self.assertEqual(jauge.contexte_fin(str(self.journal)), 123456)
        self.assertLess(time.time() - debut, 0.5)
        # usage enfoui à plus de 256 Ko de la fin : la lecture s'élargit
        gros[-1:] = [reponse(5, 77000, "z")] + [{"type": "user", "timestamp": heure(6), "message": {"content": "y" * 3000}}] * 400
        self.ecrire(gros)
        self.assertEqual(jauge.contexte_fin(str(self.journal)), 77000)


class Paliers(Base):
    def test_sous_les_seuils_rien_a_dire_mais_etat_ecrit(self):
        self.ecrire(JOURNAL)
        self.assertIsNone(self.hook())
        e = self.etat()
        self.assertEqual((e["contexte"], e["depart"], e["palier"]), (70000, 70000, ""))

    def test_un_palier_une_seule_fois(self):
        self.ecrire([demande(1), reponse(2, 191000, "a")])
        m = self.hook()["hookSpecificOutput"]
        self.assertEqual(m["hookEventName"], "PostToolUse")
        self.assertIn("191 k", m["additionalContext"])
        self.assertIn("passation", m["additionalContext"])
        self.assertIsNone(self.hook())  # déjà dit
        self.ecrire([demande(1), reponse(2, 191000, "a"), reponse(3, 201000, "b")])
        self.assertIn("MAINTENANT", self.hook()["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook())
        self.ecrire([demande(1), reponse(3, 221000, "c")])
        self.assertIn("blocage", self.hook()["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook())
        self.ecrire([demande(1), reponse(3, 231000, "d")])  # +10 k au-dessus du blocage : nouveau rappel
        self.assertIn("231 k", self.hook()["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.etat()["palier"], "blocage")

    def test_seuils_reglables_et_coupes(self):
        self.ecrire([demande(1), reponse(2, 55000, "a")])
        self.assertIn("55 k", self.hook(GARDE_ALERTE="50000")["hookSpecificOutput"]["additionalContext"])
        self.setUp()
        self.ecrire([demande(1), reponse(2, 300000, "a")])
        self.assertIsNone(self.hook(GARDE_ALERTE="0", PASSATION_SEUIL="0", GARDE_BLOCAGE="0"))

    def test_depart_garde_a_la_premiere_mesure(self):
        self.ecrire([demande(1), reponse(2, 58000, "a")])
        self.hook()
        self.ecrire([demande(1), reponse(2, 58000, "a"), reponse(3, 90000, "b")])
        self.hook()
        e = self.etat()
        self.assertEqual((e["depart"], e["contexte"], e["pic"]), (58000, 90000, 90000))


class Tours(Base):
    def test_lecture_des_tours(self):
        self.ecrire(JOURNAL)
        t1, t2 = jauge.lire_tours(str(self.journal))
        self.assertEqual((t1["n"], t1["reponses"], t1["appels"], t1["depart"], t1["fin_ctx"]), (1, 3, 2, 60000, 64000))
        self.assertEqual(t1["lus"], 60000 + 62000 + 64000)  # r1 compté une fois
        self.assertEqual((t2["n"], t2["reponses"], t2["appels"], t2["fin_ctx"]), (2, 1, 0, 70000))

    def test_stop_journalise_et_montre_une_ligne(self):
        self.ecrire(JOURNAL)
        sortie = self.hook("stop")
        self.assertIn("70 k jetons", sortie["systemMessage"])
        self.assertIn("passation à 200 k, reste 130 k", sortie["systemMessage"])
        self.assertIn("tour 2", sortie["systemMessage"])
        tsv = (self.config / "econome" / "tours.tsv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(tsv[0], jauge.ENTETE.strip())
        c = tsv[1].split("\t")
        self.assertEqual(c[2:], ["abcd1234", "2", "4.0", "1", "0", "70000", "70000", "0", "70000", "claude-sonnet-5-5"])
        # un 2e Stop du même tour remplace la ligne, un tour de plus s'ajoute
        self.hook("stop")
        self.assertEqual(len((self.config / "econome" / "tours.tsv").read_text().splitlines()), 2)
        self.ecrire(JOURNAL + [demande(200), reponse(203, 72000, "r5", outil=True)])
        self.hook("stop")
        tsv = (self.config / "econome" / "tours.tsv").read_text().splitlines()
        self.assertEqual([l.split("\t")[3] for l in tsv[1:]], ["2", "3"])

    def test_ligne_visible_coupee(self):
        self.ecrire(JOURNAL)
        self.assertIsNone(self.hook("stop", JAUGE_VISIBLE="0"))
        self.assertTrue((self.config / "econome" / "tours.tsv").exists())

    def test_cles_vides_ne_cassent_pas(self):
        self.ecrire([{"type": "assistant", "message": None}, {"type": "user", "message": {"content": None}},
                     demande(1), reponse(2, 5000, "a")])
        self.assertIn("5 k jetons", self.hook("stop")["systemMessage"])


class Etat(Base):
    def test_commande_etat(self):
        r = subprocess.run([sys.executable, str(HOOKS / "jauge.py"), "--etat"], capture_output=True,
                           env=dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config)))
        self.assertEqual(r.returncode, 1)
        self.ecrire(JOURNAL)
        self.hook()
        r = subprocess.run([sys.executable, str(HOOKS / "jauge.py"), "--etat"], capture_output=True,
                           env=dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config)))
        self.assertEqual(r.returncode, 0)
        self.assertIn("contexte 70000", r.stdout.decode("utf-8"))

    def test_hooks_json_branche_la_jauge(self):
        h = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertTrue(any("jauge.py" in x["command"] for g in h["PostToolUse"] for x in g["hooks"]))
        self.assertTrue(any("jauge.py" in x["command"] and x["command"].endswith("stop") for g in h["Stop"] for x in g["hooks"]))
        self.assertFalse([g for g in h["PostToolUse"] if "jauge.py" in json.dumps(g) and g.get("matcher")])


if __name__ == "__main__":
    unittest.main()
