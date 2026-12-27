"""Screen every row of the dictionary for defects that a rule can recognise.

    python scripts/database/screen_dictionary.py                  # one count per check
    python scripts/database/screen_dictionary.py --list truncated malformed_ipa   # their rows
    python scripts/database/screen_dictionary.py --strict         # fail if a check in MUST_BE_ZERO finds anything

A finding is a suspicion, and a clean screen does not prove that an entry is right: a rule cannot see a wrong stress, a
wrong translation or an example of another sense. Nothing is written.
"""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
import random
import re
import sqlite3
import sys
import unicodedata

import integrate_vocabulary as iv

AMERICAN = {"US", "NAmE", "General-American"}
VOWELS = "ɪiːeæɑɒɔʊuʌɜəaoɛ"
NUCLEI = re.compile("(?:[aeɔ]ɪ|aʊ|əʊ|oʊ|[ɪeʊ]ə|[aeiouɑɒɔəɜɛɪʊʌæ])ː?")
HOUSE_IPA = re.compile(r"/[ˈˌabdefhijklmnprstuvwzæðŋɑɒɔəɜɡɪʃʊʌʒθː() -]+/")
VIETNAMESE = re.compile("[àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]", re.I)
MARKUP = re.compile(r"\[\[|\]\]|<\w|</|&\w+;|https?:|[{}|\\]|(?<=\w)_(?=\w)|^#")
PLACEHOLDER = re.compile(r"^(?:The (?:word|phrase|old form|entry) .+ (?:is used in English|still sounds natural|appears in "
                         r"(?:old )?(?:texts|poetry)|was common long ago|was rare|points to .+)|People say .+ in old texts)\.$")
INFLECTED = re.compile("^(?:Quá khứ|Dạng phân từ hiện tại|Động từ chia ở ngôi thứ ba|hiện tại phân từ)", re.I)
AFTER_MODAL = r"\b(?:to|can|will|must|should|please) {}\b"
# Checks that the comprehensive audit brought to zero. A new finding is a regression.
# Checks that were cleared by the audit of December 2026 and must stay clear. The others still have known, documented findings.
MUST_BE_ZERO = ("integrity", "foreign_keys", "broken_text", "headword_without_ipa", "headword_without_sense", "missing_example",
                "duplicate_sense", "duplicate_ipa", "vietnamese_ipa", "empty_meaning", "lower_case_start", "inflected_after_modal",
                "unbalanced_brackets", "stray_punctuation")


def broken_text(value):
    return (value != unicodedata.normalize("NFC", value) or value != value.strip() or "  " in value
            or any(unicodedata.category(char) in {"Cc", "Cf", "Co", "Cn", "Zl", "Zp"} or char == "\ufffd" for char in value))


def ipa_findings(word, ipa, region):
    inner = ipa.strip("/ ")
    british = region not in AMERICAN
    spoken = re.split(r"[ -]+", word.strip("- "))
    if not iv.valid_ipa(ipa) or ipa != ipa.strip() or "/ " in ipa or " /" in ipa:
        yield "malformed_ipa"
    elif british and not HOUSE_IPA.fullmatch(ipa):
        yield "foreign_ipa_symbol"
    # Abbreviations and written-out numbers can be longer or shorter than their spelling.
    if len(spoken) > 1 and len(NUCLEI.findall(inner)) < sum(bool(re.search("[aeiouy]", part)) for part in spoken):
        yield "truncated"
    if british and re.search("oʊ|ɑɪ|ɑʊ|ɛ|ɚ|ɝ|ɹ", inner):
        yield "american_in_british_row"
    if re.search(rf"(?:^|[ ˈˌ])[^{VOWELS} ˈˌ()]+[ˈˌ][{VOWELS}]", inner):
        yield "stress_inside_syllable"
    if any(len(NUCLEI.findall(part)) > 1 and not re.search("[ˈˌ]", part) for part in inner.split()):
        yield "no_stress_mark"
    if word.endswith("ing") and re.search("in$", inner):
        yield "ing_as_in"


def meaning_findings(meaning):
    if not any(char.isalpha() for char in meaning):
        yield "empty_meaning"
    if MARKUP.search(meaning):
        yield "meaning_markup"
    if meaning.count("(") != meaning.count(")"):
        yield "unbalanced_brackets"
    if re.match(r"[,.;:)\]+]|\d+\)", meaning) or re.search(r" [,.;:)]|,,|;;|,\.|;\.|(?<!\.)\.\.(?!\.)", meaning):
        yield "stray_punctuation"
    if not VIETNAMESE.search(meaning) and not meaning.lower().startswith("xem "):
        yield "meaning_without_vietnamese"


def damaged(example, word, words):
    """A Vietnamese spelling rule once wrote 'quy' for 'qui' and a final i for y in English sentences."""
    for token in set(re.findall("[a-z]+", example.lower())) - words:
        for repaired in (token.replace("quy", "qui"), re.sub("i$", "y", token)):
            if repaired != token and repaired in words:
                return True
    return False


def example_findings(word, pos, meaning, example, words):
    if not (example or "").strip():
        yield "missing_example"
        return
    if damaged(example, word, words):
        yield "damaged_spelling"
    if PLACEHOLDER.match(example):
        yield "placeholder_example"
    if INFLECTED.match(meaning) and re.search(AFTER_MODAL.format(re.escape(word)), example, re.I):
        yield "inflected_after_modal"
    if example[:1].islower():
        yield "lower_case_start"
    if not re.search(r"[.!?…][\"')”’]*$", example):
        yield "no_final_punctuation"


def screen(db):
    findings = defaultdict(list)
    words = {row[0]: row[1] for row in db.execute("SELECT id, word FROM words")}
    known = {part for word in words.values() for part in re.findall("[a-z]+", word.lower())}
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        findings["integrity"].append(("database",))
    findings["foreign_keys"] += db.execute("PRAGMA foreign_key_check").fetchall()
    findings["orphan_definitions"] += db.execute(iv.ORPHANS).fetchall()
    seen, spoken = set(), set()
    for row_id, word_id, ipa, region in db.execute("SELECT id, word_id, ipa, region FROM pronunciations ORDER BY id"):
        row = (row_id, words[word_id], ipa, region)
        spoken.add(word_id)
        if (word_id, ipa, region) in seen:
            findings["duplicate_ipa"].append(row)
        seen.add((word_id, ipa, region))
        if broken_text(ipa):
            findings["broken_text"].append(row)
        if region in {"Huế", "Hà-Nội", "Hà-Tĩnh", "Saigon", "Vinh"}:
            findings["vietnamese_ipa"].append(row)
        for name in ipa_findings(words[word_id], ipa, region):
            findings[name].append(row)
    seen, defined = set(), set()
    for row_id, word_id, pos, meaning, example in db.execute(
            "SELECT wd.id, wd.word_id, d.pos, d.definition, wd.example FROM word_definitions wd "
            "JOIN definitions d ON d.id = wd.definition_id ORDER BY wd.id"):
        word = words[word_id]
        row = (row_id, word, pos, meaning, example)
        defined.add(word_id)
        if (word_id, pos, meaning) in seen:
            findings["duplicate_sense"].append(row)
        seen.add((word_id, pos, meaning))
        if broken_text(meaning) or broken_text(example or ""):
            findings["broken_text"].append(row)
        for name in (*meaning_findings(meaning), *example_findings(word, pos, meaning, example, known)):
            findings[name].append(row)
    for word_id, word in words.items():
        if broken_text(word):
            findings["broken_text"].append((word_id, word))
        if word_id not in spoken:
            findings["headword_without_ipa"].append((word_id, word))
        if word_id not in defined:
            findings["headword_without_sense"].append((word_id, word))
    return findings


def main():
    sys.stdout.reconfigure(encoding="utf8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--database", type=Path, default=iv.DB)
    parser.add_argument("--list", metavar="CHECK", nargs="+", help="print the rows of these checks")
    parser.add_argument("--sample", type=int, help="with --list: only this many random rows of each check")
    parser.add_argument("--strict", action="store_true", help="exit with an error if a MUST_BE_ZERO check fails")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as db:
        findings = screen(db)
    if args.list:
        for name in args.list:
            rows = findings[name]
            print(f"== {name}: {len(rows):,}")
            if args.sample and args.sample < len(rows):
                rows = random.Random(20261226).sample(rows, args.sample)
            for row in rows:
                print(*row, sep=" | ")
        return
    counts = Counter({name: len(rows) for name, rows in findings.items()})
    for name in sorted({*counts, *MUST_BE_ZERO}):
        print(f'{counts[name]:>7,}  {name}{"  (must be zero)" if name in MUST_BE_ZERO else ""}')
    if args.strict and any(counts[name] for name in MUST_BE_ZERO):
        sys.exit("Screening failed")


if __name__ == "__main__":
    main()
