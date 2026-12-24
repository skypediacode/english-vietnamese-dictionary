// Search client over the static data written by build-data.mjs. No DOM, no framework: it only needs
// `fetch`. Entries are sorted by case-folded headword, so every query is a binary search for the first
// shard followed by a short forward scan.
import { baseForms } from './entry.js';
import { compare, fold } from './text.js';

export { fold };

const FORMAT = 1;

/** First index in `list` whose key is not less than `key`. */
function lowerBound(list, key, keyOf) {
  let lo = 0;
  let hi = list.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (compare(keyOf(list[mid]), key) < 0) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

/** Number of the only shard that can hold `key`, or where keys starting with `key` begin. */
function locate(index, key) {
  const i = lowerBound(index.shards, key, (s) => s[0]);
  return i < index.shards.length && index.shards[i][0] === key ? i : Math.max(0, i - 1);
}

/** Display spelling of a key with several capitalisations: the last one in code point order. */
const spelling = (rows) => rows.reduce((best, r) => (compare(r.entry.w, best) > 0 ? r.entry.w : best), rows[0].entry.w);

class HttpError extends Error {
  constructor(status, url) {
    super(`HTTP ${status} for ${url}`);
    this.status = status;
  }
}

/**
 * @param {{ baseUrl: string, fetch?: typeof fetch, cacheSize?: number }} options
 * `baseUrl` ends with "/" and holds index.json.
 */
export function createDictionary({ baseUrl, fetch: request = (url, init) => fetch(url, init), cacheSize = 48 }) {
  let indexPromise = null;
  /** url → promise of parsed rows, oldest first. */
  const shards = new Map();

  async function getJson(url, init) {
    const res = await request(url, init);
    if (!res.ok) throw new HttpError(res.status, url);
    return res.json();
  }

  function loadIndex(init) {
    if (!indexPromise) {
      indexPromise = getJson(`${baseUrl}index.json`, init).then(
        (index) => {
          if (index.format !== FORMAT) throw new Error(`Unsupported dictionary data format ${index.format}`);
          return index;
        },
      );
      indexPromise.catch(() => {
        indexPromise = null; // allow a retry
      });
    }
    return indexPromise;
  }

  function loadShard(index, i) {
    const url = `${baseUrl}${index.version}/${i}.json`;
    let rows = shards.get(url);
    if (rows) {
      shards.delete(url);
    } else {
      rows = getJson(url).then((list) => list.map((entry) => ({ key: fold(entry.w), entry })));
      rows.catch(() => shards.delete(url));
      if (shards.size >= cacheSize) shards.delete(shards.keys().next().value);
    }
    shards.set(url, rows);
    return rows;
  }

  /** Runs a query, reloading the index once if a newer deployment removed the shards it lists. */
  async function withIndex(query) {
    const index = await loadIndex();
    try {
      return await query(index);
    } catch (err) {
      if (!(err instanceof HttpError) || err.status !== 404) throw err;
      indexPromise = null;
      const fresh = await loadIndex({ cache: 'reload' });
      if (fresh.version === index.version) throw err;
      return query(fresh);
    }
  }

  /** Rows of one key, in data order. */
  async function rowsOf(index, key) {
    const rows = await loadShard(index, locate(index, key));
    const out = [];
    for (let i = lowerBound(rows, key, (r) => r.key); i < rows.length && rows[i].key === key; i++) out.push(rows[i]);
    return out;
  }

  /** Display words of the first `limit` distinct keys that start with `prefix`. */
  async function startingWith(index, prefix, limit, skipExact) {
    const groups = [];
    for (let s = locate(index, prefix); s < index.shards.length; s++) {
      const rows = await loadShard(index, s);
      let i = lowerBound(rows, prefix, (r) => r.key);
      for (; i < rows.length && rows[i].key.startsWith(prefix); i++) {
        const row = rows[i];
        if (skipExact && row.key === prefix) continue;
        const last = groups[groups.length - 1];
        if (last && last[0].key === row.key) last.push(row);
        else if (groups.length === limit) return groups.map(spelling);
        else groups.push([row]);
      }
      // Stop unless the matches reach the end of this shard and continue in the next one.
      const next = index.shards[s + 1];
      if (i < rows.length || !next || !next[0].startsWith(prefix)) break;
    }
    return groups.map(spelling);
  }

  /** All entries whose case-folded headword equals the folded query; the exact spelling first. */
  function lookup(text) {
    const key = fold(text);
    if (!key) return Promise.resolve([]);
    const typed = text.trim();
    return withIndex(async (index) => {
      const rows = await rowsOf(index, key);
      return rows
        .map((r) => ({ word: r.entry.w, s: r.entry.s, i: r.entry.i }))
        .sort((a, b) => (b.word === typed) - (a.word === typed) || compare(b.word, a.word));
    });
  }

  /** Headwords starting with `text`, alphabetical. */
  function suggest(text, limit = 8) {
    const key = fold(text);
    if (!key) return Promise.resolve([]);
    return withIndex((index) => startingWith(index, key, limit, false));
  }

  /** Multi-word or hyphenated headwords that begin with the given headword. */
  function related(word, limit = 40) {
    const key = fold(word);
    if (!key) return Promise.resolve([]);
    return withIndex(async (index) => {
      const spaced = await startingWith(index, `${key} `, limit, true);
      if (spaced.length >= limit) return spaced;
      return spaced.concat(await startingWith(index, `${key}-`, limit - spaced.length, true));
    });
  }

  /** Which of the given candidates exist as headwords, in the given order. */
  function existing(candidates) {
    const keys = [...new Set(candidates.map(fold).filter(Boolean))];
    if (!keys.length) return Promise.resolve([]);
    return withIndex(async (index) => {
      const found = await Promise.all(keys.map((key) => rowsOf(index, key)));
      return found.filter((rows) => rows.length).map(spelling);
    });
  }

  /**
   * "Did you mean" for a query with no entry. No fuzzy guessing: every result is an existing headword,
   * first base forms (happier → happy), then words sharing the longest possible prefix.
   */
  async function alternatives(text) {
    const key = fold(text);
    const found = new Set(await existing(baseForms(key)));
    for (let n = key.length - 1, tries = 0; n >= 2 && tries < 4 && found.size < 6; n--, tries++) {
      for (const w of await suggest(key.slice(0, n), 6)) found.add(w);
    }
    return [...found].slice(0, 10);
  }

  return {
    /** Loads the index, for example when the search box gets focus. */
    ready: () => loadIndex(),
    lookup,
    suggest,
    related,
    existing,
    alternatives,
  };
}
