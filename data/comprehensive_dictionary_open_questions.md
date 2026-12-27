# Comprehensive audit: open questions

What the [audit](comprehensive_dictionary_audit_report.md) found but did not settle. All of it is published. Terms without a settled Vietnamese equivalent are listed in the earlier [multidisciplinary open questions](multidisciplinary_open_questions.md).

## Meanings that are probably wrong

| Entry | Published meaning | Problem |
| --- | --- | --- |
| `golden` | Là gà. | garbled; intended meaning unknown |
| `scholar` | Ghuôi ỉ. | garbled; perhaps the slang sense "thủ khoa" |
| `pussy` | Luây nhuyền pussy. | garbled; perhaps the catkin sense, which the entry already has |
| `bay` (verb) | Từ lóng (trái nghĩa bám): Học sinh thi rớt. | no such sense known |
| `incident` | Vụ ném bom thành ph. | cut off |
| `important` | Self-importance. | English, doubtful sense |
| `burp` (verb), `fen` (verb), `discommons` | Bur. / Fain. / Discommon. | English fragments; the entries have other senses |
| `drinks` | Liên quan đến rượu. | not a meaning of the plural |
| `de` | Làm, thực hiện. | only sense; looks wrong |
| `sam` | Tâm hồn, tâm trí. | only sense; not confirmed |
| `seen` | Đắt, cân. | not a sense of *see* |
| `unbuilt` | Bị phá sạch, bị san phẳng. | belongs to *unbuild* |
| `berlina` | six senses of *Berlin* | wrong entry |
| `cried` (noun) | Tiếng kêu… | belongs to *cry* |
| `aggressive` (noun) | Sự gây sự, sự gây hấn. | belongs to *aggression* |
| `india` | Người da đỏ (ở Bắc-Mỹ). | belongs to *Indian* |
| `go one` | Một cách để khuyến khích ai đó. (Go on) | should probably be *go on* |
| `matched` | # Quá khứ và phân từ quá khứ của match | stray `#`; QuickVocab filters this exact text |
| `understride`, `undercreep`, `unbethink`, `unget` | short literal glosses | rare words; no reliable source found |

Offensive senses of some words are missing. Adding and labelling them is an editorial decision.

## Examples

- **5,104 placeholder examples** say only that an entry points to another ("The entry X points to Y."). Most belong to rare forms.
- **About 5,000 noun sentences, 2,000 adjective or adverb sentences and 900 verb sentences** follow a template. They are mostly grammatical but bland or odd. The counts are estimates.

## Pronunciation

- **7,450 transcriptions have no independent confirmation.** They are well formed and were kept. Rare technical terms and names dominate.
- **4,485 conflict with weak or split evidence.** About 330 of the single words still use American symbols (`potentiality`, `osteocyte`) or end in `/ɪn/` or `/lli/`, because no reference supports a British reading.
- **81 American rows** hold several readings in one field (`/ˈækɜːr/, /ˈeɪkɜːr/`).
- Most phrase transcriptions are built from their words. Their stress is regular and has not been checked against recordings.

List the current rows with `python scripts/ipa/audit_ipa.py propose --out <folder>`.

## Structure

- 412 rows in `definitions` belong to no word. They have no effect on any product.
- Some terms were added by two subject vocabularies with nearly the same sense (`condenser`, `latex`, `acid rain`, `bioethanol`). Both were kept.
- 1,635 meanings contain no Vietnamese letters. A sample was mostly legitimate; the rest was not read one by one.
