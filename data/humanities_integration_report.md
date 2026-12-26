# Humanities, geography and Earth science integration

The reviewed records in [`literature-linguistics`](literature-linguistics/literature-linguistics_en_vi.jsonl), [`history`](history/history_en_vi.jsonl), [`geography`](geography/geography_en_vi.jsonl), [`archaeology-anthropology`](archaeology-anthropology/archaeology-anthropology_en_vi.jsonl) and [`earth-sciences`](earth-sciences/earth-sciences_en_vi.jsonl) follow the [physics](physics/integration_report.md) and [science](science_integration_report.md) enrichments. The baseline is commit `770eeb9`.

| Database | Before | After |
| --- | ---: | ---: |
| English headwords | 109,350 | 113,139 |
| …of which contain a space | 12,545 | 15,448 |
| Vietnamese definition rows | 163,701 | 168,758 |
| Word–definition links (senses), all with examples | 181,288 | 186,339 |
| IPA pronunciation rows | 113,310 | 117,106 |
| File size (bytes) | 46,088,192 | 47,742,976 |

Actions can overlap. Each cell gives primary records + spelling variants.

| Applied action | Literature, linguistics | History | Geography | Archaeology, anthropology | Earth sciences | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 2,172 + 84 | 1,315 + 52 | 1,572 + 61 | 1,054 + 51 | 1,382 + 46 | 7,789 |
| Headwords added | 903 + 45 | 396 + 26 | 983 + 40 | 561 + 34 | 776 + 25 | 3,789 |
| Senses added | 1,289 + 74 | 492 + 38 | 1,258 + 57 | 776 + 48 | 979 + 40 | 5,051 |
| Existing meanings corrected | 618 + 10 | 585 + 8 | 185 + 2 | 202 + 2 | 259 + 5 | 1,876 |
| Existing examples replaced | 870 + 10 | 814 + 14 | 300 + 4 | 273 + 3 | 395 + 6 | 2,689 |
| Existing IPA rows corrected | 128 + 13 | 92 + 9 | 93 + 7 | 56 + 4 | 162 + 12 | 576 |
| Alternative IPA rows added | 3 + 2 | 3 + 0 | 0 + 1 | 1 + 1 | 0 + 1 | 12 |
| POS labels corrected | 3 + 0 | 3 + 0 | 5 + 0 | 3 + 0 | 0 + 0 | 14 |

## Method

- **Scope.** School and first-year university vocabulary. A sense that an earlier science dataset already covers was left out, and a sense shared by several of the five subjects is stored once. Different meanings of one word stay separate: `basin`, for example, has a landform, a sedimentary and a structural sense.
- **Meanings.** Nouns were compared with Vietnamese Wikipedia titles, Wiktionary translations and AGROVOC, and every difference was read. How often a term occurs in Vietnamese Wikipedia text was used to choose between names. Textbooks and printed specialist dictionaries were not available. An existing gloss was kept when the new wording added nothing, and every rewritten gloss was read again so that a general meaning is not narrowed to a specialist one.
- **Examples.** All new sentences were written for this dictionary. For about 50 senses of everyday words such as `wind` and `village` the simple original sentence was kept.
- **Offensive and dated terms** such as `coolie` carry a label.
- **Review.** Separate AI reviewers read every record. Their 583 findings were assessed and applied, a few with different wording. No specialist or teacher has reviewed the data.
- **Pronunciation.** IPA is British. The headwords use 6,354 distinct words. For 4,390 the transcription agrees with, or comes from, a reference (Wiktionary's British or unlabelled entries, or Britfone); 266 are confirmed for stress only and 94 were chosen between conflicting references. 1,576 were transcribed or chosen by hand; 1,030 of these are in none of the references and 66 only in American form, so they have had no independent confirmation. The other 28 are letter names and function words. Phrases are joined from their words.
- **Accents and spelling.** British spelling is primary. American spellings and forms without accents (`coup d'etat`) are separate headwords, because search does not ignore accents.

## Repairs to older data

- A phrase whose stored pronunciation covers only part of it is now recognised and replaced (`truncated_ipa`). This repaired `periodic table`.
- 108 physics transcriptions copied the spelling letter by letter, such as `/ˈlɒrənts fɒrkɛ/` for `Lorentz force`, and 2 of `Ampère-Maxwell law` were garbled. They were live since the physics enrichment. The former values are kept in `bad_ipa`.
- About 700 phrases outside the reviewed datasets still have truncated pronunciations (fewer syllables than words), and other old entries still contain American transcriptions.

## Integration and checks

- The audit against the baseline found every original headword, sense link ID and schema object. Only planned rows changed. Five duplicate pronunciation rows were merged.
- A repeat run writes nothing. SQLite integrity and foreign keys are clean, and every headword has IPA and every sense an example.
- `python -m unittest discover -s scripts/database` checks the pronunciation rules and the published datasets: no truncated phrase, and no longer word without a stress mark.

## Reproduction

```sh
python scripts/database/integrate_vocabulary.py dry-run --plan plan.json
python scripts/database/integrate_vocabulary.py apply
python scripts/database/optimize_dictionaries.py
python scripts/database/integrate_vocabulary.py verify
python -m unittest discover -s scripts/database
```

To extend a subject, follow the [science report](science_integration_report.md#reproduction). The records use the repository's [CC BY-SA 4.0 license](../LICENSE) and [attribution](../ATTRIBUTION.md).
