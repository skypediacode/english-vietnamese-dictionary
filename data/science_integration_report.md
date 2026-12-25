# Mathematics, chemistry and biology integration

The reviewed records in [`mathematics`](mathematics/mathematics_en_vi.jsonl), [`chemistry`](chemistry/chemistry_en_vi.jsonl) and [`biology`](biology/biology_en_vi.jsonl) extend the [physics enrichment](physics/integration_report.md). The baseline is commit `41560c9`.

| Database | Before | After |
| --- | ---: | ---: |
| English headwords | 106,555 | 109,350 |
| Vietnamese definition rows | 160,139 | 163,701 |
| Word–definition links (senses), all with examples | 177,683 | 181,288 |
| IPA pronunciation rows | 110,506 | 113,310 |
| File size (bytes) | 44,953,600 | 46,088,192 |

Actions can overlap. Each cell gives primary records + spelling variants.

| Applied action | Mathematics | Chemistry | Biology | Total |
| --- | ---: | ---: | ---: | ---: |
| Records | 1,457 + 29 | 1,459 + 45 | 2,108 + 86 | 5,184 |
| Headwords added | 852 + 13 | 794 + 28 | 1,058 + 50 | 2,795 |
| Senses added | 1,098 + 23 | 979 + 36 | 1,393 + 76 | 3,605 |
| Existing meanings corrected | 155 + 4 | 339 + 4 | 367 + 6 | 875 |
| Existing examples replaced | 351 + 6 | 473 + 8 | 692 + 10 | 1,540 |
| Existing IPA rows corrected | 181 + 13 | 184 + 9 | 305 + 18 | 710 |
| Alternative IPA rows added | 2 + 0 | 6 + 0 | 3 + 1 | 12 |
| POS labels corrected | 0 + 0 | 0 + 0 | 2 + 0 | 2 |

## Method

- **Scope.** School and first-year university vocabulary. Terms already covered by an equivalent physics sense were left out. A sense shared by two of the subjects is stored once.
- **Meanings.** The target is the terminology of the current Vietnamese school curriculum; for chemistry the international name comes first and the older Vietnamese name second (`calcium; canxi`). The textbooks themselves were not available to check against. Nouns were compared with Vietnamese Wikipedia titles and Wiktionary translations, and every difference was read. An existing gloss was kept when the new wording added nothing.
- **Examples.** All new sentences were written for this dictionary. For 22 records nothing needed to change. Everyday senses such as `bird` and `stomach` keep their simple original sentence.
- **Review.** Separate AI reviewers read every record of each subject and checked the statements and calculations. No subject teacher has reviewed the data. The 60 findings were assessed one by one, and all but one were applied.
- **Pronunciation.** IPA is British. The headwords use 4,239 distinct words. 2,268 already had a transcription here that a reference (Wiktionary's British or unlabelled entries, or Britfone) confirms, and 538 were taken from one. 145 were confirmed for stress only. 1,167 were transcribed or corrected by hand; 647 of these are in none of the references and have had no independent confirmation. The other 121 are letter names, function words, or existing transcriptions with weaker support, each read individually. Phrases are joined from their words. A second pass compared every record with the database and replaced 230 older transcriptions that were truncated, malformed or American, such as `/ hɑɪˈpɑːθəsəs/` for `null hypothesis`. Older transcriptions that are valid British forms were kept, and rows labelled American stay beside an added British one. Entries outside these three datasets, including some from the physics set, still contain American transcriptions.

## Integration and checks

- `integrate_vocabulary.py` replaces the former physics script. It applies all subjects in one transaction, finds each reviewed existing sense by a fingerprint of its POS and gloss, and stops if two records claim one sense.
- The audit against the baseline found every original headword, sense link ID and schema object. Only planned rows changed. The 412 unlinked definitions and 17 duplicate link groups that existed before are unchanged.
- A repeat run writes nothing. SQLite integrity and foreign keys are clean, and every headword has IPA.

## Reproduction

```sh
python scripts/database/integrate_vocabulary.py dry-run --plan plan.json
python scripts/database/integrate_vocabulary.py apply
python scripts/database/optimize_dictionaries.py
python scripts/database/integrate_vocabulary.py verify
```

To extend a subject, add or edit records in its JSONL file and repeat these commands. A new subject also needs an entry in `SUBJECTS`. After an edit that rewords a published sense, set `prior` to the fingerprint of the published text (`fingerprint(pos, definition)` in the script). The records use the repository's [CC BY-SA 4.0 license](../LICENSE) and [attribution](../ATTRIBUTION.md).
