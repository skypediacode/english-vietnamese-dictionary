# English–Vietnamese Dictionary & SQLite Database
![Entries](https://img.shields.io/badge/entries-121%2C099-green)
![Senses](https://img.shields.io/badge/senses-196%2C154-orange)
![IPA](https://img.shields.io/badge/IPA%20coverage-100%25-green)
![License](https://img.shields.io/badge/license-CC%20BY--SA%204.0-blue)

[Tiếng Việt](README.md) | **English**

A free, open-source **English–Vietnamese dictionary**, available both as a **fast online dictionary** and as a **downloadable SQLite database** for developers. It contains 121,099 English words and expressions, 196,154 word senses with Vietnamese definitions, an English example sentence for every sense, and IPA pronunciation for every headword.

### 🔎 [Open the online dictionary → skypedia.top/tu-dien](https://skypedia.top/tu-dien/)

[![Screenshot of the English–Vietnamese online dictionary showing the entry “record”](.github/assets/screenshot.png)](https://skypedia.top/tu-dien/?q=record)

---

## ✨ Online dictionary

The website is a static page hosted on Vercel. The dictionary runs in your browser, with no server, account, ads or tracking.

- **Instant search with autocomplete**: case-insensitive lookup of words, phrasal verbs and idioms, with keyboard navigation.
- **Complete entries**: IPA (with UK/US labels where the data has them), part of speech, numbered Vietnamese senses and an example sentence for each sense.
- **Pronunciation audio** from your browser's built-in voices (Web Speech API), with British and American English where available.
- **Shareable links**: every entry has its own URL, for example [`?q=give+up`](https://skypedia.top/tu-dien/?q=give+up).
- **Suggestions for missing words**: existing base forms (e.g. *happier → happy*) and nearby headwords.
- **Related expressions**: phrases that start with the headword (e.g. *give → give up, give in…*).
- **Light and dark themes**: follows your system setting, with a manual toggle.

How it works: at build time the database becomes small JSON files sorted by headword, plus an index. The browser downloads only the index and the files a query needs (typically about 20 KB for the first lookup); there is no server. The search core lives in [`core/`](core/README.md) and is shared with [skypedia.top/tu-dien](https://skypedia.top/tu-dien). See [`web/README.md`](web/README.md) for the architecture, measurements and build instructions.

## 📊 Database statistics

| Metric | Count |
| --- | --- |
| English headwords (`words`) | 121,099 |
| …of which multi-word expressions (phrasal verbs, idioms, phrases) | 21,904 |
| Vietnamese definitions (`definitions`) | 178,159 |
| Word–definition pairs / senses (`word_definitions`) | 196,154 |
| Example sentences | 196,154 (100% of senses) |
| IPA pronunciations (`pronunciations`) | 122,959 (every headword has at least one) |
| File size | ~48.6 MiB (SQLite 3, UTF-8, page size 4096) |

The general physics enrichment integrates **2,858 headword–POS–sense records** across 39 topics. It adds **1,666 primary headwords**, **1,880 physics senses**, and corrects **70 existing meanings**. Spelling variants account for a further **60 headwords**, **68 senses**, and **11 meaning corrections**. See the [integration report](data/physics/integration_report.md).

The mathematics, chemistry and biology enrichment integrates **5,024 headword–POS–sense records** (1,457, 1,459 and 2,108). It adds **2,704 primary headwords** and **3,470 senses**, and corrects **861 existing meanings**. Spelling variants account for a further **91 headwords** and **135 senses**. See the [integration report](data/science_integration_report.md).

The literature and linguistics, history, geography, archaeology and anthropology, and Earth science enrichment integrates **7,495 headword–POS–sense records** (2,172, 1,315, 1,572, 1,054 and 1,382). It adds **3,619 primary headwords** and **4,794 senses**, and corrects **1,849 existing meanings**. Spelling variants account for a further **170 headwords** and **257 senses**. See the [integration report](data/humanities_integration_report.md).

The philosophy, psychology, sociology, education and political science enrichment integrates **3,826 headword–POS–sense records** (495, 941, 634, 924 and 832). It adds **3,137 primary headwords** and **3,606 senses**, and corrects **170 existing meanings**. Spelling variants account for a further **150 headwords** and **200 senses**. See the [integration report](data/social_sciences_integration_report.md).

The multidisciplinary enrichment (technology and engineering; economics, business and law; medicine and health; agriculture, food and manufacturing; arts, culture and sports) integrates **6,669 headword–POS–sense records** (1,441, 1,720, 1,300, 986 and 1,222). It adds **4,357 primary headwords** and **5,950 senses**, and corrects **571 existing meanings**. Spelling variants account for a further **286 headwords** and **367 senses**. See the [integration report](data/multidisciplinary_integration_report.md).

A full audit in December 2026 screened every entry and corrected about 47,000 transcriptions, 9,900 meanings and 12,500 examples of older entries, mostly notation and punctuation. The review was done with AI and reference data, not by human experts. See the [audit report](data/comprehensive_dictionary_audit_report.md) and the [open questions](data/comprehensive_dictionary_open_questions.md).

> [!TIP]
> See [`stats.md`](stats.md) for details of the data cleaning and optimisation process.

## 🚀 Download

- **Direct download:** [`dictionary_en_vi.db`](https://github.com/skypediacode/english-vietnamese-dictionary/raw/main/dictionary_en_vi.db) (~48.6 MiB)
- **Command line:**

```bash
curl -L -o dictionary_en_vi.db \
  https://github.com/skypediacode/english-vietnamese-dictionary/raw/main/dictionary_en_vi.db
sqlite3 dictionary_en_vi.db "SELECT COUNT(*) FROM words;"
```

- **Clone the repository:** `git clone https://github.com/skypediacode/english-vietnamese-dictionary.git`

## 🗂️ Database schema

Full DDL with comments: [`schema.sql`](schema.sql).

```text
words ──< word_definitions >── definitions
  │
  └──< pronunciations
```

| Table | Columns | Notes |
| --- | --- | --- |
| `words` | `id`, `word`, `lang_code` | English headword or expression (`lang_code = 'en'`). Mostly lower-case; proper nouns keep their capitals (`Monday`, `English`). Unique index on `(word, lang_code)`. |
| `definitions` | `id`, `definition`, `pos`, `sub_pos`, `definition_lang` | Vietnamese definition text and part-of-speech code. |
| `word_definitions` | `id`, `word_id`, `definition_id`, `example` | One row per sense. `id` order is the sense order. `example` is an English sentence. |
| `pronunciations` | `id`, `word_id`, `ipa`, `region` | IPA transcription. `region` is optional (`UK`, `uk`, `BrE`, `US`, `NAmE`, `General-American`, `Received-Pronunciation`, …). |

**Part-of-speech codes (`definitions.pos`)**: `N` noun, `V` verb, `A` adjective, `D` adverb, `E` preposition, `C` conjunction, `P` pronoun, `O` interjection, `M` numeral, `Z` affix, `S` phrase, `X` other/abbreviation. Later enrichments also use spelled-out labels: `idiom`, `phrase`, `name`, `adv`, `noun`, `verb`, `adj`, `abbrev`, `prefix`, `pron`.

## 🛠️ SQL examples

<details open>
<summary><b>1. Look up a word (senses in dictionary order)</b></summary>

```sql
SELECT d.pos, d.definition, wd.example
FROM words w
JOIN word_definitions wd ON wd.word_id = w.id
JOIN definitions d ON d.id = wd.definition_id
WHERE w.word = 'hello'
ORDER BY wd.id;
```

</details>

<details>
<summary><b>2. Pronunciations of a word</b></summary>

```sql
SELECT p.ipa, p.region
FROM words w
JOIN pronunciations p ON p.word_id = w.id
WHERE w.word = 'computer';
-- /kəmˈpjurər/     General-American
-- /kəmˈpjuːtə(r)/  Received-Pronunciation
```

</details>

<details>
<summary><b>3. Prefix search / autocomplete (uses the index)</b></summary>

```sql
-- A range condition uses idx_words_unique; LIKE 'un%' would scan the whole table
-- because LIKE is case-insensitive while the index is case-sensitive.
SELECT word
FROM words
WHERE word >= 'un' AND word < 'uo'
ORDER BY word
LIMIT 20;
```

</details>

<details>
<summary><b>4. Case-insensitive lookup</b></summary>

```sql
SELECT id, word FROM words WHERE word = 'monday' COLLATE NOCASE;
-- returns both "monday" and "Monday"
```

</details>

<details>
<summary><b>5. Search inside Vietnamese definitions</b></summary>

```sql
SELECT w.word, d.definition
FROM words w
JOIN word_definitions wd ON wd.word_id = w.id
JOIN definitions d ON d.id = wd.definition_id
WHERE d.definition LIKE '%động vật%'
LIMIT 10;
```

</details>

<details>
<summary><b>6. Phrasal verbs and idioms that start with a word</b></summary>

```sql
SELECT word FROM words
WHERE word >= 'give ' AND word < 'give!'
ORDER BY word;
-- give a hand, give away, give back, give in, give up, …
```

</details>

## 👩‍💻 Integration examples

**Python** (standard library):

```python
import sqlite3

con = sqlite3.connect("file:dictionary_en_vi.db?mode=ro", uri=True)

def lookup(word):
    return con.execute(
        """SELECT d.pos, d.definition, wd.example
           FROM words w
           JOIN word_definitions wd ON wd.word_id = w.id
           JOIN definitions d ON d.id = wd.definition_id
           WHERE w.word = ? ORDER BY wd.id""",
        (word,),
    ).fetchall()

print(lookup("beautiful"))
# [('A', 'Đẹp; hay.', 'That is a beautiful sunset over the lake.'), ...]
```

**Node.js** ([better-sqlite3](https://github.com/WiseLibs/better-sqlite3)):

```js
import Database from 'better-sqlite3';

const db = new Database('dictionary_en_vi.db', { readonly: true });
const senses = db.prepare(`
  SELECT d.pos, d.definition, wd.example
  FROM words w
  JOIN word_definitions wd ON wd.word_id = w.id
  JOIN definitions d ON d.id = wd.definition_id
  WHERE w.word = ? ORDER BY wd.id`);

console.log(senses.all('give up'));
```

**Mobile / read-only storage:** the file is stored in SQLite WAL journal mode. If you ship it inside read-only app assets, convert it once with `sqlite3 dictionary_en_vi.db "PRAGMA journal_mode=DELETE;"` (or copy it to writable storage before opening it).

## 💻 Use cases

- 📖 **Dictionaries**: online or offline dictionary apps and websites.
- 🎓 **Language learning tools**: flashcards, spaced repetition (SRS), quizzes.
- 🤖 **NLP & AI**: bilingual lexicon, evaluation data, tokenizer and translation experiments.
- 👨‍💻 **Software integration**: editor plugins, browser extensions, automation scripts.

## 📚 Data sources & attribution

Built upon the original **[MinhQND Dictionary](https://github.com/minhqnd/dictionary)** (CC BY-SA 4.0), with these enhancements:

- Added and upgraded learner-friendly example sentences (100% coverage, 18,636 fragment examples replaced with complete exact-headword sentences).
- Standardised and added IPA pronunciations.
- Used **[OVDP](https://sourceforge.net/projects/ovdp/)** to fix over 15,000 corrupted English entries.
- Added over 1,350 common English idioms and over 3,000 phrasal verbs with natural Vietnamese translations, examples and Oxford IPA.
- Data cleanup: removed many invalid words and orphaned definitions; backfilled all missing English IPA pronunciations.

**Original references:** MinhQND Dictionary, Wiktionary, vntk/dictionary, Hồ Ngọc Đức's Vietnamese Dictionary, WikDict.
See [`ATTRIBUTION.md`](ATTRIBUTION.md) for full licensing details.

## ❓ FAQ

- **Can I use this in a commercial project?**
  Yes, if you comply with CC BY-SA 4.0: give attribution (see `ATTRIBUTION.md`) and share derivative data under the same licence.
- **What format is the database?**
  Standard SQLite 3. It works with any SQLite library (Python `sqlite3`, Node.js, Room on Android, `sqflite` on Flutter, and others).
- **Does it support Vietnamese → English lookup?**
  The website searches English headwords only. You can search the Vietnamese definition text with SQL (example 5), but there is no dedicated Vietnamese index.

## 🤝 Contributing

Corrections to definitions, examples or IPA are very welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md), and report problems through [GitHub Issues](https://github.com/skypediacode/english-vietnamese-dictionary/issues). There are templates for data corrections and website bugs.

## 📄 License & author

The database and repository are licensed under **[Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/)**.

**Author**: [Skypedia](mailto:skypediacode@gmail.com)

**📊 [Statistics](stats.md) · 📄 [Schema](schema.sql) · 🌐 [Online dictionary](https://skypedia.top/tu-dien/)**
