"""Prove that the dictionary is an earlier commit plus the reviewed vocabulary, and nothing else.

    python scripts/database/audit_vocabulary.py <commit>

The database of that commit is read from Git, the records in data/ are applied to it in memory, and the result must
equal dictionary_en_vi.db row by row. No earlier headword, sense link or schema object may be missing, and only
senses and pronunciations that belong to a reviewed record may differ. Nothing is written.
"""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import tempfile

import integrate_vocabulary as iv

ROWS = "SELECT * FROM {} ORDER BY id"
SENSE_ROWS = """SELECT wd.id, wd.word_id, d.definition, d.pos, d.sub_pos, wd.example
                FROM word_definitions wd JOIN definitions d ON d.id = wd.definition_id"""


def rows(db, query):
    return {row[0]: tuple(row) for row in db.execute(query)}


def schema(db):
    # sqlite_stat* tables come from ANALYZE.
    return set(db.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))


def audit(baseline, current, records):
    """Return the figures to report; raise ValueError on any difference that no record explains."""
    with closing(sqlite3.connect(":memory:")) as rebuilt:
        baseline.backup(rebuilt)
        plan = iv.run(rebuilt, records, apply=True)
        rebuilt.row_factory = None
        for table in iv.TABLES:
            expected, found = (rows(db, ROWS.format(table)) for db in (rebuilt, current))
            differing = sorted(key for key in expected.keys() | found.keys() if expected.get(key) != found.get(key))
            iv.require(not differing, f"{table}: {len(differing)} rows differ from the replay, first {differing[:5]}")

    iv.require(schema(baseline) == schema(current), "The schema changed")
    words = [rows(db, "SELECT id, word, lang_code FROM words") for db in (baseline, current)]
    iv.require(words[0].items() <= words[1].items(), "Earlier headwords are missing or respelt")
    senses = [rows(db, SENSE_ROWS) for db in (baseline, current)]
    iv.require(all(key in senses[1] and senses[1][key][1] == row[1] for key, row in senses[0].items()),
               "Earlier senses are missing")
    changed = {key for key, row in senses[1].items() if senses[0].get(key) != row}
    iv.require(changed <= {result["sense_id"] for result in plan["records"]}, "Senses changed outside the records")
    ipa = [rows(db, "SELECT id, word_id, ipa, region FROM pronunciations") for db in (baseline, current)]
    touched = {(ipa[0].get(key) or ipa[1].get(key))[1] for key in ipa[0].keys() | ipa[1].keys()
               if ipa[0].get(key) != ipa[1].get(key)}
    iv.require(touched <= {result["word_id"] for result in plan["records"]},
               "Pronunciations changed outside the records")
    return {
        "headwords": (len(words[0]), len(words[1])),
        "senses": (len(senses[0]), len(senses[1])),
        "earlier senses changed": len(changed & senses[0].keys()),
        "pronunciations": (len(ipa[0]), len(ipa[1])),
        "earlier pronunciations changed or merged": sum(ipa[1].get(key) != row for key, row in ipa[0].items()),
        "headwords without IPA": len(words[1].keys() - {row[1] for row in ipa[1].values()}),
        "senses without example": sum(not (row[5] or "").strip() for row in senses[1].values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("commit", help="commit that holds the database before the change")
    parser.add_argument("--database", type=Path, default=iv.DB)
    args = parser.parse_args()
    content = subprocess.run(["git", "show", f"{args.commit}:{iv.DB.name}"], cwd=iv.ROOT, check=True,
                             stdout=subprocess.PIPE).stdout
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / iv.DB.name
        path.write_bytes(content)
        with (closing(sqlite3.connect(path)) as baseline,
              closing(sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as current):
            report = audit(baseline, current, iv.read_inputs())
    for name, value in report.items():
        print(f"{name}: " + (f"{value[0]:,} -> {value[1]:,}" if isinstance(value, tuple) else f"{value:,}"))
    print("OK: the database equals the baseline plus the reviewed records")


if __name__ == "__main__":
    main()
