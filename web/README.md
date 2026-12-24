# Website: English–Vietnamese online dictionary

Source of **https://tudienenvi.vercel.app/**, a static, client-side dictionary hosted on Vercel. There is no backend, API key or account, and no framework: just HTML, CSS and vanilla JavaScript modules. Data building and search are in [`../core/`](../core/README.md), shared with https://skypedia.top/tu-dien.

```text
core/                     shared with Skypedia: data builder, search client, offline copy, speech
web/
├── index.html            page template (static, indexable content + JSON-LD)
├── 404.html              not-found page (served for unknown URLs)
├── src/
│   ├── main.js           UI: search, autocomplete, entry rendering, history, theme, offline UI
│   ├── sw.js             service worker (the page and its assets offline)
│   └── styles.css        light/dark theme, responsive layout
├── public/               favicon, icons, social image, manifest, robots.txt
└── scripts/
    ├── build.mjs         bundle (esbuild), hash assets, copy data, render HTML/sitemap/SW
    ├── serve.mjs         local static server
    ├── test.mjs          end-to-end checks in headless Chrome
    └── make_images.py    regenerate icons and og-image.png (Pillow)
```

## Build and run locally

Requires Node.js 22.13+ (for `node:sqlite`) and pnpm 10. The repo pins pnpm through the `packageManager` field, so Corepack (`corepack enable`) picks the right version automatically.

```bash
cd web
pnpm install --frozen-lockfile
pnpm run build:db  # → .cache/data/ (index.json and shards, ~2 s)
pnpm run build     # → dist/
pnpm run dev       # http://localhost:8080/ with rebuild on save and live reload (unminified, source maps)
pnpm run serve     # http://localhost:8080/
pnpm run test:core # unit and parity tests of ../core
pnpm test          # headless Chrome; set CHROME_PATH if Chrome is not in the default location
node scripts/test.mjs https://tudienenvi.vercel.app/   # test the live site
```

Hosting is on Vercel. The root [`vercel.json`](../vercel.json) runs `build:db` and `build`, publishes `web/dist` and marks hashed assets and data as immutable, so nothing generated is committed. The Vercel project is `tudienenvi`.

## Architecture

### Data: prebuilt, sorted shards

`dictionary_en_vi.db` stays the authoritative, unmodified dataset. At build time `core/build-data.mjs` opens it read-only and writes every entry, sorted by case-folded headword, into JSON shards of about 48 KiB plus an index of first keys. The format is described in [`core/README.md`](../core/README.md).

The browser needs one `index.json` (about 3 KB compressed) per visit and then only the shards its queries touch (about 14 KB each). Shards already parsed stay in memory, so typing within one region of the alphabet costs no requests. Parsing a shard takes about a millisecond, so there is no Web Worker.

**Why the change (December 2026).** The site used SQLite compiled to WebAssembly (sql.js-httpvfs) reading database pages with HTTP Range requests. Measurements showed that the cost was not client-side rendering (the page was already static) but the data path: a 0.5 MB engine download before the first result, then several Range requests one after another for every lookup, all revalidated on every visit. The library has not been maintained since 2022 and needed a source patch to work on Vercel.

| Alternative | Why not |
| --- | --- |
| Whole database or whole index in memory | megabytes before the first result |
| One static file per headword | over 100,000 files |
| A search API | needs a backend for read-only data |

### Caching

Assets and `data/<version>/*` have content-derived URLs and are served with `Cache-Control: public, max-age=31536000, immutable`. `index.json` and the pages are revalidated. A tab left open across a data deployment reloads the index when a shard it lists is gone.

### Offline mode (optional)

Nothing large is downloaded unless the user presses **Download for offline use**. The page then stores every shard in Cache Storage (about 7 MB over the network, 23 MB on the device) and asks for persistent storage. The search client reads that copy first, so the same code runs online and offline; the service worker only keeps the page and its assets available. When new data is deployed the old copy keeps working offline and the panel offers the new one. Visitors who had downloaded the former SQLite copy get the new one once, automatically.

### Search behaviour

- Input is NFC-normalised, curly apostrophes are mapped to `'`, whitespace is collapsed and the text is lower-cased, so `MONDAY` finds both `Monday` and `monday`.
- Autocomplete is debounced (80 ms) with a sequence guard, so a slow response never replaces a newer one.
- Keyboard: ↑/↓ move through suggestions, Enter searches, Escape closes. It is an ARIA combobox/listbox.
- No exact match: suggests **existing** base forms (simple suffix rules such as *-ies → -y*, *-ing*, *-er/-est*), then headwords that share the longest prefix. Nothing is invented; every suggestion is a real headword.
- Senses are grouped by part of speech in order of first appearance; within a group the source order is kept. Identical duplicate IPA rows are shown once. No definitions, IPA or translations are generated; the database has no example translations, so none are shown.

## Measurements

Headless Chrome, local static server with a fixed 100 ms delay and a shared 12 Mbit/s link, Brotli, median of 5 runs (December 2026). Same harness before and after.

| Metric | SQLite + WASM | Shards |
| --- | --- | --- |
| Home page: transferred / first contentful paint | 19.5 KiB / 188 ms | 16.6 KiB / 188 ms |
| First suggestions after typing | 1254 ms, 483 KiB | 238 ms, 17 KiB |
| Lookup of a new word | 573 ms, 6 requests | 123 ms, 2 requests |
| Cold `?q=` link: entry visible | 1748 ms, 511 KiB | 381 ms, 36 KiB |
| Reload of the same link | 1274 ms, 13 requests | 230 ms, 3 requests |

Layout shift was 0 and long tasks 0 ms in both.

## SEO notes

- The homepage contains meaningful static HTML in English and Vietnamese (features, database, use cases), so it is indexable without running JavaScript.
- Metadata: title, description, canonical URL, Open Graph, Twitter card, `robots.txt`, `sitemap.xml`, web app manifest and icons.
- JSON-LD: `WebSite` (with `SearchAction` for `?q=`), `WebApplication`, `Dataset` (licence, creator, `isBasedOn`, `DataDownload`) and `SoftwareSourceCode`. Counts are computed from the database at build time; there are no ratings or reviews.
- `?q=` URLs are for **sharing**, not indexing. They render with JavaScript and keep the homepage as canonical, so search engines are not offered thousands of thin, near-duplicate pages.

### Individual word pages: recommended strategy (not implemented yet)

Static, crawlable entry pages (`/word/beautiful/`) are the main remaining SEO opportunity. They were deferred deliberately:

- **No popularity data.** The database has no frequency information to choose "high-value" words. Picking words arbitrarily, or adding a frequency list with different licensing, would be guesswork.
- **Scale.** All 106,555 entries at ~3–5 KiB each is ~400 MiB and over 100,000 files. That is a very large static deployment, slow to build and deploy, and it is a lot of near-duplicate content for a new site.

Recommended path:

1. Add a CC-compatible word-frequency list (or use Search Console query data once the site has traffic) and generate pages for the **top 5,000–10,000** headwords in `build.mjs`. Each page would have a unique title (`beautiful – nghĩa tiếng Việt, phát âm IPA, ví dụ`), static entry HTML, `DefinedTerm` JSON-LD and a self-referencing canonical.
2. Make `?q=` hydrate those pages (or redirect to them) so there is a single canonical URL per word.
3. Split the sitemap (`sitemap-index.xml` + 5,000-URL files), and grow the set only if the pages are being indexed and visited.
