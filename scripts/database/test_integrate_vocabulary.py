"""python -m unittest discover -s scripts/database

The published datasets are checked as well, so a truncated pronunciation cannot come back unnoticed.
"""

from contextlib import closing
import re
import sqlite3
import unittest

import audit_vocabulary
import integrate_vocabulary as iv

SCHEMA = """
CREATE TABLE words (id INTEGER PRIMARY KEY, word TEXT NOT NULL, lang_code TEXT NOT NULL DEFAULT 'vi');
CREATE TABLE definitions (id INTEGER PRIMARY KEY AUTOINCREMENT, definition TEXT NOT NULL, pos TEXT, sub_pos TEXT,
    definition_lang TEXT DEFAULT 'vi', UNIQUE(definition, pos, sub_pos));
CREATE TABLE word_definitions (id INTEGER PRIMARY KEY AUTOINCREMENT, word_id INTEGER NOT NULL REFERENCES words(id),
    definition_id INTEGER NOT NULL REFERENCES definitions(id), example TEXT);
CREATE TABLE pronunciations (id INTEGER PRIMARY KEY AUTOINCREMENT, word_id INTEGER NOT NULL REFERENCES words(id),
    ipa TEXT NOT NULL, region TEXT);
"""


def record(word, ipa, **extra):
    return {"subject": "test", "id": word, "word": word, "pos": "noun", "db_pos": "N", "vi": "nghĩa mới",
            "example": f"This is a {word}.", "ipa": ipa, **extra}


# Readings that cannot be composed from the separate words or letters. The first three were published wrong once.
READINGS = {
    "Ho Chi Minh Thought": "/ˌhəʊ ˌtʃiː ˈmɪn θɔːt/",
    "MOOC": "/muːk/",
    "PET scan": "/ˈpet skæn/",
    "AIDS": "/eɪdz/",
    "ELISA": "/ɪˈlaɪzə/",
    "CRISPR": "/ˈkrɪspə(r)/",
    "RAM": "/ræm/",
    "JSON": "/ˈdʒeɪsn/",
    "MOSFET": "/ˈmɒsfet/",
    "SCADA": "/ˈskɑːdə/",
    "HVAC": "/ˈeɪtʃ væk/",
    "MAC address": "/ˈmæk əˌdres/",
    "HACCP": "/ˈhæsəp/",
    "EBITDA": "/ˈiːbɪtdɑː/",
    "LED": "/ˌel iː ˈdiː/",
    "URL": "/ˌjuː ɑː ˈel/",
    "lead time": "/ˈliːd taɪm/",
    "lead apron": "/led ˈeɪprən/",
    "live wire": "/laɪv ˈwaɪə(r)/",
    "feng shui": "/ˌfʌŋ ˈʃweɪ/",
    "sous vide": "/ˌsuː ˈviːd/",
    "mens rea": "/ˌmenz ˈreɪə/",
}


class IntegrationTest(unittest.TestCase):
    def integrate(self, stored, *records):
        """Integrate into a dictionary whose headwords have the pronunciations `stored`; return the result."""
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO definitions (definition, pos) VALUES ('nghĩa cũ', 'N')")
            for word, rows in stored.items():
                word_id = db.execute("INSERT INTO words (word, lang_code) VALUES (?, 'en')", (word,)).lastrowid
                db.execute("INSERT INTO word_definitions (word_id, definition_id, example) VALUES (?, 1, 'Old.')",
                           (word_id,))
                db.executemany("INSERT INTO pronunciations (word_id, ipa, region) VALUES (?, ?, ?)",
                               [(word_id, *row) for row in rows])
            db.commit()
            iv.run(db, records, apply=True)
            self.assertEqual(iv.run(db, records, verify=True)["writes"], 0)
            return {word: [tuple(row) for row in db.execute(
                        "SELECT ipa, region FROM pronunciations p JOIN words w ON w.id = p.word_id "
                        "WHERE w.word = ? ORDER BY p.id", (word,))]
                    for word, in db.execute("SELECT word FROM words").fetchall()}

    def test_truncated_phrase_is_replaced_without_being_listed(self):
        full = "/ˌnʌl haɪˈpɒθəsɪs/"
        for stub in ("/ˈpɑːθəsəs/", "/ nʌl/", "/ˌnʌl-/"):
            self.assertEqual(self.integrate({"null hypothesis": [(stub, None)]},
                                            record("null hypothesis", full))["null hypothesis"], [(full, None)])

    def test_complete_alternatives_are_kept(self):
        rows = [("/ˈkæmrə/", "BrE"), ("/ˈkæmərə/", "US")]
        self.assertEqual(self.integrate({"camera": rows}, record("camera", "/ˈkæmərə/"))["camera"], rows)
        rows = [("/ˈkɑːrbən ˈdeɪtɪŋ/", "US")]
        self.assertEqual(self.integrate({"carbon dating": rows},
                                        record("carbon dating", "/ˈkɑːbən ˈdeɪtɪŋ/"))["carbon dating"], rows)

    def test_several_reviewed_wrong_rows_are_replaced_once(self):
        rows = [("/ˈroʊmən/", None), ("/ˈroʊmæn/", None)]
        new = record("roman", "/ˈrəʊmən/", bad_ipa=[row[0] for row in rows])
        self.assertEqual(self.integrate({"roman": rows}, new)["roman"], [("/ˈrəʊmən/", None)])

    def test_existing_senses_and_unrelated_words_survive(self):
        words = self.integrate({"site": [("/saɪt/", None)], "carbon tax": [("/ ˈtæks/", None)]},
                               record("site", "/saɪt/"))
        self.assertEqual(words, {"site": [("/saɪt/", None)], "carbon tax": [("/ ˈtæks/", None)]})


class AuditTest(unittest.TestCase):
    def audit(self, damage=""):
        """Integrate one record, damage the result with SQL, and audit it against the original."""
        records = [record("site", "/saɪt/")]
        with closing(sqlite3.connect(":memory:")) as baseline, closing(sqlite3.connect(":memory:")) as current:
            baseline.executescript(SCHEMA + """
                INSERT INTO words (word, lang_code) VALUES ('site', 'en'), ('cat', 'en');
                INSERT INTO definitions (definition, pos) VALUES ('nghĩa cũ', 'N');
                INSERT INTO word_definitions (word_id, definition_id, example) VALUES (1, 1, 'Old.'), (2, 1, 'Cat.');
                INSERT INTO pronunciations (word_id, ipa) VALUES (1, '/saɪt/'), (2, '/kæt/');""")
            baseline.backup(current)
            iv.run(current, records, apply=True)
            current.row_factory = None
            current.executescript(damage)
            return audit_vocabulary.audit(baseline, current, records)

    def test_reviewed_changes_pass(self):
        self.assertEqual(self.audit()["senses"], (2, 3))

    def test_any_other_change_is_reported(self):
        for damage in ("UPDATE word_definitions SET example = 'Dog.' WHERE word_id = 2",
                       "UPDATE words SET word = 'dog' WHERE id = 2",
                       "UPDATE pronunciations SET ipa = '/kat/' WHERE word_id = 2", "CREATE INDEX extra ON words (word)"):
            with self.subTest(damage), self.assertRaises(ValueError):
                self.audit(damage)


class PublishedDataTest(unittest.TestCase):
    def test_every_stored_pronunciation_of_a_reviewed_headword_is_complete(self):
        records = iv.read_inputs()  # also rejects a reviewed pronunciation shorter than its headword
        with closing(sqlite3.connect(iv.DB.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            words = iv.Integration(db).words
            bad = [(word, row["ipa"]) for item in records for word_id, word in words[iv.lookup_key(item["word"])]
                   for row in db.execute(iv.PRONUNCIATIONS, (word_id,))
                   if not iv.valid_ipa(row["ipa"]) or iv.truncated_ipa(item["word"], row["ipa"], item["ipa"])]
        self.assertEqual(bad, [])

    def test_every_longer_word_has_a_stress_mark(self):
        # Letter-by-letter output such as /fɒrkɛ/ or /ɛkwæʃən/ has none. Hyphenated compounds may lose the second stress.
        nuclei = re.compile("(?:[aeɔ]ɪ|aʊ|əʊ|eʊ|[ɪeʊ]ə|[aeiouɑɒɔəɜɛɪʊʌæ])ː?")
        bad = [(item["word"], item["ipa"]) for item in iv.read_inputs() if "-" not in item["word"]
               for part in item["ipa"].strip("/").split()
               if len(nuclei.findall(part.replace("(r)", ""))) > 1 and not re.search("[ˈˌ]", part)]
        self.assertEqual(bad, [])

    def test_acronyms_names_and_loanwords_keep_their_reading(self):
        with closing(sqlite3.connect(iv.DB.as_uri() + "?mode=ro", uri=True)) as db:
            for word, ipa in READINGS.items():
                with self.subTest(word):
                    stored = [row[0] for row in db.execute(
                        "SELECT ipa FROM pronunciations p JOIN words w ON w.id = p.word_id WHERE w.word = ?",
                        (iv.lookup_key(word),))]
                    self.assertIn(ipa, stored)


if __name__ == "__main__":
    unittest.main()
