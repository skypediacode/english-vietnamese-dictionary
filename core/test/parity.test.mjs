// The search client must answer exactly like the SQL queries it replaced, on the real database.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, it } from 'node:test';
import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';
import { buildData } from '../build-data.mjs';
import { createDictionary } from '../dictionary.js';
import { fold } from '../text.js';
import { fileFetch } from './fixture.mjs';

const source = fileURLToPath(new URL('../../dictionary_en_vi.db', import.meta.url));

it('matches the SQL queries on the real database', { skip: !fs.existsSync(source) }, async () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'evd-parity-'));
  after(() => fs.rmSync(out, { recursive: true, force: true }));
  buildData(source, out);
  const dict = createDictionary({ baseUrl: '/data/', fetch: fileFetch(out), cacheSize: 1000 });

  // The former web database: an index keyed by the case-folded headword.
  const db = new DatabaseSync(':memory:');
  db.exec('CREATE TABLE lookup (key TEXT NOT NULL, word TEXT NOT NULL, PRIMARY KEY (key, word)) WITHOUT ROWID');
  const src = new DatabaseSync(source, { readOnly: true });
  const all = src.prepare("SELECT word FROM words WHERE lang_code = 'en'").all().map((r) => r.word);
  src.close();
  const insert = db.prepare('INSERT INTO lookup VALUES (?, ?)');
  db.exec('BEGIN');
  for (const word of all) insert.run(fold(word), word);
  db.exec('COMMIT');

  const column = (sql, ...params) => db.prepare(sql).all(...params).map((r) => r.word);
  const next = (prefix) => {
    const points = [...prefix];
    const last = points.pop().codePointAt(0);
    return points.join('') + String.fromCodePoint(Math.min(last + 1, 0x10ffff));
  };
  const lookup = (q) => column('SELECT word FROM lookup WHERE key = ? ORDER BY word = ? DESC, word DESC', fold(q), q.trim());
  const suggest = (q) =>
    column('SELECT max(word) AS word FROM lookup WHERE key >= ? AND key < ? GROUP BY key ORDER BY key LIMIT 8', fold(q), next(fold(q)));
  const related = (q) => {
    const key = fold(q);
    return column(
      'SELECT max(word) AS word FROM lookup WHERE (key > ? AND key < ?) OR (key > ? AND key < ?) GROUP BY key ORDER BY key LIMIT 40',
      `${key} `, `${key}!`, `${key}-`, `${key}.`,
    );
  };

  // A spread of the whole vocabulary, plus the awkward cases.
  const sample = all.filter((_, i) => i % (Number(process.env.PARITY_STEP) || 97) === 0);
  sample.push('a', 'give', 'run', 'take', 'may', 'May', 'MONDAY', 'anti', 'e', "can't", 'café', 'z', 'zzzz', 'x-ray', 'New York');
  sample.push(...all.filter((w) => /[^\x20-\x7e]/.test(w)).slice(0, 100));
  for (const word of sample) {
    assert.deepEqual((await dict.lookup(word)).map((e) => e.word), lookup(word), `lookup ${word}`);
    for (const q of [word, word.slice(0, 1), word.slice(0, 3)]) {
      if (fold(q)) assert.deepEqual(await dict.suggest(q), suggest(q), `suggest ${q}`);
    }
    if (fold(word)) assert.deepEqual(await dict.related(word), related(word), `related ${word}`);
  }
});
