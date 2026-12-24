# Dictionary core

UI-independent modules for data building, search, entry presentation, speech and the offline copy. No framework and no packages. Two sites use them:

- this repository's [`web/`](../web/README.md) (https://tudienenvi.vercel.app/);
- [Skypedia](https://github.com/skypediacode/skypedia) (https://skypedia.top/tu-dien), which keeps a copy in `src/dictionary/core/`.

**This folder and `dictionary_en_vi.db` are the source of truth.** Never edit Skypedia's copy.

| Module | Content |
| --- | --- |
| `build-data.mjs` | Node ≥ 22.13: SQLite database → `index.json` + shards |
| `dictionary.js` | `createDictionary({ baseUrl, fetch })`: `lookup`, `suggest`, `related`, `existing`, `alternatives` |
| `entry.js` | Part-of-speech names, pronunciation/sense grouping, headword emphasis, base forms |
| `text.js` | `fold()` (case, apostrophes, whitespace, NFC) and code point order |
| `offline.js` | `createOfflineStore()`: opt-in copy in Cache Storage; `store.fetch` reads it |
| `speech.js` | British/American voices through the Web Speech API |
| `*.d.ts` | Types for TypeScript users |

## Data format

`index.json` holds `format`, `version`, `stats`, the sizes and, for every shard, its first key. `<version>/<n>.json` is an array of entries `{ w, s, i? }` (word; senses `{ p, d, sp?, e? }` in source order; pronunciations `[ipa, region?]`), sorted by `(fold(w), w)`. Shards are about 48 KiB (≈14 KiB compressed) and one key never spans two, so:

- an exact lookup is one binary search in the index and one shard;
- suggestions and related expressions are a short forward scan from the same place;
- `version` is a hash of the shard contents, so shards are served as immutable and only `index.json` is revalidated.

Changing the format means raising `FORMAT` in `build-data.mjs` and `dictionary.js` together. Each site deploys its own data with its own code, so the two sites never need to change at the same moment.

## Tests

```bash
node --test "core/test/*.test.mjs"              # or: cd web && pnpm run test:core
PARITY_STEP=3 node --test core/test/parity.test.mjs   # denser sample of the real database
```

`parity.test.mjs` compares the client's answers with the SQL queries the site used before, on the real database.

## Synchronising with Skypedia

1. Change the core or the database here, run the tests, commit and **push** `main`.
2. In the Skypedia repository run `pnpm run dictionary:sync` (give the path to this clone if it is not the default). It copies `core/` and records the commit, the database hash and the file hashes in `src/dictionary/source.json`.
3. Run Skypedia's `pnpm test` and `pnpm run build`, then commit and push.

Skypedia's build downloads the database of exactly that commit from GitHub, checks its SHA-256 and builds its own shards, so it does not depend on this site at run time, and nothing changes there until step 2.
