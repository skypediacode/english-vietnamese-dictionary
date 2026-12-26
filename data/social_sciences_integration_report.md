# Social sciences and philosophy integration

The reviewed records in [`philosophy`](philosophy/philosophy_en_vi.jsonl) (with ethics and logic), [`psychology`](psychology/psychology_en_vi.jsonl) (with cognitive science), [`sociology`](sociology/sociology_en_vi.jsonl) (with social research), [`education`](education/education_en_vi.jsonl) and [`political-science`](political-science/political-science_en_vi.jsonl) (with international relations) follow the [physics](physics/integration_report.md), [science](science_integration_report.md) and [humanities](humanities_integration_report.md) enrichments. The baseline is commit `9b62d4f`.

| Database | Before | After |
| --- | ---: | ---: |
| English headwords | 113,139 | 116,426 |
| …of which contain a space | 15,448 | 18,209 |
| Vietnamese definition rows | 168,758 | 172,349 |
| Word–definition links (senses), all with examples | 186,339 | 190,145 |
| IPA pronunciation rows | 117,106 | 120,397 |
| File size (bytes) | 47,742,976 | 49,102,848 |

Actions can overlap. Each cell gives primary records + spelling variants.

| Applied action | Philosophy | Psychology | Sociology | Education | Political science | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 495 + 14 | 941 + 48 | 634 + 68 | 924 + 30 | 832 + 49 | 4,035 |
| Headwords added | 430 + 12 | 717 + 30 | 553 + 49 | 725 + 25 | 712 + 34 | 3,287 |
| Senses added | 474 + 14 | 875 + 47 | 599 + 65 | 889 + 29 | 769 + 45 | 3,806 |
| Existing meanings corrected | 16 + 0 | 53 + 1 | 29 + 2 | 28 + 0 | 44 + 3 | 176 |
| Existing examples replaced | 21 + 0 | 66 + 1 | 31 + 3 | 35 + 1 | 63 + 4 | 225 |
| Existing IPA rows corrected | 21 + 1 | 33 + 6 | 12 + 10 | 15 + 1 | 38 + 11 | 148 |
| Alternative IPA rows added | 1 + 0 | 4 + 0 | 0 + 0 | 0 + 0 | 1 + 1 | 7 |
| POS labels corrected | 0 + 0 | 3 + 0 | 0 + 0 | 1 + 0 | 0 + 0 | 4 |

## Method

- **Scope.** School and undergraduate vocabulary. About 8,100 candidate terms were looked up first; about half were left out, mostly because the dictionary, including the nine earlier subject datasets, already covered them. A sense shared by several of the five subjects is stored once. Different meanings of one word stay separate: `accommodation`, for example, has a psychological and an educational sense.
- **Meanings.** Terms were compared with Vietnamese Wikipedia titles and Wiktionary translations, and with how often they occur in Vietnamese Wikipedia text. Of 4,333 Vietnamese terms checked during review, 1,499 do not occur there; most are explanatory glosses, but some are names of specialist concepts (such as `constructive alignment` or `rentier state`) for which no settled Vietnamese term was found. Few Vietnamese academic sources were available online.
- **Examples.** All sentences were written for this dictionary. Political, religious and ethnic subjects are described neutrally.
- **Offensive and dated terms** such as `moron` and `feeble-minded` carry a label.
- **Review.** Separate AI reviewers read every record. Their 299 findings were assessed and applied. No specialist or teacher has reviewed the data.
- **Pronunciation.** IPA is British. The headwords use 3,178 distinct words. For 2,319 the transcription agrees with, or comes from, a reference (Wiktionary's British or unlabelled entries, or Britfone); 80 are confirmed for stress only and 43 were chosen between conflicting references. 708 were transcribed or chosen by hand; 427 of these are in none of the references and 24 only in American form, so they have had no independent confirmation. The other 28 are letter names and function words. Phrases are joined from their words.
- **Spelling.** British spelling is primary. American spellings are separate headwords.

## Integration and checks

- `audit_vocabulary.py` replays the records on the baseline and requires the result to equal the published database row by row. Every original headword, sense link ID and schema object is present, and only planned rows changed.
- Garbled, truncated or American transcriptions of the headwords concerned were replaced; the former values are kept in `bad_ipa`. Acceptable variants stay.
- A repeat run writes nothing. SQLite integrity and foreign keys are clean, and every headword has IPA and every sense an example.

## Reproduction

```sh
python scripts/database/integrate_vocabulary.py dry-run --plan plan.json
python scripts/database/integrate_vocabulary.py apply
python scripts/database/optimize_dictionaries.py
python scripts/database/integrate_vocabulary.py verify
python scripts/database/audit_vocabulary.py 9b62d4f
python -m unittest discover -s scripts/database
```

To extend a subject, follow the [science report](science_integration_report.md#reproduction). The records use the repository's [CC BY-SA 4.0 license](../LICENSE) and [attribution](../ATTRIBUTION.md).
