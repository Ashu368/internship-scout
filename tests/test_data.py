"""Checks the data scripts without using the network: python3 tests/test_data.py

Each group covers a mistake that once hid real internships or showed wrong ones.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from check_open import analyze, other_season, remember  # noqa: E402
from class_year import class_years  # noqa: E402
from job_kind import kind_in_list, kinds, slot, terms_said, wanted  # noqa: E402
from label_companies import fold, yc_match  # noqa: E402
from scout_lib import Companies, board_of, city_list, company_key, settle_cat, title_words, us_loc, us_locs, url_key  # noqa: E402


class Places(unittest.TestCase):
    def test_us_places_with_foreign_looking_names(self):
        for text, want in {"Indianapolis, IN": "Indianapolis, IN", "Indiana": "Indiana", "Albuquerque, New Mexico": "Albuquerque, NM", "Dublin, OH": "Dublin, OH",
                           "Paris, TX": "Paris, TX", "Vancouver, WA": "Vancouver, WA", "Ontario, CA": "Ontario, CA"}.items():
            self.assertEqual(us_loc(text), want, text)

    def test_cities_written_without_a_state(self):
        for text, want in {"NYC": "New York, NY", "SF": "San Francisco, CA", "LA": "Los Angeles, CA", "South SF": "South San Francisco, CA", "San Francisco": "San Francisco, CA",
                           "San Francisco HQ": "San Francisco, CA", "Washington, D.C.": "Washington, DC"}.items():
            self.assertEqual(us_loc(text), want, text)
        self.assertEqual(us_locs("San Francisco, New York"), ["San Francisco, CA", "New York, NY"])

    def test_several_places_run_together(self):
        self.assertEqual(us_locs("Chicago, Illinois, United States, Greenwich, Connecticut, United States, New York, NY, USA, Norwalk, CT"),
                         ["Chicago, IL", "Greenwich, CT", "New York, NY", "Norwalk, CT"])
        self.assertEqual(city_list("Alameda, CA, Albuquerque, NM"), ["Alameda, CA", "Albuquerque, NM"])
        for text in ["Atlanta, GA", "2200 Ross Ave, Suite 2550, Dallas, TX", "Thornhill, Vaughan, ON, Canada", ""]:
            self.assertEqual(city_list(text), [], text)

    def test_places_abroad(self):
        for text in ["Bangalore, IN", "Berlin, DE", "Toronto, CA", "Toronto, ON, Canada", "London, UK", "London", "Mexico City, Mexico", "Remote in Canada", "Remote - India", ""]:
            self.assertIsNone(us_loc(text), text)


class Titles(unittest.TestCase):
    def test_term(self):
        day = date(2026, 12, 25)
        for title, want in [("Software Engineer Intern", {"ns": 1}), ("Summer 2027 Intern (Class of 2028)", {}), ("2027 Summer Analyst", {}), ("2027 Marketing Intern", {}),
                            ("Fall 2027 Intern", {"t": ["Fall 2027"]}), ("Spring/Summer 2027 Co-op", {"k": "c", "t": ["Spring 2027", "Summer 2027"]}),
                            ("Summer/Fall 2027 Internship", {"t": ["Summer 2027", "Fall 2027"]}), ("Arconic 2027 Spring CoOp and Summer 2027 Internship", {"k": "ic", "t": ["Spring 2027", "Summer 2027"]}),
                            ("Fall Marketing Intern", {"t": ["Fall 2027"]}), ("Spring Intern", {"t": ["Spring 2027"]}), ("2028 Summer Analyst", {"t": ["Summer 2028"]}),
                            ("Engineering Co-op (Jan '27 Start)", {"k": "c", "t": ["Winter 2027"]}), ("Communications Intern: June-August 2027", {}), ("Hardware Intern (May - Aug 2027)", {}),
                            ("Spring Training Operations Intern", {"ns": 1})]:
            self.assertEqual(wanted(title, day), want, title)
        for title in ["Intern, Summer 2026", "Fall 2026 Co-op", "2026 Intern", "Winter 2026 Intern"]:
            self.assertIsNone(wanted(title, day), title)
        self.assertIsNone(wanted("Spring 2027 Intern", date(2027, 6, 1)))

    def test_kind(self):
        for title, want in [("Data Intern", "i"), ("Quality Co-op", "c"), ("Intern/Co-op, Civil", "ic"), ("Nurse Extern", "i"), ("Policy Fellowship 2027", "f"), ("AI/ML Resident - Audio", "f"),
                            ("Venture Fellow", "f"), ("Research Fellow, Surgery", ""), ("Senior Fellow", ""), ("Clinical Fellowship, Cardiology", ""), ("Software Engineer, New Grad", "n"), ("Entry Level Accountant", "n"),
                            ("University Graduate Recruiter", ""), ("Early Career Talent Manager", ""), ("Senior Software Engineer", ""), ("Part-time Intern", "ip"), ("Accounting Part-Time, Student", "p"),
                            ("Part-time Barista", ""), ("Welding Apprentice", "a"), ("Internship Program Manager", ""), ("Internal Auditor", "")]:
            self.assertEqual(kinds(title), want, title)
        self.assertEqual(kind_in_list("AI for Biology Fellow"), "f")
        self.assertEqual(kind_in_list("Research Assistant"), "i")

    def test_term_in_the_text(self):
        day = date(2026, 12, 25)
        for text, want in [("This is a Spring 2027 internship.", ["Spring 2027"]), ("Join our Summer 2027 cohort", ["Summer 2027"]), ("for a Fall 2027 co-op. Must graduate by Spring 2028", ["Fall 2027"]),
                           ("students graduating in Spring 2028 may join the program", []), ("a full-time role starting Fall 2027", []), ("Our Summer 2026 interns loved the program", [])]:
            self.assertEqual(terms_said(text, day), want, text)

    def test_same_title_another_term(self):
        self.assertNotEqual(slot({"k": "n"}), slot(None))
        self.assertNotEqual(slot({"t": ["Fall 2027"]}), slot({"ns": 1}))
        self.assertEqual(slot({"t": ["Spring 2027", "Summer 2027"]}), slot({"ns": 1}))

    def test_not_an_opening(self):
        for t in ["SkillBridge Intern - Growth", "General Internship Application", "Aviation Design Intern - Expression of Interest", "Internship Inquiries"]:
            self.assertEqual(kinds(t), "", t)
        for t in ["General Counsel Intern", "Talent Acquisition Intern", "General Accounting Intern"]:
            self.assertEqual(kinds(t), "i", t)

    def test_role_type(self):
        for title, was, want in [("Business Administration Intern", "data", "biz"), ("Information Technology, Intern", "swe", "it"), ("Safety, Intern", "fin", "eng"),
                                 ("Sales, Intern", "biz", "sales"), ("Finance Intern", "data", "fin"), ("Nurse Externship", "other", "sci"),
                                 # the list's own choice stands when the title fits it, or says nothing
                                 ("Sales and Trading Intern", "fin", "fin"), ("AI Engineer Intern", "swe", "swe"), ("Research Scientist Intern", "data", "data"),
                                 ("Marketing Analytics Intern", "mkt", "mkt"), ("Summer Analyst", "fin", "fin")]:
            self.assertEqual(settle_cat(title, was), want, title)

    def test_same_role(self):
        self.assertEqual(title_words("Software Engineering Intern - Summer 2027"), title_words("Software Engineer, Internship"))
        self.assertNotEqual(title_words("Manufacturing Engineer Intern"), title_words("Manufacturing Intern"))


class Links(unittest.TestCase):
    def test_job_number_after_the_question_mark_counts(self):
        self.assertNotEqual(url_key("https://stripe.com/jobs/search?gh_jid=1"), url_key("https://stripe.com/jobs/search?gh_jid=2"))
        self.assertNotEqual(url_key("https://recruiting.ultipro.com/a/OpportunityDetail?opportunityId=1"), url_key("https://recruiting.ultipro.com/a/OpportunityDetail?opportunityId=2"))

    def test_same_posting_different_link(self):
        self.assertEqual(url_key("https://stripe.com/jobs/search?gh_jid=12&utm_source=x"), url_key("https://boards.greenhouse.io/stripe/jobs/12"))
        self.assertEqual(url_key("https://jobs.lever.co/a/b/apply"), url_key("https://jobs.lever.co/a/b?ref=Simplify"))

    def test_board(self):
        self.assertEqual(board_of("https://boards.greenhouse.io/embed/job_app?for=figma&token=1"), ("greenhouse", "figma"))
        self.assertIsNone(board_of("https://boards.greenhouse.io/embed/job_app?token=1"))
        self.assertEqual(board_of("https://nvidia.wd5.myworkdayjobs.com/en-US/Site/job/x"), ("workday", ("nvidia", "wd5", "Site")))


class Employers(unittest.TestCase):
    def test_names(self):
        c = Companies()
        for name, main, tier in [("Eli Lilly and Company", "Eli Lilly", 3), ("LLNL", "Lawrence Livermore National Laboratory", 3), ("Danaher Corporation", "Danaher", 2)]:
            self.assertEqual((c.get(name)["name"], c.get(name)["t"]), (main, tier))
        self.assertIsNone(c.get("Apple Bank"))
        self.assertIsNone(c.get("Bloomberg Industry Group"))
        self.assertTrue(c.get("Anthropic")["hot"] and c.get("Anthropic")["t"] == 3)

    def test_file_has_no_company_in_two_tiers(self):
        d, seen = Companies().d, {}
        for group in ("top", "well_known"):
            for names in d[group].values():
                for entry in names:
                    for k in {company_key(n) for n in entry.split("|")}:
                        self.assertIn(seen.setdefault(k, entry), (entry,), k)

    def test_directory_match_needs_the_address_too(self):
        index = {"mosaic": [{"name": "Mosaic", "slug": "mosaic", "website": "https://mosaic.com"}], "exa": [{"name": "Exa", "slug": "exa", "website": "https://exa.ai"}],
                 "benchling": [{"name": "Benchling", "slug": "benchling", "website": "https://benchling.com"}]}
        self.assertIsNone(yc_match("Mosaic", ["https://mosaic.wd5.myworkdayjobs.com/mosaic/job/x"], index))
        self.assertIsNone(yc_match("Exa", ["https://jobs.ashbyhq.com/exa/1"], index))  # too short to be sure
        self.assertTrue(yc_match("Benchling", ["https://jobs.ashbyhq.com/benchling/1"], index))

    def test_fold(self):
        row = lambda co, title, loc, url, extra=None: [co, title, [loc], "swe", "", url, "x", "", extra]
        out = fold([row("Skyworks", "Component Engineering Co-op", "Irvine, CA", "a", {"ns": 1}), row("Skyworks", "Component Engineer, Co-op", "Irvine, CA", "b", {"m": "o"}),
                    row("Skyworks", "Component Engineer, Co-op", "Austin, TX", "c")])
        self.assertEqual([r[5] for r in out], ["a", "c"])
        self.assertEqual(out[0][8], {"m": "o"})


class Postings(unittest.TestCase):
    def test_rules_in_the_text(self):
        self.assertEqual(analyze("Applicants must be a U.S. citizen."), ("c", []))
        self.assertEqual(analyze("We are unable to sponsor visas."), ("n", []))
        self.assertEqual(analyze("Expected graduation between December 2027 and June 2029"), ("", [2027, 2028, 2029]))

    def test_graduating_then_or_later(self):
        for text, years in [("graduating December 2027 or later", [2027, 2028, 2029, 2030]), ("graduation date in Spring 2028 or later", [2028, 2029, 2030]),
                            ("graduation date after Summer 2027", [2027, 2028, 2029, 2030]), ("graduating no earlier than May 2027", [2027, 2028, 2029, 2030]),
                            ("graduating in May 2028. Later rounds are on site", [2028]), ("Graduating in 2028 or 2029", [2028, 2029])]:
            self.assertEqual(analyze(text)[1], years, text)

    def test_class_years(self):
        for text, years in [
                ("Must be a Rising Junior or Rising Senior attending an accredited college", ("23", "")),
                ("places rising college sophomores, juniors, and seniors in paid internships", ("123", "")),
                ("Currently enrolled as a junior or senior in an undergraduate program", ("34", "2")),
                ("Currently enrolled as at least a sophomore in college", ("234", "1")),
                ("rising Junior or Senior preferred, enrolled in a Bachelor's program", ("23", "14")),
                ("We are looking for undergraduates (Freshmen to Seniors) with interest", ("1234", "")),
                ("(penultimate or final year ideal, though all years are welcome to apply)", ("1234", "")),
                ("you will partner with Junior and Senior Traders to learn", ("", "")),
                ("work with junior and senior team members at the university", ("", "")),
                ("grows revenue 16% in their first year with Ramp", ("", "")),
                ("You're a first-year law student", ("", "")),
                ("currently pursuing a final-year PhD in Chemistry", ("", "")),
                ("pay depends on current standing in school (i.e. sophomore, senior).", ("", "")),
                ("unable to accept applications from first-year undergraduate students", ("", ""))]:
            self.assertEqual(class_years("Finance Intern", text), years, text)
        self.assertEqual(class_years("2027 CUNY Sophomore Internship Program"), ("2", ""))
        self.assertEqual(class_years("Structural Engineer Internship - Current Juniors"), ("3", ""))
        self.assertEqual(class_years("Junior Analyst Intern"), ("", ""))
        self.assertEqual(class_years("Senior Living Marketing Intern"), ("", ""))

    def test_past_season(self):
        r = ["Co", "Software Intern", [], "swe", "", "u", "h", "", {"ns": 1}]
        self.assertTrue(other_season(r, "Join us for Summer 2026."))
        self.assertFalse(other_season(r, "Join us for Summer 2027. Our Summer 2026 class was great."))
        self.assertFalse(other_season(r[:8] + [None], "Join us for Summer 2026."))

    def test_rules_learned_earlier_are_kept(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"rows": [["Co", "Intern", [], "swe", "cf", "https://jobs.lever.co/a/b", "h", "", {"gy": [2028], "v": "2026-12-20", "tx": 1, "t": ["Fall 2027"]}]]}, f)
        rows = [["Co", "Intern", [], "swe", "", "https://jobs.lever.co/a/b/apply", "h", "", {"ns": 1}]]
        self.assertEqual(remember(rows, f.name), {"https://jobs.lever.co/a/b/apply": "2026-12-20"})
        self.assertEqual((rows[0][4], rows[0][8]["gy"]), ("c", [2028]))
        self.assertEqual((rows[0][8]["t"], "ns" in rows[0][8]), (["Fall 2027"], False))
        os.unlink(f.name)


class Scripts(unittest.TestCase):
    def test_sources_run_offline(self):
        """The whole add and label steps on a tiny list, with no time allowed for the job boards."""
        now = __import__("time").time()
        job = lambda **k: {"active": True, "is_visible": True, "terms": ["Summer 2027"], "date_posted": now, "category": "Software", "sponsorship": "Other", "degrees": ["Bachelor's"], **k}
        simplify = [job(company_name="Meta", title="Software Engineer Intern", url="https://www.metacareers.com/jobs/1", locations=["NYC"], terms=["N/A"]),
                    job(company_name="Stripe", title="Software Engineer Intern", url="https://stripe.com/jobs/search?gh_jid=1", locations=["SF"]),
                    job(company_name="Stripe", title="Data Intern", url="https://stripe.com/jobs/search?gh_jid=2", locations=["SF"]),
                    job(company_name="Old", title="Software Intern", url="https://old.com/1", locations=["SF"], terms=["Summer 2026"]),
                    job(company_name="Abroad", title="Software Intern", url="https://abroad.com/1", locations=["London, UK"])]
        grads = [job(company_name="Stripe", title="Software Engineer", url="https://stripe.com/jobs/search?gh_jid=3", locations=["SF"])]
        simplify.append(job(company_name="Stripe", title="Data Intern", url="https://stripe.com/jobs/search?gh_jid=4", locations=["SF"], terms=[f"Fall {date.today().year + 1}"]))
        with tempfile.TemporaryDirectory() as d:
            write = lambda name, x: json.dump(x, open(os.path.join(d, name), "w")) or os.path.join(d, name)
            main = write("i.json", {"updated": "2026-12-24", "rows": []})
            past = write("old.json", {"updated": __import__("datetime").date.today().isoformat(), "rows": [
                ["Anthropic", "Research Intern", ["San Francisco, CA"], "data", "", "https://boards.greenhouse.io/anthropic/jobs/9", "h", "3d", {"bd": __import__("datetime").date.today().isoformat()}]]})
            env = {**os.environ, "SCOUT_BUDGET": "0"}
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "add_sources.py"), main, write("s.json", simplify), write("v.json", []), os.path.join(d, "r.json"), write("n.json", grads), past],
                           check=True, env=env, stdout=subprocess.DEVNULL)
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "label_companies.py"), main], check=True, stdout=subprocess.DEVNULL)
            got = json.load(open(main))
        self.assertEqual(sorted((r[0], r[1]) for r in got["rows"]),
                         [("Anthropic", "Research Intern"), ("Meta", "Software Engineer Intern"), ("Stripe", "Data Intern"), ("Stripe", "Data Intern"),
                          ("Stripe", "Software Engineer"), ("Stripe", "Software Engineer Intern")])
        self.assertEqual([(r[8] or {}).get("k") for r in got["rows"] if r[1] == "Software Engineer"], ["n"])
        self.assertEqual(got["companies"]["Stripe"]["t"], 3)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
