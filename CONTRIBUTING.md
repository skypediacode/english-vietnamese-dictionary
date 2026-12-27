# Contributing

Thank you for helping improve the English–Vietnamese dictionary. / Cảm ơn bạn đã góp phần cải thiện từ điển Anh–Việt!

## Reporting data problems

The quickest way to help is to report wrong or missing data:

1. Look the word up in the [online dictionary](https://skypedia.top/tu-dien/).
2. Open a **[Dictionary data correction](https://github.com/skypediacode/english-vietnamese-dictionary/issues/new?template=data-correction.yml)** issue with the headword, the current text and your proposed correction.

Please give a source for corrections where possible. All contributed data is published under [CC BY-SA 4.0](LICENSE), so only submit text you wrote yourself or that is compatibly licensed. Do not copy from copyrighted dictionaries.

## Changing the database

`dictionary_en_vi.db` is the authoritative data source. If you open a pull request that changes it:

- Keep the existing schema (see [`schema.sql`](schema.sql)) so that existing users' queries keep working.
- Describe what changed and how (a script in `scripts/database/` is preferred over manual edits).
- Run `python scripts/database/optimize_dictionaries.py` (integrity check, `ANALYZE`, `VACUUM`).
- Subject vocabulary comes from the reviewed records in `data/<subject>/<subject>_en_vi.jsonl`. Edit those, then run `python scripts/database/integrate_vocabulary.py dry-run`, `apply` and `verify`, and `python -m unittest discover -s scripts/database`. `python scripts/database/audit_vocabulary.py <commit>` proves that nothing else changed since a commit. See the [science](data/science_integration_report.md), [humanities](data/humanities_integration_report.md), [social sciences](data/social_sciences_integration_report.md) and [multidisciplinary](data/multidisciplinary_integration_report.md) reports.
- Everything else is corrected in `data/audit/*.jsonl`, one line per change with the old and the new value. Run `python scripts/database/correct_dictionary.py dry-run`, `apply` and `verify` after `integrate_vocabulary.py`. The format is described at the top of the script; see the [audit report](data/comprehensive_dictionary_audit_report.md).
- Before publishing, run `python scripts/database/screen_dictionary.py --strict` and, if pronunciations changed, `python scripts/ipa/audit_ipa.py report` and `python -m unittest discover -s scripts/ipa` (see [`data/ipa/README.md`](data/ipa/README.md)).
- Update the statistics in `README.md`, `README.en.md` and `stats.md` if counts change.

The website rebuilds automatically from the database on every push to `main`. Skypedia (https://skypedia.top/tu-dien) keeps serving the commit it last synchronised; see [`core/README.md`](core/README.md).

## Working on the website

The website lives in [`web/`](web/README.md); search and data building live in [`core/`](core/README.md), which Skypedia also uses:

```bash
cd web
pnpm install --frozen-lockfile
pnpm run build:db  # derive the search data from ../dictionary_en_vi.db (Node 22.13+)
pnpm run build     # build web/dist
pnpm run dev       # http://localhost:8080/, rebuilds and reloads the page when src/ changes
pnpm run serve     # http://localhost:8080/
pnpm run test:core # unit and parity tests of ../core
pnpm test          # end-to-end checks in headless Chrome
```

Keep it dependency-light: plain HTML, CSS and JavaScript, with no frameworks.
