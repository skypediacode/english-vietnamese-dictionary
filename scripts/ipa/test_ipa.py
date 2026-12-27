"""python -m unittest discover -s scripts/ipa

eSpeak NG is not needed: the tests use the versioned reference tables only.
"""
import sqlite3
import unittest

from audit_ipa import Audit, run
from compose import compose, derive, past, plural
from notation import defects, distance, house, respell, same, valid
from references import References

SENSES = [("cat", "N"), ("give", "V"), ("up", "D"), ("give up", "V"), ("energy", "N"), ("band", "N"), ("energy band", "N"),
          ("nuclear", "A"), ("power", "N"), ("nuclear power", "N")]


class NotationTest(unittest.TestCase):
    def test_equivalent_notation_is_respelt_without_changing_sounds(self):
        for old, new in (("/tˈeɪbl/", "ˈteɪbl"), ("/ˈdɑɪəɡræm/", "ˈdaɪəɡræm"), ("/ˈrɛd/", "red"), ("/ˈsɛntəns/", "ˈsentəns")):
            self.assertEqual(respell(old), new)

    def test_a_correct_reading_is_left_alone(self):
        for ipa in ("/ˈteɪbl/", "/ˌʌndəˈstænd/", "/kɑː(r)/", "/ˈbʌtn/"):
            self.assertEqual(defects(ipa), [], ipa)
            self.assertEqual(respell(ipa), ipa.strip("/"))

    def test_defects(self):
        for ipa in ("/ ˈspeɪs/", "ˈspeɪs", "/ˈhaɪəvin/2", "/tˈeɪbl/"):
            self.assertTrue(defects(ipa), ipa)

    def test_valid_rejects_foreign_symbols(self):
        self.assertTrue(valid("ˈteɪbl"))
        for ipa in ("ˈtɛɪbl", "ˈtaxə", "ˈtɔbl"):
            self.assertFalse(valid(ipa), ipa)

    def test_distance_is_phonetic(self):
        self.assertEqual(distance("ˈteɪbl", "ˈteɪbl"), 0)
        self.assertLess(distance("ˈteɪbl", "ˈteɪbəl"), distance("ˈteɪbl", "ˈteɪbʊk"))
        self.assertTrue(same("ˈhæpi", "ˈhæpi"))
        self.assertFalse(same("ˈriːkɔːd", "rɪˈkɔːd"))

    def test_house_style_is_stable(self):
        once = house("table", "/ˈteɪbəl/")
        self.assertEqual(house("table", f"/{once}/"), once)


class ComposeTest(unittest.TestCase):
    READINGS = {"cat": "kæt", "bus": "bʌs", "stop": "stɒp", "want": "wɒnt", "happy": "ˈhæpi", "family": "ˈfæməli", "coast": "kəʊst", "land": "lænd",
                "clear": "klɪə(r)", "give": "ɡɪv", "up": "ʌp", "energy": "ˈenədʒi", "band": "bænd", "nuclear": "ˈnjuːkliə(r)", "power": "ˈpaʊə(r)", "of": "ɒv", "cup": "kʌp", "tea": "tiː", "air": "eə(r)"}

    def lookup(self, word, verb=False):
        return self.READINGS.get(word)

    def test_inflection(self):
        self.assertEqual([plural("kæt"), plural("bʌs"), plural("dɒɡ"), plural("kɑː(r)")], ["kæts", "bʌsɪz", "dɒɡz", "kɑːz"])
        self.assertEqual([past("stɒp"), past("wɒnt"), past("klɪə(r)")], ["stɒpt", "wɒntɪd", "klɪəd"])

    def test_derivation(self):
        lookup = lambda word: [self.READINGS[word]] if word in self.READINGS else []
        for word, ipa in (("stopped", "stɒpt"), ("happiness", "ˈhæpɪnəs"), ("clearing", "ˈklɪərɪŋ"), ("unhappy", "ˌʌnˈhæpi"),
                          ("superfamily", "ˌsuːpəˈfæməli"), ("coastland", "ˈkəʊstlænd")):
            self.assertIn(ipa, [found for found, _ in derive(word, lookup)], word)

    def test_phrases(self):
        tags = {word: {pos} for word, pos in SENSES}
        for word, ipa in (("energy band", "ˈenədʒi bænd"), ("give up", "ˌɡɪv ˈʌp"), ("cup of tea", "kʌp əv tiː"), ("clear air", "klɪər eə(r)")):
            self.assertEqual(respell(compose(word, lambda w: tags.get(w, set()), self.lookup)[0]).replace("(r) ", "r "), ipa)

    def test_an_unknown_component_gives_nothing(self):
        self.assertEqual(compose("energy zorble", lambda w: set(), self.lookup), (None, "zorble"))


class AuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = sqlite3.connect(":memory:")
        db.executescript("CREATE TABLE words (id INTEGER, word TEXT, lang_code TEXT); CREATE TABLE definitions (id INTEGER, pos TEXT);"
                         "CREATE TABLE word_definitions (word_id INTEGER, definition_id INTEGER)")
        for n, (word, pos) in enumerate(SENSES):
            db.execute("INSERT INTO words VALUES (?, ?, 'en')", (n, word))
            db.execute("INSERT INTO definitions VALUES (?, ?)", (n, pos))
            db.execute("INSERT INTO word_definitions VALUES (?, ?)", (n, n))
        cls.audit = Audit(db, References(espeak=False))

    def judge(self, word, ipa, region=None):
        return self.audit.judge(word, ipa, region)

    def test_correct_readings_and_legitimate_variants_are_kept(self):
        for word, ipa in (("table", "/ˈteɪbl/"), ("medicine", "/ˈmedsn/"), ("schedule", "/ˈʃedjuːl/"), ("either", "/ˈiːðə(r)/"), ("ate", "/et/")):
            self.assertIsNone(self.judge(word, ipa)[1], word)

    def test_american_and_damaged_readings_are_corrected(self):
        for word, old, new in (("water", "/ˈwɔtɜː/", "ˈwɔːtə(r)"), ("goat", "/ɡoʊt/", "ɡəʊt"), ("retches", "/rɪtʃˈɛz/", "ˈretʃɪz"),
                               ("inductor", "/ɪnˈdəktɜː/", "ɪnˈdʌktə(r)")):
            self.assertEqual(self.judge(word, old)[1], new, word)

    def test_an_american_row_stays_american(self):
        self.assertEqual(self.judge("goat", "/ɡoʊt/", "US")[0], "us-ok")

    def test_an_unknown_word_is_never_given_an_invented_reading(self):
        for ipa in ("/ˈzɒtʃəfɪb/", "/ˈzoʊblʌɪx/"):
            self.assertIsNone(self.judge("zotchefibx", ipa)[1])

    def test_truncated_phrase_is_rebuilt(self):
        self.assertEqual(self.judge("nuclear power", "/ ˈpɑʊər/")[1], "ˌnjuːkliə ˈpaʊə(r)")

    def test_rows_that_become_equal_are_merged(self):
        judged = [((n, "goat", ipa, None), self.judge("goat", ipa), "", "") for n, ipa in enumerate(("/ɡəʊt/", "/ɡoʊt/"))]
        changes = run(judged)[0]
        self.assertEqual([(c["op"], c["id"]) for c in changes], [("ipa_delete", 1)])


class ReferenceTest(unittest.TestCase):
    def test_hand_readings_are_in_house_style(self):
        from references import DATA
        for line in (DATA / "readings.tsv").read_text(encoding="utf8").splitlines()[1:]:
            word, ipa, source = line.split("\t")
            self.assertIn(source, ("hand", "audited"))
            self.assertTrue(valid(ipa), line)


if __name__ == "__main__":
    unittest.main()
