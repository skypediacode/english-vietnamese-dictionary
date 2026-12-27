"""Apply the reviewed corrections of older entries (data/audit/*.jsonl) to the dictionary.

The subject vocabularies are corrected in data/<subject>/ and applied by integrate_vocabulary.py. Everything else is
corrected here: one JSON object per line, with the row id, the old value and the new value. A row that holds neither
value stops the run, so a correction can never overwrite something it was not written for. All files are applied in one
transaction, after integrate_vocabulary.py. Repeating the command writes nothing.

    {"op": "ipa", "id": 312578, "word": "port", "old": "/ˈpɔrt/", "new": "/pɔːt/", "why": "american", "source": "..."}

op          id refers to         old / new
ipa         pronunciations.id    transcription
ipa_delete  pronunciations.id    transcription / -
meaning     word_definitions.id  definitions.definition
pos         word_definitions.id  definitions.pos
example     word_definitions.id  word_definitions.example
sense_delete word_definitions.id definitions.definition / -
sense_add   -                    - / definition, with "pos" and "example"; "ipa" as well if the headword is new
rename      words.id             headword; other corrections of the entry keep naming the old one
merge       words.id             headword / existing headword; "keep" lists the sense ids that move, the rest is deleted

To correct a row again, edit its line: put the published value in "was" (a list) and the better one in "new".
"""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import unicodedata

import integrate_vocabulary as iv

AUDIT = iv.DATA / "audit"
IPA_OPS = {"ipa", "ipa_delete"}
SENSE_OPS = {"meaning", "pos", "example", "sense_delete"}
WORD_OPS = {"rename", "merge"}
SENSE = """SELECT w.word, w.id AS word_id, d.definition AS meaning, d.pos, wd.example, d.sub_pos, d.id AS definition_id
           FROM word_definitions wd JOIN words w ON w.id = wd.word_id JOIN definitions d ON d.id = wd.definition_id
           WHERE wd.id = ?"""
IPA = "SELECT w.word, w.id AS word_id, p.ipa FROM pronunciations p JOIN words w ON w.id = p.word_id WHERE p.id = ?"
REFERENCES = "SELECT count(*) FROM word_definitions WHERE definition_id = ?"


def read_corrections(folder=AUDIT):
    corrections, seen = [], {}
    for path in sorted(folder.glob("*.jsonl")):
        with path.open(encoding="utf8") as source:
            for number, line in enumerate(source, 1):
                item = json.loads(line)
                label = f'{path.name}:{number} ({item.get("word")})'
                op = item.get("op")
                iv.require(op in IPA_OPS | SENSE_OPS | WORD_OPS | {"sense_add"} and item.get("word") and item.get("why"),
                           f"Invalid correction: {label}")
                key = (op, item["id"]) if op != "sense_add" else (op, item["word"], item["pos"], item["new"])
                iv.require(key not in seen, f"Corrected twice: {label} and {seen.get(key)}")
                seen[key] = label
                if not op.endswith("_delete"):
                    new = item["new"]
                    iv.require(new == unicodedata.normalize("NFC", new).strip() and new and new != item.get("old"),
                               f"Invalid new value: {label}")
                    iv.require(op != "ipa" or iv.valid_ipa(new), f"Invalid IPA: {label}")
                corrections.append({**item, "label": label})
    for kind, others in (("ipa_delete", IPA_OPS), ("sense_delete", SENSE_OPS)):
        for op, row_id, *_ in [key for key in seen if key[0] == kind]:
            iv.require(not any((other, row_id) in seen for other in others - {kind}),
                       f"Deleted and corrected: {seen[op, row_id]}")
    # Headwords change last, so that every other correction finds the entry it was written for.
    return sorted(corrections, key=lambda item: item["op"] in WORD_OPS)


class Correction:
    def __init__(self, db, corrections):
        self.db = db
        self.respelt = {item["old"]: item["new"] for item in corrections if item["op"] in WORD_OPS}
        self.superseded = set()
        self.words = set()

    def apply(self, item):
        """Make one correction; return False when it is already in place."""
        op, row_id = item["op"], item.get("id")
        if op == "sense_add":
            return self.add_sense(item)
        if op in WORD_OPS:
            return self.respell(item)
        row = self.db.execute(IPA if op in IPA_OPS else SENSE, (row_id,)).fetchone()
        if row is None and op.endswith("_delete"):
            return False
        iv.require(row is not None and row["word"] in (item["word"], self.respelt.get(item["word"])),
                   f'Row missing or of another word: {item["label"]}')
        field = {"ipa_delete": "ipa", "sense_delete": "meaning"}.get(op, op)
        if not op.endswith("_delete") and row[field] == item["new"]:
            return False
        iv.require(row[field] in (item["old"], *item.get("was", [])), f'Unexpected current value: {item["label"]}')
        self.words.add(row["word_id"])
        if op == "ipa":
            self.db.execute("UPDATE pronunciations SET ipa = ? WHERE id = ?", (item["new"], row_id))
        elif op == "ipa_delete":
            self.db.execute("DELETE FROM pronunciations WHERE id = ?", (row_id,))
        elif op == "example":
            self.db.execute("UPDATE word_definitions SET example = ? WHERE id = ?", (item["new"], row_id))
        elif op == "sense_delete":
            self.db.execute("DELETE FROM word_definitions WHERE id = ?", (row_id,))
            self.superseded.add(row["definition_id"])
        else:
            self.redefine(row_id, row, **{field: item["new"]})
        return True

    def redefine(self, sense_id, row, meaning=None, pos=None):
        """Change a definition in place, so its id survives, unless other words share it or the new one exists."""
        meaning, pos = meaning or row["meaning"], pos or row["pos"]
        existing = self.db.execute("""SELECT id FROM definitions WHERE definition = ? AND pos = ? AND sub_pos IS ?
                                      AND definition_lang = 'vi' ORDER BY id LIMIT 1""",
                                   (meaning, pos, row["sub_pos"])).fetchone()
        if existing is None and self.db.execute(REFERENCES, (row["definition_id"],)).fetchone()[0] == 1:
            self.db.execute("UPDATE definitions SET definition = ?, pos = ? WHERE id = ?",
                            (meaning, pos, row["definition_id"]))
            return
        definition_id = existing["id"] if existing else self.db.execute(
            "INSERT INTO definitions (definition, pos, sub_pos) VALUES (?, ?, ?)", (meaning, pos, row["sub_pos"]),
        ).lastrowid
        self.db.execute("UPDATE word_definitions SET definition_id = ? WHERE id = ?", (definition_id, sense_id))
        self.superseded.add(row["definition_id"])

    def respell(self, item):
        word_id, keep = item["id"], set(item.get("keep", []))
        row = self.db.execute("SELECT word FROM words WHERE id = ?", (word_id,)).fetchone()
        if (row is None and item["op"] == "merge") or (row and row["word"] == item["new"]):
            return False
        iv.require(row is not None and row["word"] == item["old"], f'Unexpected headword: {item["label"]}')
        target = self.db.execute("SELECT id FROM words WHERE word = ?", (item["new"],)).fetchone()
        iv.require((target is None) == (item["op"] == "rename"), f'Wrong operation, rename or merge: {item["label"]}')
        if target is None:
            self.db.execute("UPDATE words SET word = ? WHERE id = ?", (item["new"], word_id))
            return True
        senses = self.db.execute("SELECT id, definition_id FROM word_definitions WHERE word_id = ?", (word_id,)).fetchall()
        iv.require(keep <= {sense["id"] for sense in senses}, f'Sense of another word kept: {item["label"]}')
        for sense in senses:
            if sense["id"] in keep:
                self.db.execute("UPDATE word_definitions SET word_id = ? WHERE id = ?", (target["id"], sense["id"]))
            else:
                self.db.execute("DELETE FROM word_definitions WHERE id = ?", (sense["id"],))
                self.superseded.add(sense["definition_id"])
        self.db.execute("DELETE FROM pronunciations WHERE word_id = ?", (word_id,))
        self.db.execute("DELETE FROM words WHERE id = ?", (word_id,))
        self.words.discard(word_id)
        return True

    def add_sense(self, item):
        word = self.db.execute("SELECT id FROM words WHERE word IN (?, ?)",
                               (item["word"], self.respelt.get(item["word"], item["word"]))).fetchone()
        if word is None:
            iv.require(iv.valid_ipa(item.get("ipa", "")), f'New headword without IPA: {item["label"]}')
            word = {"id": self.db.execute("INSERT INTO words (word, lang_code) VALUES (?, 'en')", (item["word"],)).lastrowid}
            self.db.execute("INSERT INTO pronunciations (word_id, ipa) VALUES (?, ?)", (word["id"], item["ipa"]))
        for row in self.db.execute(iv.SENSES, (word["id"],)):
            if (row["pos"], row["definition"]) == (item["pos"], item["new"]):
                iv.require(row["example"] == item["example"], f'Sense exists with another example: {item["label"]}')
                return False
        definition_id = iv.Integration.definition(self, item["new"], item["pos"], None)
        self.db.execute("INSERT INTO word_definitions (word_id, definition_id, example) VALUES (?, ?, ?)",
                        (word["id"], definition_id, item["example"]))
        return True

    def validate(self, orphans):
        self.db.executemany("DELETE FROM definitions WHERE id = ? AND NOT EXISTS "
                            "(SELECT 1 FROM word_definitions WHERE definition_id = definitions.id)",
                            [(row_id,) for row_id in sorted(self.superseded)])
        iv.require({row[0] for row in self.db.execute(iv.ORPHANS)} <= orphans, "New orphaned definitions")
        for word_id in self.words:
            for table in ("pronunciations", "word_definitions"):
                iv.require(self.db.execute(f"SELECT 1 FROM {table} WHERE word_id = ?", (word_id,)).fetchone(),
                           f"Headword {word_id} lost its last row in {table}")
        iv.require([tuple(row) for row in self.db.execute("PRAGMA integrity_check")] == [("ok",)],
                   "SQLite integrity check failed")
        iv.require(not self.db.execute("PRAGMA foreign_key_check").fetchall(), "Foreign key check failed")


def run(db, corrections, apply=False, verify=False):
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("BEGIN IMMEDIATE")
    with db:
        before = {table: db.execute(iv.TABLE_QUERY.format(table)).fetchone()[0] for table in iv.TABLES}
        orphans = {row[0] for row in db.execute(iv.ORPHANS)}
        correction, done = Correction(db, corrections), Counter()
        # A transcription can move to a value that another row of the word gives up in the same run: retry it afterwards.
        while corrections:
            waiting = []
            for item in corrections:
                try:
                    done[item["op"] if correction.apply(item) else "already in place"] += 1
                except sqlite3.IntegrityError as error:
                    waiting.append((item, error))
            iv.require(len(waiting) < len(corrections), f'{waiting and waiting[0]}')
            corrections = [item for item, _ in waiting]
        correction.validate(orphans)
        after = {table: db.execute(iv.TABLE_QUERY.format(table)).fetchone()[0] for table in iv.TABLES}
        iv.require(not verify or set(done) <= {"already in place"}, f"Expected zero writes, found {dict(done)}")
        if not apply:
            db.rollback()
    return {"before": before, "after": after, "corrections": dict(done)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("dry-run", "apply", "verify"))
    parser.add_argument("--database", type=Path, default=iv.DB)
    args = parser.parse_args()
    db = args.database.resolve(strict=True)
    corrections = read_corrections()
    if args.command == "apply":
        with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True)) as destination:
            report = run(destination, corrections, apply=True)
    else:
        with closing(sqlite3.connect(":memory:")) as copy:
            with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as source:
                source.backup(copy)
            report = run(copy, corrections, verify=args.command == "verify")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
