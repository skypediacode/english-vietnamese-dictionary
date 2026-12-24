import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { after, describe, it } from 'node:test';
import { buildData } from '../build-data.mjs';
import { createDictionary } from '../dictionary.js';
import { baseForms, groupSenses, markHeadword, pronunciations } from '../entry.js';
import { createOfflineStore } from '../offline.js';
import { compare, fold } from '../text.js';
import { fixture } from './fixture.mjs';

const words = (entries) => entries.map((e) => e.word);

describe('text rules', () => {
  it('folds case, apostrophes, whitespace and Unicode form', () => {
    assert.equal(fold('  Give   UP '), 'give up');
    assert.equal(fold('can’t'), "can't");
    assert.equal(fold('CAFE\u0301'), 'café');
    assert.equal(fold('   '), '');
  });

  it('orders by code point, not by UTF-16 code unit', () => {
    assert.ok(compare('\uff21', '𝔸') < 0);
    assert.ok(compare('a', 'ab') < 0);
    assert.equal(compare('ab', 'ab'), 0);
  });
});

describe('dictionary', () => {
  // Tiny shards, so that queries cross shard boundaries.
  const f = fixture({ shardBytes: 200 });
  after(f.cleanup);
  const dict = () => createDictionary({ baseUrl: '/data/', fetch: f.fetch });

  it('writes several shards and never splits one key', () => {
    assert.ok(f.index.shards.length > 5);
    const firsts = f.index.shards.map((s) => s[0]);
    assert.equal(new Set(firsts).size, firsts.length);
  });

  it('finds every headword, in any capitalisation', async () => {
    const d = dict();
    assert.deepEqual(words(await d.lookup('apple')), ['apple']);
    assert.deepEqual(words(await d.lookup('MONDAY')), ['monday', 'Monday']);
    assert.deepEqual(words(await d.lookup('May')), ['May', 'may']);
    assert.deepEqual(words(await d.lookup('  give   up ')), ['give up']);
    assert.deepEqual(words(await d.lookup('can’t')), ["can't"]);
    assert.deepEqual(words(await d.lookup('pop-up')), ['pop-up']);
    assert.deepEqual(words(await d.lookup('𝔸STRAL')), ['𝔸stral']);
    assert.deepEqual(words(await d.lookup('\uff41wide')), ['\uff21wide']);
  });

  it('keeps the entry data', async () => {
    const [entry] = await dict().lookup('photon');
    assert.deepEqual(entry.s, [{ p: 'N', d: 'nghĩa của photon', e: 'A photon.' }]);
    assert.deepEqual(entry.i, [['/photon/', 'US']]);
  });

  it('returns nothing for empty, partial and unknown words', async () => {
    const d = dict();
    for (const q of ['', '   ', 'appl', 'zzz', '!!!', '%', "'; DROP TABLE words; --", '000']) {
      assert.deepEqual(await d.lookup(q), [], q);
    }
  });

  it('suggests headwords by prefix, one per key, across shards', async () => {
    const d = dict();
    assert.deepEqual(await d.suggest('GIV'), ['give', 'give in', 'give up', 'give-and-take', 'given']);
    assert.deepEqual(await d.suggest('giv', 2), ['give', 'give in']);
    assert.deepEqual(await d.suggest('m'), ['may', 'monday']);
    assert.deepEqual(await d.suggest(''), []);
    assert.deepEqual(await d.suggest('zz'), []);
  });

  it('lists related expressions without the word itself', async () => {
    const d = dict();
    assert.deepEqual(await d.related('give'), ['give in', 'give up', 'give-and-take']);
    assert.deepEqual(await d.related('give', 1), ['give in']);
    assert.deepEqual(await d.related('anti'), ['anti-hero']); // 'anti-' is the prefix itself, as in the SQL version
    assert.deepEqual(await d.related('anti-'), []);
  });

  it('suggests existing base forms and prefix neighbours', async () => {
    const alts = await dict().alternatives('happier');
    assert.equal(alts[0], 'happy');
    assert.deepEqual(await dict().existing(['Runs', 'RUN', 'nope']), ['run']);
  });

  it('downloads the index and each shard once', async () => {
    const d = dict();
    f.requests.length = 0;
    await Promise.all([d.lookup('apple'), d.lookup('apple'), d.suggest('appl')]);
    await d.lookup('APPLE');
    assert.equal(f.requests.length, new Set(f.requests).size);
    assert.ok(f.requests.length <= 3, f.requests.join(', '));
  });

  it('retries after a failed request', async () => {
    let fail = true;
    const d = createDictionary({ baseUrl: '/data/', fetch: (url) => (fail ? Promise.reject(new TypeError('offline')) : f.fetch(url)) });
    await assert.rejects(d.lookup('apple'), /offline/);
    fail = false;
    assert.deepEqual(words(await d.lookup('apple')), ['apple']);
  });

  it('does not cache a failed shard and reports server errors', async () => {
    let status = 500;
    const d = createDictionary({
      baseUrl: '/data/',
      fetch: async (url) => (url.endsWith('index.json') || !status ? f.fetch(url) : new Response('', { status })),
    });
    await assert.rejects(d.lookup('apple'), /HTTP 500/);
    status = 0;
    assert.deepEqual(words(await d.lookup('apple')), ['apple']);
  });

  it('reloads the index when a new deployment removed its shards', async () => {
    let stale = true;
    const d = createDictionary({
      baseUrl: '/data/',
      fetch: async (url) => {
        const res = await f.fetch(url);
        if (!url.endsWith('index.json') || !stale) return res;
        stale = false;
        return new Response(JSON.stringify({ ...(await res.json()), version: '000000000000' }));
      },
    });
    assert.deepEqual(words(await d.lookup('apple')), ['apple']);
  });

  it('builds the same bytes again and removes older versions', () => {
    const out = path.join(f.dir, 'again');
    fs.mkdirSync(path.join(out, 'aaaaaaaaaaaa'), { recursive: true });
    assert.equal(buildData(f.dbPath, out, { shardBytes: 200 }).version, f.index.version);
    assert.deepEqual(fs.readdirSync(out).sort(), [f.index.version, 'index.json'].sort());
  });
});

describe('entry presentation', () => {
  it('merges repeated pronunciations and groups senses by part of speech', () => {
    const entry = { word: 'x', s: [{ p: 'A', d: '1' }, { p: 'N', d: '2' }, { p: 'adj', d: '3' }], i: [['/x/', 'BrE'], ['/x/', 'UK'], ['/x/']] };
    assert.deepEqual(pronunciations(entry).map((p) => p.label), ['UK', '']);
    assert.deepEqual(groupSenses(entry).map((g) => [g.vi, g.senses.length]), [['tính từ', 2], ['danh từ', 1]]);
  });

  it('marks whole-word occurrences of the headword only', () => {
    assert.deepEqual(markHeadword('Run, runner, run.', 'run'), [
      { text: 'Run', hit: true },
      { text: ', runner, ', hit: false },
      { text: 'run', hit: true },
      { text: '.', hit: false },
    ]);
    assert.deepEqual(markHeadword('a (b) c', '(b)').filter((p) => p.hit).map((p) => p.text), ['(b)']);
  });

  it('derives base forms', () => {
    assert.ok(baseForms('studies').includes('study'));
    assert.ok(baseForms('running').includes('run'));
  });
});

describe('offline copy', () => {
  const f = fixture({ shardBytes: 400 });
  after(f.cleanup);

  // Just enough of Cache Storage.
  const stores = new Map();
  const open = async (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const map = stores.get(name);
    return {
      match: async (url) => map.get(url)?.clone(),
      put: async (url, res) => void map.set(url, res),
      addAll: async (urls) => urls.forEach((u) => map.set(u, new Response(u))),
      keys: async () => [...map.keys()].map((url) => ({ url })),
      delete: async (req) => map.delete(req.url),
    };
  };
  const base = 'https://example.test';
  const local = (url) => String(url).replace(base, '');
  let online = true;
  globalThis.window = { caches: true };
  Object.defineProperty(globalThis, 'navigator', { value: { serviceWorker: {} }, configurable: true });
  globalThis.document = { baseURI: `${base}/` };
  globalThis.caches = {
    open,
    match: async (url, { cacheName }) => stores.get(cacheName)?.get(url)?.clone(),
    delete: async (name) => stores.delete(name),
  };
  const realFetch = globalThis.fetch;
  globalThis.fetch = (url) => (online ? f.fetch(local(url)) : Promise.reject(new TypeError('offline')));
  after(() => {
    globalThis.fetch = realFetch;
  });

  it('downloads everything and then answers without a network', async () => {
    const store = createOfflineStore({ baseUrl: '/data/' });
    assert.equal(await store.downloaded(), null);
    let progress = [];
    await store.download({ onProgress: (done, total) => progress.push(done / total) });
    assert.equal(progress.length, f.index.shards.length);
    assert.equal(progress.at(-1), 1);
    assert.equal((await store.downloaded()).version, f.index.version);

    online = false;
    const d = createDictionary({ baseUrl: '/data/', fetch: store.fetch });
    assert.deepEqual(words(await d.lookup('photon')), ['photon']);
    assert.deepEqual(await d.related('give'), ['give in', 'give up', 'give-and-take']);
    await store.remove();
    assert.equal(await store.downloaded(), null);
    online = true;
  });

  it('is not marked as downloaded when a shard fails', async () => {
    const store = createOfflineStore({ baseUrl: '/data/' });
    const good = globalThis.fetch;
    globalThis.fetch = (url) => (String(url).endsWith('/1.json') ? Promise.resolve(new Response('', { status: 503 })) : good(url));
    await assert.rejects(store.download(), /HTTP 503/);
    assert.equal(await store.downloaded(), null);
    globalThis.fetch = good;
  });
});
