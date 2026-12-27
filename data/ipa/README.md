# Pronunciation references

Reference data for `scripts/ipa/`, which compares every English transcription in the dictionary with independent sources. These files are evidence, not a replacement for the dictionary: a reading that a reference does not list is kept if it is well formed.

| File | Content | Source and licence |
| --- | --- | --- |
| `britfone.tsv.gz` | 16,205 British readings | [Britfone](https://github.com/JoseLlarena/Britfone), MIT |
| `wiktionary.tsv.gz` | 170,330 broad transcriptions, labelled `british`, `american` or `unmarked` | [English Wiktionary](https://en.wiktionary.org), CC BY-SA 4.0 |
| `cmudict.tsv.gz` | 135,166 American readings (ARPAbet) | [CMUdict](https://github.com/cmusphinx/cmudict), BSD 2-clause |
| `readings.tsv` | about 10,000 readings that settle a word | this project |
| `homographs.tsv` | 162 words with several correct readings (`lead`, `wind`) and their parts of speech | this project |

In `readings.tsv`, `hand` marks a reading written or chosen by an AI reviewer. `audited` marks an earlier proposal that eSpeak NG or the former transcription supports. No phonetician has checked either group.

[eSpeak NG](https://github.com/espeak-ng/espeak-ng) (GPLv3) is optional supporting evidence. It guesses from spelling, so it can confirm or veto a reading, but its output is never written into the dictionary. CMUdict is American and also only supports a reading.

## House style

British and non-rhotic: `/ɪ iː i e æ ɑː ɒ ɔː ʊ uː u ʌ ɜː ə eɪ aɪ ɔɪ əʊ aʊ ɪə eə ʊə/`, `ɡ r tʃ dʒ`, and a final `(r)` where it is spelt (`/ˈwɔːtə(r)/`). `ˈ` and `ˌ` stand before the syllable; a lone monosyllable has none. Words of a phrase are separated by spaces. Rows whose region is `US`, `NAmE` or `General-American` stay American.

`scripts/ipa/notation.py` converts symbols that mean the same thing (`ɹ` → `r`, `ɛ` → `e`, `ʃən` → `ʃn`), finds structural defects and measures the distance between two readings phoneme by phoneme. `/i/` and `/ɪ/`, or `/ə/` and `/ɪ/` in a weak syllable, count as nearly equal.

## Commands

```bash
python scripts/ipa/audit_ipa.py report                  # counts per class
python scripts/ipa/audit_ipa.py propose --out <folder>  # accepted.jsonl, review.tsv, unconfirmed.tsv
python -m unittest discover -s scripts/ipa
```

The database is only read; a full run takes about 15 seconds. Install the optional evidence with `pip install espeakng-loader` in a virtual environment. Without it fewer rows are confirmed and fewer corrections are proposed.

Look through `accepted.jsonl`, append the lines you accept to `data/audit/pronunciations.jsonl`, and run `python scripts/database/correct_dictionary.py apply`. To settle a word for good, add it to `readings.tsv`; the tests check its notation.

## Classes

| Class | Meaning | Result |
| --- | --- | --- |
| `ok`, `variant` | equal to a reference, or an accepted variant of one | kept |
| `supported` | no reference confirms it, eSpeak NG agrees | kept |
| `unconfirmed` | well formed, no evidence either way | kept, listed in `unconfirmed.tsv` |
| `format`, `phrase-format` | same sounds, other notation or misplaced marks | corrected |
| `american`, `phrase-american` | American reading in a row without a region | corrected |
| `sounds`, `stress`, `vowel-or-weak-form`, `phrase-sounds`, `phrase-truncated` | conflicts with the references | corrected if the evidence is strong enough |
| `disagreement`, `unresolved` | conflicts, but the evidence does not decide | kept, listed in `review.tsv` |

A clean single word is replaced only if a reviewed or hand reading, or two independent sources, contradict it by at least one phoneme. A garbled one may also be replaced by a regular derivation when eSpeak NG agrees with its stress and sounds. Phrases are built from the verified readings of their words. Each correction records the class (`why`) and the evidence (`source`).

## Limitations

- References and eSpeak NG can share an error, so `ok` means "agrees with a reference", not "verified by a person".
- Unlabelled Wiktionary readings are used unless they show American features; a few may still be American.
- Phrase stress is regular (main stress on the last word unless the compound is known). Idiomatic stress can differ.
- Regular derivation is wrong for some words (`hydrometer`, `photographer`). That is why it needs further support.
