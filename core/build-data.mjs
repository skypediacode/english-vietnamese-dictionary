// Build the static search data from the authoritative SQLite database (Node >= 22.13, no packages).
//
//   node core/build-data.mjs <dictionary_en_vi.db> <outDir>
//
// Output (see core/README.md):
//   <outDir>/index.json           format, version, statistics and the first key of every shard
//   <outDir>/<version>/<n>.json   entries sorted by case-folded headword; immutable
//
// The database is opened read-only and never modified. The same input always gives the same bytes.
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
import { compare, fold } from './text.js';

export const FORMAT = 1;
/** Target size of one shard before compression (about 14 KiB with Brotli). */
export const SHARD_BYTES = 48 * 1024;

function readDatabase(dbPath) {
  // Loaded here so that importing this module does not warn about SQLite.
  const { DatabaseSync } = process.getBuiltinModule('node:sqlite');
  const db = new DatabaseSync(dbPath, { readOnly: true });
  try {
    const all = (sql) => db.prepare(sql).all();
    const count = (sql) => db.prepare(sql).get().n;

    const group = (rows, value) => {
      const map = new Map();
      for (const row of rows) {
        const list = map.get(row.word_id);
        if (list) list.push(value(row));
        else map.set(row.word_id, [value(row)]);
      }
      return map;
    };
    const prons = group(all('SELECT word_id, ipa, region FROM pronunciations ORDER BY word_id, id'), (r) =>
      r.region ? [r.ipa, r.region] : [r.ipa],
    );
    const senses = group(
      all(`SELECT wd.word_id, d.pos, d.sub_pos, d.definition, wd.example
             FROM word_definitions wd
             JOIN definitions d ON d.id = wd.definition_id
            ORDER BY wd.word_id, wd.id`),
      (r) => {
        const sense = { p: r.pos, d: r.definition };
        if (r.sub_pos) sense.sp = r.sub_pos;
        if (r.example) sense.e = r.example;
        return sense;
      },
    );

    const entries = all("SELECT id, word FROM words WHERE lang_code = 'en'").map(({ id, word }) => {
      const data = { w: word, s: senses.get(id) ?? [] };
      if (prons.has(id)) data.i = prons.get(id);
      return { key: fold(word), word, json: JSON.stringify(data) };
    });
    entries.sort((a, b) => compare(a.key, b.key) || compare(a.word, b.word));

    const stats = {
      words: count('SELECT COUNT(*) AS n FROM words'),
      definitions: count('SELECT COUNT(*) AS n FROM definitions'),
      senses: count('SELECT COUNT(*) AS n FROM word_definitions'),
      examples: count("SELECT COUNT(*) AS n FROM word_definitions WHERE example IS NOT NULL AND example <> ''"),
      pronunciations: count('SELECT COUNT(*) AS n FROM pronunciations'),
      multiWord: count("SELECT COUNT(*) AS n FROM words WHERE word LIKE '% %'"),
      sourceBytes: fs.statSync(dbPath).size,
    };
    return { entries, stats };
  } finally {
    db.close();
  }
}

/** Consecutive entries up to `limit` bytes; entries with the same key always share a shard. */
function split(entries, limit) {
  const shards = [];
  let current = null;
  entries.forEach((entry, i) => {
    const size = Buffer.byteLength(entry.json) + 1;
    const sameKey = i > 0 && entries[i - 1].key === entry.key;
    if (!current || (!sameKey && current.bytes + size > limit)) {
      current = { first: entry.key, bytes: 1, list: [] };
      shards.push(current);
    }
    current.bytes += size;
    current.list.push(entry.json);
  });
  return shards;
}

export function buildData(dbPath, outDir, { shardBytes = SHARD_BYTES } = {}) {
  const { entries, stats } = readDatabase(dbPath);
  const shards = split(entries, shardBytes).map(({ first, list }) => ({ first, body: `[${list.join(',')}]` }));

  const hash = createHash('sha256').update(`${FORMAT}\n`);
  for (const { body } of shards) hash.update(body);
  const version = hash.digest('hex').slice(0, 12);

  fs.mkdirSync(outDir, { recursive: true });
  for (const name of fs.readdirSync(outDir)) {
    if (/^[0-9a-f]{12}$/.test(name)) fs.rmSync(path.join(outDir, name), { recursive: true });
  }
  fs.mkdirSync(path.join(outDir, version));
  let bytes = 0;
  let gzipBytes = 0;
  const table = shards.map(({ first, body }, i) => {
    fs.writeFileSync(path.join(outDir, version, `${i}.json`), body);
    const size = Buffer.byteLength(body);
    bytes += size;
    gzipBytes += gzipSync(body).length;
    return [first, size];
  });

  const index = { format: FORMAT, version, stats, bytes, gzipBytes, shards: table };
  fs.writeFileSync(path.join(outDir, 'index.json'), JSON.stringify(index));
  return index;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [dbPath, outDir] = process.argv.slice(2);
  if (!dbPath || !outDir) {
    console.error('Usage: node core/build-data.mjs <dictionary_en_vi.db> <outDir>');
    process.exit(1);
  }
  const { version, bytes, gzipBytes, shards, stats } = buildData(dbPath, outDir);
  console.log(
    `dictionary data ${version}: ${stats.words} entries in ${shards.length} shards, ` +
      `${(bytes / 1048576).toFixed(1)} MiB (${(gzipBytes / 1048576).toFixed(1)} MiB gzip)`,
  );
}
