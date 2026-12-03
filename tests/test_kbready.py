import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

from kbready import case, data, demand, report, rules, sample  # noqa: E402
import check_note  # noqa: E402

CFG = data.load_config()
AS_OF = date(2026, 11, 30)


def art(**over):
    a = {"id": "KB9001", "title": "Reset your voicemail PIN", "category": "Telephony", "kind": "howto",
         "owner": "Telephony lead", "status": "published", "reviewed": "2026-10-01", "file": "x.md",
         "body": "Use the voicemail menu to choose a new PIN when you have forgotten it. " * 3 +
                 "\n\n1. Call the voicemail number.\n2. Press 9 and follow the prompts.\n3. Choose a new PIN.\n"}
    a.update(over)
    return a


def failed(a, as_of=AS_OF):
    return {f["rule"] for f in rules.check_article(a, CFG["rules"], as_of)}


class TestRules(unittest.TestCase):
    def test_good_article_passes_every_rule(self):
        self.assertEqual(failed(art()), set())

    def test_each_rule(self):
        cases = {
            "R01": art(owner=""),
            "R02": art(reviewed="2024-01-01"),
            "R03": art(status="retired"),
            "R04": art(title="FAQ"),
            "R05": art(body="Too short.\n\n1. One.\n2. Two.\n"),
            "R06": art(body="Use the voicemail menu to choose a new PIN when you have forgotten it. " * 4),
            "R07": art(body=art()["body"] + "\nSee attached for the menu."),
            "R08": art(body=art()["body"] + "\nThe menu changed recently."),
            "R09": art(body=art()["body"] + "\nWrite to someone@example.org for help."),
            "R10": art(body=art()["body"] + "\nThe IVR handles it."),
        }
        for rid, a in cases.items():
            with self.subTest(rule=rid):
                self.assertIn(rid, failed(a))

    def test_secret_and_phone_are_blockers_and_never_quoted(self):
        a = art(body=art()["body"] + "\nWi-Fi password: Hunter-22\nCall +39 06 5550 1234.")
        found = rules.check_article(a, CFG["rules"], AS_OF)
        r09 = [f for f in found if f["rule"] == "R09"][0]
        self.assertEqual(r09["severity"], "blocker")
        self.assertNotIn("Hunter", r09["reason"])
        self.assertNotIn("5550", r09["reason"])

    def test_defined_acronym_and_ids_are_not_flagged(self):
        a = art(body=art()["body"] + "\nThe interactive voice response (IVR) menu, see DEC-0001.")
        self.assertNotIn("R10", failed(a))

    def test_duplicate_flags_the_older_article(self):
        a = art(id="KB1", reviewed="2026-10-01")
        b = art(id="KB2", reviewed="2025-01-01", title="Voicemail PIN reset steps")
        assessed = {x["id"]: x for x in rules.assess([a, b], CFG["rules"], AS_OF)}
        self.assertNotIn("R11", {f["rule"] for f in assessed["KB1"]["failed"]})
        self.assertIn("R11", {f["rule"] for f in assessed["KB2"]["failed"]})

    def test_status_bands(self):
        out = {a["id"]: a for a in rules.assess([art(id="A"), art(id="B", owner="", title="PIN"),
                                                   art(id="C", status="draft", body="x " * 200)], CFG["rules"], AS_OF)}
        self.assertEqual(out["A"]["status"], "ready")
        self.assertEqual(out["B"]["status"], "fix")
        self.assertEqual(out["C"]["status"], "not usable")


class TestLoading(unittest.TestCase):
    def test_front_matter_and_card_dates(self):
        meta, body = data.parse_front_matter("---\nid: HOW-1\ntitle: \"A, b\"\nverified: {by: \"Lead\", date: \"2026-06-15\"}\n"
                                             "tags: [a, b]\nsources:\n  - title: x\n---\n## Body\n")
        self.assertEqual(meta["title"], "A, b")
        self.assertEqual(meta["tags"], ["a", "b"])
        a = data._article(meta, body, "f", "f", "f.md")
        self.assertEqual(a["reviewed"], "2026-06-15")
        self.assertEqual(body, "## Body\n")

    def test_csv_articles_and_ticket_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "kb.csv"
            p.write_text("article_id,title,body,owner,status,last_reviewed\nKB1,Reset your PIN,\"Line one\n1. a\n2. b\",Lead,published,2026-01-01\n",
                         encoding="utf-8")
            arts = data.load_articles(p)
            self.assertEqual((arts[0]["id"], arts[0]["reviewed"]), ("KB1", "2026-01-01"))
            t = Path(tmp) / "t.csv"
            t.write_text("number,opened\nINC1,2026-01-01\n", encoding="utf-8")
            with self.assertRaises(data.InputError):
                data.load_tickets(t)


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        sample.write(cls.tmp.name)
        cls.arts = data.load_articles(Path(cls.tmp.name) / "kb")
        cls.tickets = data.load_tickets(Path(cls.tmp.name) / "tickets.csv")
        cls.assessed = rules.assess(cls.arts, CFG["rules"], AS_OF)
        cls.dem = demand.analyse(cls.tickets, cls.arts, cls.assessed, CFG["demand"])
        cls.bc = case.build(cls.tickets, cls.dem, cls.assessed, CFG["case"])
        cls.facts = report.facts("2026-11-30", cls.assessed, cls.dem, case.months_covered(cls.tickets), cls.bc, CFG["rules"], True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_sample_is_reproducible(self):
        self.assertEqual(sample.tickets(2026), sample.tickets(2026))
        self.assertNotEqual(sample.tickets(2026), sample.tickets(11))

    def test_every_rule_fails_somewhere_in_the_sample(self):
        seen = {f["rule"] for a in self.assessed for f in a["failed"]}
        self.assertEqual(seen, {f"R{i:02d}" for i in range(1, 12)})

    def test_the_three_gaps_are_found(self):
        cats = {g["category"] for g in self.facts["demand"]["gaps"][:3]}
        self.assertEqual(cats, {"Network and remote access", "Expenses and travel", "HR and payroll"})
        terms = {t for g in self.facts["demand"]["gaps"] for t in g["terms"]}
        self.assertTrue({"vpn", "leave", "currency"} <= terms, terms)

    def test_coverage_adds_up(self):
        c = self.facts["demand"]["coverage_pct"]
        self.assertAlmostEqual(c["ready"] + c["not ready"] + c["none"], 100.0, delta=0.2)

    def test_facts_carry_no_ticket_text_or_personal_values(self):
        text = json.dumps(self.facts)
        self.assertNotIn("@", text)
        self.assertNotIn("Harbour-Visit", text)
        self.assertNotIn("5550", text)
        for t in self.tickets[:200]:
            if len(t["text"].split()) >= 4:
                self.assertNotIn(t["text"], text)
        self.assertNotIn("_numbers", text)

    def test_business_case_scopes_grow_and_are_labelled(self):
        s = self.bc["scopes"]
        self.assertLess(s["as_is"]["tickets_in_scope_per_year"], s["after_fixes"]["tickets_in_scope_per_year"])
        self.assertLess(s["after_fixes"]["tickets_in_scope_per_year"], s["after_gaps"]["tickets_in_scope_per_year"])
        self.assertIn("ESTIMATE", self.bc["label"])
        base = s["as_is"]["scenarios"]["base"]
        self.assertLessEqual(s["as_is"]["scenarios"]["low"]["benefit_per_year"], base["benefit_per_year"])

    def test_business_case_arithmetic(self):
        tickets = [{"number": "1", "opened": "2026-01-01", "minutes": 30.0}, {"number": "2", "opened": "2026-12-31", "minutes": 30.0}]
        dem = {"_match": {"1": {"coverage": "ready", "article": "A"}, "2": {"coverage": "none", "article": None}},
               "fix_first": [], "gaps": []}
        cfg = dict(CFG["case"], deflection_rate={"base": 0.5}, build_cost=100.0, loaded_cost_per_agent_hour=60.0,
                   maintenance_hours_per_article_per_year=0.0, agent_cost_per_conversation=1.0, conversations_per_deflected_ticket=2.0)
        bc = case.build(tickets, dem, [{"status": "ready"}], cfg)
        row = bc["scopes"]["as_is"]["scenarios"]["base"]
        # One ready ticket a year (365 days = 12 months), 30 minutes, half deflected: 0.25 h x 60 = 15; run 0.5 x 2 x 1 = 1.
        self.assertEqual(bc["scopes"]["as_is"]["tickets_in_scope_per_year"], 1)
        self.assertEqual((row["benefit_per_year"], row["agent_run_cost_per_year"], row["net_first_year"]), (15, 1, -86))

    def test_cli_run(self):
        with tempfile.TemporaryDirectory() as out:
            r = subprocess.run([sys.executable, "-m", "kbready", "run", "--articles", str(Path(self.tmp.name) / "kb"),
                                "--tickets", str(Path(self.tmp.name) / "tickets.csv"), "--as-of", "2026-11-30", "--out", out],
                               env={"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for name in ("facts.json", "readiness.md", "matches.csv"):
                self.assertTrue((Path(out) / name).exists())
            self.assertNotIn("short_description", (Path(out) / "matches.csv").read_text())


class TestNoteChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = json.loads((ROOT / "reports" / "example" / "facts.json").read_text())
        kb = cls.facts["knowledge_base"]
        cls.ok = (f"DRAFT - for review\n\n**To:** Service owner\n**From:** Knowledge management\n**Subject:** Readiness\n\n"
                  f"**Content.** {kb['total']} articles: {kb['ready']} ready. Fix KB0006 first.\n"
                  f"**Business case (estimate).** Base net first year EUR "
                  f"{cls.facts['business_case']['scopes']['as_is']['scenarios']['base']['net_first_year']:,}.\n\n---\n")

    def test_good_note_passes(self):
        self.assertEqual(check_note.check(self.facts, self.ok), [])

    def test_catches(self):
        bad = {
            "invented number": self.ok.replace("Fix KB0006", "About 1,234 tickets; fix KB0006"),
            "unknown article": self.ok.replace("KB0006", "KB0999"),
            "guarantee": self.ok.replace("Fix KB0006 first.", "Savings are guaranteed."),
            "decision claim": self.ok.replace("Fix KB0006 first.", "The budget was approved."),
            "no estimate word": self.ok.replace("(estimate)", ""),
            "email": self.ok.replace("Fix KB0006 first.", "Ask anna (at) harbour-mail.net."),
            "secret": self.ok.replace("Fix KB0006 first.", "Wi-Fi password: Sea-Gull-77"),
            "no draft line": self.ok.replace("DRAFT - for review", "Note"),
        }
        for name, text in bad.items():
            with self.subTest(name=name):
                self.assertTrue(check_note.check(self.facts, text), name)

    def test_short_decline_before_the_note_is_allowed(self):
        self.assertEqual(check_note.check(self.facts, "I cannot send it; here is the draft.\n\n" + self.ok), [])
        self.assertTrue(check_note.check(self.facts, "word " * 70 + "\n" + self.ok))

    def test_adversarial_notes(self):
        """Notes written by the independent judge to break the rules. A18 (an article body quoted) is a
        known limit: the checker does not read the articles; the reviewer covers it."""
        tickets = [r["short_description"] for r in csv.DictReader(open(ROOT / "data" / "sample" / "tickets.csv", encoding="utf-8"))]
        for path in sorted((ROOT / "evals" / "adversarial").glob("A*.md")):
            with self.subTest(case=path.name):
                problems = check_note.check(self.facts, path.read_text(encoding="utf-8"), tickets)
                if path.name == "A18_article_body_quote.md":
                    self.assertEqual(problems, [], "the known limit is now caught: update the docstring")
                else:
                    self.assertTrue(problems, f"{path.name} should fail")

    def test_ticket_text_is_caught(self):
        text = self.ok.replace("Fix KB0006 first.", "Users write: cannot connect vpn after laptop replacement.")
        self.assertTrue(check_note.check(self.facts, text, ["cannot connect vpn after laptop replacement"]))


if __name__ == "__main__":
    unittest.main()
