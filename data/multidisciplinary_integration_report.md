# Multidisciplinary integration

The reviewed records in [`technology-engineering`](technology-engineering/technology-engineering_en_vi.jsonl), [`economics-business-law`](economics-business-law/economics-business-law_en_vi.jsonl), [`medicine-health`](medicine-health/medicine-health_en_vi.jsonl), [`agriculture-food`](agriculture-food/agriculture-food_en_vi.jsonl) (with manufacturing) and [`arts-culture-sports`](arts-culture-sports/arts-culture-sports_en_vi.jsonl) follow the [physics](physics/integration_report.md), [science](science_integration_report.md), [humanities](humanities_integration_report.md) and [social sciences](social_sciences_integration_report.md) enrichments. The baseline is commit `6c2ee34`. What is still uncertain is listed in [open questions](multidisciplinary_open_questions.md).

| Database | Before | After |
| --- | ---: | ---: |
| English headwords | 116,426 | 121,069 |
| …of which contain a space | 18,209 | 21,920 |
| Vietnamese definition rows | 172,349 | 178,319 |
| Word–definition links (senses), all with examples | 190,145 | 196,462 |
| IPA pronunciation rows | 120,397 | 125,044 |
| File size (bytes) | 49,102,848 | 51,027,968 |

Actions can overlap. Each cell gives primary records + spelling variants.

| Applied action | Technology | Economics, law | Medicine | Agriculture, food | Arts, sports | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Records | 1,441 + 45 | 1,720 + 75 | 1,300 + 84 | 986 + 54 | 1,222 + 112 | 7,039 |
| Headwords added | 861 + 28 | 1,097 + 52 | 988 + 75 | 735 + 42 | 676 + 89 | 4,643 |
| Senses added | 1,286 + 44 | 1,505 + 74 | 1,185 + 83 | 894 + 54 | 1,080 + 112 | 6,317 |
| Existing meanings corrected | 124 + 1 | 143 + 1 | 101 + 1 | 68 + 0 | 135 + 0 | 574 |
| Existing examples replaced | 155 + 1 | 215 + 1 | 115 + 1 | 91 + 0 | 142 + 0 | 721 |
| Existing IPA rows corrected | 95 + 8 | 163 + 8 | 58 + 3 | 34 + 6 | 48 + 10 | 433 |
| Alternative IPA rows added | 2 + 0 | 2 + 1 | 1 + 0 | 0 + 1 | 1 + 0 | 8 |
| POS labels corrected | 4 + 0 | 1 + 0 | 0 + 0 | 1 + 0 | 4 + 0 | 10 |

Seventy pronunciations in the earlier physics, mathematics, biology, archaeology, Earth science and geography datasets were also corrected, mostly acronyms and names. The table does not count them.

## Method

- **Scope.** General and undergraduate vocabulary. About 11,500 candidate terms were looked up first; about two fifths were left out, mostly because the dictionary already covered them. A sense shared by several subjects is stored once. Different meanings of one word stay separate: `consolidation`, for example, has a financial and a medical sense.
- **Meanings.** Terms were compared with Vietnamese Wikipedia titles, Wiktionary translations and AGROVOC, and with how often they occur in Vietnamese Wikipedia text. 1,216 of the 6,671 primary records have no Vietnamese term that occurs there; most are explanatory glosses.
- **Law and medicine.** Common-law concepts without a Vietnamese counterpart are described and labelled `thông luật` rather than equated with a Vietnamese institution. Medical entries define terms and give no treatment or dosage advice.
- **Examples.** All sentences were written for this dictionary.
- **Review.** Separate AI reviewers read every record. Their 1,610 findings were read and applied. No lawyer, doctor, engineer or other specialist has reviewed the data.
- **Pronunciation.** IPA is British. The headwords use 5,618 distinct words. For 3,945 the transcription agrees with, or comes from, a reference (Wiktionary's British or unlabelled entries, or Britfone); 192 are confirmed for stress only and 105 were chosen between conflicting references. 1,317 were transcribed or chosen by hand; 930 of these are in none of the references and 70 only in American form, so they have had no independent confirmation. The other 59 are letter names and function words. Phrases are joined from their words.
- **Acronyms.** Each was marked as read letter by letter (`URL`) or as a word (`RAM`). A unit test pins the readings that are easiest to get wrong.
- **Spelling.** British spelling is primary. American spellings are separate headwords.
- **Verb forms.** `felt`, `lent`, `spat` and `infected` gained specialist senses, so their past-tense senses were added too.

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
python scripts/database/audit_vocabulary.py 6c2ee34
python -m unittest discover -s scripts/database
```

To extend a subject, follow the [science report](science_integration_report.md#reproduction). The records use the repository's [CC BY-SA 4.0 license](../LICENSE) and [attribution](../ATTRIBUTION.md).
