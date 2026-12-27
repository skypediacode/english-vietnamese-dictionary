# Comprehensive dictionary audit

Finished on 27 December 2026. The baseline is commit `6417a65`. Every entry was screened automatically; closer reading was limited to entries that looked wrong or risky. What is still open is in [open questions](comprehensive_dictionary_open_questions.md).

All review was done by AI models. No lexicographer, phonetician or teacher has checked the result, so the audit does not state an accuracy rate.

## Result

| Database | Before | After |
| --- | ---: | ---: |
| English headwords | 121,069 | 121,099 |
| …of which contain a space | 21,920 | 21,904 |
| Vietnamese definition rows | 178,319 | 178,159 |
| Word–definition links (senses), all with examples | 196,462 | 196,154 |
| IPA pronunciation rows | 125,044 | 122,959 |
| File size (bytes) | 51,027,968 | 50,929,664 |

| Corrections | Older entries | Reviewed subject records |
| --- | ---: | ---: |
| Transcriptions changed | 44,840 | 315 |
| Transcriptions removed (duplicates, Vietnamese words) | 2,115 | – |
| Meanings changed | 9,788 | 67 |
| Examples replaced | 12,500 | 1 |
| Parts of speech changed | 410 | – |
| Senses added | 131 | – |
| Senses removed | 409 | – |
| Headwords renamed | 126 | – |
| Headwords merged into the correct entry | 26 | – |

Most changes are notation or punctuation: 6,954 of the meaning corrections only repair punctuation, and many transcriptions keep their sounds and change from American or mixed symbols to the house style.

## What was wrong

- **Pronunciation.** American readings in entries without a region (`report /rɪˈpɔrt/`), wrong symbols (`outside /ˌɑʊtˈsɑɪd/`), stress marks inside a syllable, `-ing` written `/ɪn/`, phrases whose transcription stopped after the first word, and plain errors (`points /pwæt/`, `tears /tiːrz/`).
- **Headwords.** An old conversion had turned a final `y` into `i` in about 140 headwords (`elasticiti of demand`, `whi`) and in thousands of examples.
- **Meanings.** Leftover punctuation and markup, English text in place of a translation, truncated or garbled glosses, and entries that only said "see X" without a meaning.
- **Examples.** Sentences for another sense or word class, template sentences that made no sense, and sentences about the word itself.
- **Structure.** Duplicate senses and transcriptions, wrong word classes, and missing basic words such as `which`, `his` and `these`.

## Screening before and after

A finding is a suspicion raised by a rule, not a confirmed error.

| Check | Before | After |
| --- | ---: | ---: |
| American features in a row without an American region | 18,487 | 513 |
| Symbols outside the house style | 14,044 | 467 |
| Stray punctuation in a meaning | 7,346 | 0 |
| Stress mark inside a syllable | 6,797 | 21 |
| Placeholder example | 6,151 | 5,104 |
| Damaged spelling (`i` for `y`) | 5,097 | 7 |
| Meaning without Vietnamese letters | 2,303 | 1,635 |
| Malformed transcription | 2,075 | 90 |
| Duplicate transcription | 1,467 | 0 |
| `-ing` written `/ɪn/` | 1,269 | 107 |
| No stress mark | 1,192 | 60 |
| Inflected verb after a modal in an example | 332 | 0 |
| Unbalanced brackets | 325 | 0 |
| Example starting in lower case | 306 | 0 |
| Markup in a meaning | 150 | 2 |
| Empty meaning | 44 | 0 |
| Duplicate sense | 18 | 0 |
| Transcription of a Vietnamese word | 10 | 0 |
| Broken characters | 5 | 0 |

The 7 remaining "damaged spellings" are correct names such as `Lao Cai`. Many of the 1,635 meanings without Vietnamese letters are legitimate loan terms or formulas.

## Pronunciation evidence

[`data/ipa/README.md`](ipa/README.md) describes the references, licences and rules. After the corrections the 122,959 rows are classified as follows:

| Class | Rows |
| --- | ---: |
| Agrees with a reference | 95,402 |
| Accepted variant | 3,745 |
| Supported by eSpeak NG only | 9,083 |
| American row, structure checked only | 2,636 |
| Unconfirmed, kept | 7,450 |
| Conflict that the evidence does not settle, kept | 4,485 |
| Other (rows with further notation proposals, American rows with several readings in one field) | 158 |

## How it was done

1. `screen_dictionary.py` checked every row. The IPA pipeline compared every transcription with Britfone, Wiktionary, CMUdict and the reviewed records; eSpeak NG only confirmed or vetoed a reading.
2. Suspicious meanings, examples and headwords were read and corrected in batches. An unclear case was left alone and recorded.
3. Corrections of older entries are in [`data/audit/`](audit/), one line per change with the old value, the new value and the reason. Corrections of subject records are in their own files.
4. `correct_dictionary.py` applies them in one transaction and refuses a row that no longer holds the expected value.

## Checks

- `audit_vocabulary.py 6417a65` replays the subject records and the corrections on the baseline and gets exactly the published rows.
- `integrate_vocabulary.py verify` and `correct_dictionary.py verify` plan no further writes. SQLite integrity and foreign keys are clean, and the schema is unchanged.
- 12 database tests, 17 pronunciation tests, 18 search core tests and the browser checks of the standalone website pass.

## Keeping it clean

```bash
python scripts/database/screen_dictionary.py --strict     # fails if a solved defect returns
python scripts/ipa/audit_ipa.py report                    # pronunciation classes
python scripts/database/correct_dictionary.py dry-run     # preview data/audit/
```

New vocabulary should pass the first two commands before it is published. To correct an older entry, add a line to `data/audit/`; the format is described at the top of `correct_dictionary.py`.
