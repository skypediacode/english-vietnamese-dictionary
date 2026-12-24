// A tiny database with the source schema, and a `fetch` that reads the built files from disk.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { buildData } from '../build-data.mjs';

export const WORDS = [
  'anti-', 'anti-hero', 'apple', 'café', "can't", 'give', 'give in', 'give up', 'give-and-take', 'given', 'happy',
  'may', 'May', 'monday', 'Monday', 'photon', 'pop-up', 'run', '\uff21wide', '𝔸stral',
];

export function fixture({ shardBytes = 200 } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'evd-'));
  const dbPath = path.join(dir, 'source.db');
  const schema = fs.readFileSync(new URL('../../schema.sql', import.meta.url), 'utf8');
  const db = new DatabaseSync(dbPath);
  db.exec(schema);
  WORDS.forEach((word, i) => {
    const id = i + 1;
    db.prepare("INSERT INTO words (id, word, lang_code) VALUES (?, ?, 'en')").run(id, word);
    db.prepare('INSERT INTO definitions (id, definition, pos) VALUES (?, ?, ?)').run(id, `nghĩa của ${word}`, 'N');
    db.prepare('INSERT INTO word_definitions (word_id, definition_id, example) VALUES (?, ?, ?)').run(id, id, `A ${word}.`);
    db.prepare('INSERT INTO pronunciations (word_id, ipa, region) VALUES (?, ?, ?)').run(id, `/${word}/`, 'US');
  });
  db.close();

  const out = path.join(dir, 'data');
  const index = buildData(dbPath, out, { shardBytes });
  const requests = [];
  const fetch = fileFetch(out, requests);
  return { dir, dbPath, out, index, requests, fetch, cleanup: () => fs.rmSync(dir, { recursive: true, force: true }) };
}

export function fileFetch(out, requests = []) {
  return async (url) => {
    requests.push(url);
    const file = path.join(out, url.replace('/data/', ''));
    return fs.existsSync(file) ? new Response(fs.readFileSync(file)) : new Response('', { status: 404 });
  };
}
