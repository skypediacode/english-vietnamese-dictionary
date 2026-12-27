#!/usr/bin/env python3
"""Compare every English pronunciation with references and propose corrections. See data/ipa/README.md.

    python scripts/ipa/audit_ipa.py report  [--database DB] [--out FOLDER]
    python scripts/ipa/audit_ipa.py propose [--database DB] [--out FOLDER]

`report` prints counts per class. `propose` also writes accepted.jsonl (for data/audit/), review.tsv (disagreements for a
person) and unconfirmed.tsv. The database is only read.
"""
import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from compose import LETTERS, compose, derive, plural, split
from notation import AMERICAN_REGIONS, C, american_spelling, borrow_secondary, cognate, defects, diaphone, distance, house, nuclei, respell, same, stress, strip, tokens, valid
from references import ROOT, Espeak, References

FOREIGN_REGIONS = {"Huế", "Hà-Nội", "Hà-Tĩnh", "Saigon", "Vinh"}
INDEPENDENT = {"wiktionary-rp": "wiktionary", "wiktionary-us": "wiktionary"}
STRONG = {"hand", "reviewed", "audited"}


class Audit:
    def __init__(self, db, references):
        self.db, self.refs, self.memo = db, references, {}
        self.tags_of = defaultdict(set)
        for word, pos in db.execute("SELECT w.word, d.pos FROM words w JOIN word_definitions wd ON wd.word_id = w.id "
                                    "JOIN definitions d ON d.id = wd.definition_id WHERE w.lang_code = 'en'"):
            self.tags_of[word.lower()].add({"adv": "D", "noun": "N", "verb": "V", "adj": "A"}.get(pos, pos))

    def tags(self, word):
        return self.tags_of.get(word.lower(), set())

    def verified(self, word):
        """British readings of a single word that a reference supports, best first."""
        if word not in self.memo:
            found = [ipa for ipa, _ in self.refs.get(word)]
            if not found and word.endswith(("'s", "s'")):
                found = [plural(ipa) if word.endswith("'s") else ipa for ipa in self.verified(word[:-2] if word.endswith("'s") else word[:-1])[:1]]
            if not found:
                found = [ipa for ipa, _ in derive(word, lambda base: [ipa for ipa, _ in self.refs.get(base)][:1]) if self.heard(word, ipa)]
            self.memo[word] = found
        return self.memo[word]

    def heard(self, word, ipa):
        """eSpeak NG agrees: same stress and nearly the same sounds. Without eSpeak nothing is confirmed this way."""
        said = self.refs.say(word)
        return bool(said) and distance(ipa, said) <= .15 * nuclei(ipa) + .1 and (stress(ipa) == stress(said) or " " in ipa)

    def component(self, word, verb=False):
        readings = self.refs.homographs.get(word)
        if readings:
            wanted = "V" if verb else "N"
            return next((ipa for tags, ipa in readings if wanted in tags), readings[0][1])
        found = self.verified(word)
        return found[0] if found else None

    def alternatives(self, word):
        """Further readings of a component that at least two sources give."""
        return [entry[0] for entry in self.candidates(word) if len(entry[1] - {"american"}) > 1 and entry[0] != self.component(word)][:3]

    def composed(self, word, old):
        """The phrase built from verified words; a word with several readings takes the one nearest to the row."""
        chosen = {}
        build = lambda: compose(word, self.tags, lambda part, verb: chosen.get(part) or self.component(part, verb))
        best, parts = build()
        old = respell(old)
        for part in sorted(set(parts) - set(self.refs.homographs)) if best and old else ():
            for ipa in self.alternatives(part):
                before, chosen[part] = chosen.get(part), ipa
                other = build()[0]
                if distance(other, old) < distance(best, old):
                    best = other
                else:
                    chosen[part] = before
        return best

    def candidates(self, word, old=""):
        """-> [(ipa, set of independent sources, label)]"""
        merged = []
        if re.search("[ -]", word):
            for ipa, source in self.refs.get(word):
                if source in STRONG:
                    return [(ipa, {source}, source)]
            ipa = self.composed(word, old)
            return [(ipa, {"components"}, "components")] if ipa else []
        for _, ipa in self.refs.homographs.get(word, []):
            merged.append([ipa, {"hand"}, "homograph"])
        for ipa, source in self.refs.get(word):
            kind = INDEPENDENT.get(source, source)
            for entry in merged:
                if same(entry[0], ipa):
                    entry[1].add(kind)
                    break
            else:
                merged.append([ipa, {kind}, source])
        if not merged:
            for ipa, base in derive(word, lambda b: self.verified(b)[:3]):
                if valid(ipa):
                    merged.append([ipa, {"derived"}, f"derived:{base}"])
        for entry in merged:
            if self.heard(word, entry[0]):
                entry[1].add("espeak")
            if any(cognate(ipa, entry[0]) for ipa, _ in self.refs.us(word)):
                entry[1].add("american")
        return merged

    def judge(self, word, ipa, region):
        """-> (class, new ipa or None, source label, confidence)"""
        if region in FOREIGN_REGIONS:
            return "vietnamese-word", None, "headword", "delete"
        problems, spelt = defects(ipa, region), respell(ipa, word)
        if region in AMERICAN_REGIONS:
            fixed = " ".join(strip(ipa).split())
            return ("us-malformed" if problems and "stress-position" not in problems else "us-ok"), None, "", ""
        phrase = bool(re.search("[ -]", word))
        if len(word) < 6 and not phrase and self.initialism(word, spelt):
            return "ok", None, "letters", ""
        options = self.candidates(word, ipa)
        if not phrase and american_spelling(word, spelt):
            problems.append("american")
        clean = not defects(f"/{spelt}/") and (phrase or not american_spelling(word, spelt))
        if phrase:
            return self.judge_phrase(word, ipa, spelt, clean, options)
        for new, sources, label in options:
            if same(spelt, new):
                return ("ok", None, label, "") if not problems and clean else ("format", spelt if clean else new, label, "high")
        match = [option for option in options if cognate(ipa, option[0])]
        if match:
            new, sources, label = max(match, key=lambda option: (len(option[1] & STRONG), len(option[1]), -distance(spelt, option[0])))
            new = borrow_secondary(new, spelt)
            trusted = sources & STRONG or sources != {"derived"}
            if not problems and not self.american_only(word, spelt, options):
                return "variant", None, label, ""
            return "american" if "american" in problems else "vowel-or-weak-form", new, label, "high" if trusted else "medium"
        if options and clean and not problems and not options[0][1] & STRONG and self.heard(word, spelt):
            return "supported", None, "espeak", ""
        if options:
            new, sources, label = max(options, key=lambda option: (len(option[1] & STRONG), len(option[1]), -distance(spelt, option[0])))
            nearest = min(distance(spelt, option[0]) for option in options)
            backed = bool(sources & STRONG) or len(sources) >= 2
            kind = "stress" if nearest == 0 else "sounds"
            if label.startswith("derived") and len({option[2] for option in options}) > 1:
                return "disagreement", spelt if clean and problems else None, label, "review"  # which base word is not certain
            if clean and nearest < 1 or kind == "stress" and "derived" in sources:
                backed = bool(sources & STRONG)  # a plausible reading that no reference lists is not replaced by a similar one
            said = self.refs.say(word)
            if not backed and said and distance(spelt, said) >= .6 * nuclei(said) and distance(new, said) <= .2 * nuclei(said) + .15 and stress(new) == stress(said):
                backed = True  # the row is far from the spelling, while the regular derivation is close to it
            if backed and (problems or nearest >= 1 or kind == "stress"):
                return kind, new, label, "medium"
            return "disagreement", spelt if clean and problems else None, label, "review"
        if not problems:
            return ("supported" if self.heard(word, spelt) else "unconfirmed"), None, "", ""
        if clean:
            return "format", spelt, "notation", "high" if self.heard(word, spelt) else "format-only"
        converted = self.anglicise(word, ipa)
        if converted and self.heard(word, converted):
            return "american", converted, "notation+espeak", "medium"
        said = self.refs.say(word)
        if converted and said and "american" in problems and distance(converted, said) <= .4 * nuclei(said) and distance(converted, spelt) <= nuclei(said):
            return "american", converted, "notation", "medium"  # the row's own reading in British symbols; eSpeak only rules out garbage
        return "unresolved", None, "", "review"

    @staticmethod
    def initialism(word, ipa):
        return tokens(ipa) == tokens("".join(LETTERS.get(letter, "?") for letter in word.lower()))

    def american_only(self, word, spelt, options):
        """The sounds match an American reference and no British one, as /kæsl/ or /ədˈvænst/ do."""
        return any(distance(ipa, spelt) == 0 for ipa, _ in self.refs.us(word)) and all(distance(o[0], spelt) for o in options if o[1] - {"derived"})

    def judge_phrase(self, word, ipa, spelt, clean, options):
        problems = defects(ipa)
        words = split(word)
        joined = " " in word and len(spelt.split()) < len(word.split())
        if not options:
            if not problems and not joined:
                return "unconfirmed", None, "", ""
            return ("format", spelt, "notation", "format-only") if clean and not joined else ("unresolved", None, "", "review")
        new, sources, label = options[0]
        if word.endswith(" to") and spelt.endswith("tə"):
            new = re.sub("tuː$", "tə", new)  # both forms are in use at the end of a headword
        gap, short = distance(spelt, new), nuclei(new) - nuclei(spelt)
        if sources & STRONG:
            return ("ok", None, label, "") if strip(ipa) == new or not problems and gap <= .5 else ("phrase", new, label, "high")
        if not valid(new):
            return "unresolved", None, label, "review"
        truncated = short >= 2 or short == 1 and gap >= 1
        if gap == 0:
            if not problems and not joined and spelt.count("ˈ") <= 1 + spelt.count(" "):
                return "ok", None, label, ""
            return "phrase-format", new, label, "high"
        if diaphone(ipa) == diaphone(new):
            return ("phrase-american", new, label, "high") if problems or joined or gap >= .8 else ("variant", None, label, "")
        if truncated:
            return "phrase-truncated", new, label, "high" if diaphone(new).endswith(diaphone(ipa)[-3:]) or problems else "medium"
        near = gap <= .35 * nuclei(new) + .3
        said = self.refs.say(word)
        spoken = said and distance(new, said) <= .3 * nuclei(new) + .2
        if problems or joined or spoken and gap >= 1 and not near:
            if near or spoken:
                return "phrase-sounds", new, label, "medium"
            return "disagreement", spelt if clean and not joined else None, label, "review"
        return ("variant" if near else "disagreement"), None, label, "" if near else "review"

    @staticmethod
    def anglicise(word, ipa):
        """A mechanical British reading of an American one; used only where eSpeak confirms the result."""
        s = respell(ipa).replace("oʊ", "əʊ").replace("ɾ", "t").replace("ɚ", "ər").replace("ɝː", "ɜːr").replace("ɝ", "ɜːr")
        w = word.lower()
        if "u" in w or "o" in w:
            s = re.sub(f"([ˈˌ]{C}*)ə(?!ʊ)", r"\1ʌ", s)
        if w.startswith("un"):
            s = re.sub("^([ˈˌ]?)ən", r"\1ʌn", s)
        if "o" in w and "ar" not in w and "al" not in w:
            s = re.sub("ɑː?(?!r|ɪ|ʊ)", "ɒ", s)
        s = s.replace("lli", "li") if "lless" not in w else s
        for old, new in (("[eɛ]r(?![ˈˌ]?@)", "eə"), ("[ɪi]ː?r(?![ˈˌ]?@)", "ɪə"), ("ʊr(?![ˈˌ]?@)", "ʊə"), ("ɔː?r(?![ˈˌ]?@)", "ɔː"), ("ɔ(?![ːɪ])", "ɔː"),
                         ("ɑ(?![ːɪʊ])", "ɑː"), ("(?<![ˈˌ])(?<![ˈˌ]#)(?<![ˈˌ]##)ɜː(?=z?$|[ˈˌ])", "ə"), ("([ˈˌ]#*)i(?!ː|ə)", r"\1iː"),
                         ("([ˈˌ]#*)u(?!ː|ə)", r"\1uː"), (r"([lpbtdkɡmnfs])\1", r"\1")):
            s = re.sub(old.replace("@", "[ɪiːeæɑɒɔʊuʌɜəaoɛ]").replace("#", C), new, s)
        if w.endswith("ing"):
            s = re.sub("[ɪiə]n$", "ɪŋ", s)
        if re.search("ar[aeiouy]|air", w) and not re.search("er|ear", w):
            s = re.sub("(?<=e)r(?=[ɪiəeæ])", "@", s).replace("e@", "eər" if re.search("are|air|ary|aria", w) else "ær")
        s = house(word, f"/{s}/")
        return s if valid(s) else None


def rows(db):
    return db.execute("SELECT p.id, w.word, p.ipa, p.region FROM pronunciations p JOIN words w ON w.id = p.word_id "
                      "WHERE w.lang_code = 'en' ORDER BY p.id").fetchall()


def judge_rows(audit, table):
    """-> [(row, verdict, readings, eSpeak)]; the last two only for rows that go to a person."""
    out = []
    for id_, word, ipa, region in table:
        verdict = audit.judge(word, ipa, region)
        shown = verdict[3] in ("review", "format-only")
        options = " ".join(f"/{o[0]}/ ({'+'.join(sorted(o[1]))})" for o in audit.candidates(word, ipa)) if shown else ""
        out.append(((id_, word, ipa, region), verdict, options, audit.refs.say(word) or "" if shown or verdict[0] == "unconfirmed" else ""))
    return out


def open_audit(path):
    global AUDIT
    AUDIT = Audit(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True), References())
    return AUDIT


def judge_part(table):
    return judge_rows(AUDIT, table)


def run(judged):
    """-> (proposals, review rows, unconfirmed rows, counts)"""
    changes, review, unconfirmed, counts = {}, [], [], Counter()
    by_word = defaultdict(list)
    for (id_, word, ipa, region), (kind, new, source, confidence), options, said in judged:
        counts[kind] += 1
        value = None if confidence == "delete" else f"/{new}/" if new else ipa
        if value and value != ipa:
            changes[id_] = {"op": "ipa", "id": id_, "word": word, "old": ipa, "new": value, "why": kind, "source": source, "confidence": confidence}
        if confidence in ("review", "format-only"):
            review.append((id_, word, value, region or "", kind, options, said))
        elif kind == "unconfirmed":
            unconfirmed.append((id_, word, ipa, region or "", said))
        by_word[word].append((id_, ipa, value, region))
    for word, entries in by_word.items():  # equal rows, and an unlabelled row that repeats a labelled British one
        labelled = {value for _, _, value, region in entries if region and region not in AMERICAN_REGIONS}
        seen, kept = set(), any(value for _, _, value, _ in entries)
        for id_, old, value, region in sorted(entries, key=lambda e: (e[3] is None, e[0])):
            if value and (value, region) not in seen and not (region is None and value in labelled) or not kept:
                seen.add((value, region))
                continue
            changes[id_] = {"op": "ipa_delete", "id": id_, "word": word, "old": old, "why": "duplicate" if value else "vietnamese-word",
                            "source": "headword", "confidence": "high"}
            counts["duplicate" if value else "vietnamese-row"] += 1
    return [changes[id_] for id_ in sorted(changes)], review, unconfirmed, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["report", "propose"])
    parser.add_argument("--database", type=Path, default=ROOT / "dictionary_en_vi.db")
    parser.add_argument("--out", type=Path, default=ROOT / "tmp/ipa")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    db = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    if not Espeak.load():
        print("eSpeak NG is not installed (pip install espeakng-loader): nothing is confirmed by it.")
    table = rows(db)
    with ProcessPoolExecutor(args.jobs, initializer=open_audit, initargs=(str(args.database),)) as pool:
        parts = [table[start:start + 2000] for start in range(0, len(table), 2000)]
        judged = [item for part in pool.map(judge_part, parts) for item in part]
    accepted, review, unconfirmed, counts = run(judged)
    for kind, count in counts.most_common():
        print(f"{kind:22}{count:>8,}")
    print(f"{'proposals':22}{len(accepted):>8,}\n{'to review':22}{len(review):>8,}")
    if args.mode == "propose":
        args.out.mkdir(parents=True, exist_ok=True)
        with open(args.out / "accepted.jsonl", "w", encoding="utf8", newline="\n") as file:
            file.writelines(json.dumps(item, ensure_ascii=False) + "\n" for item in accepted)
        for name, lines in (("review", review), ("unconfirmed", unconfirmed)):
            with open(args.out / f"{name}.tsv", "w", encoding="utf8", newline="\n") as file:
                file.writelines("\t".join(map(str, line)) + "\n" for line in lines)


if __name__ == "__main__":
    main()
