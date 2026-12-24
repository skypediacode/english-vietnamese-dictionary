// Optional offline copy in Cache Storage. Nothing large is downloaded unless the user asks.
//
// The data needs no service worker: give `store.fetch` to createDictionary. A service worker is only
// needed to open the page itself without a network, so each site keeps its own small one for that.

/** @param {{ baseUrl: string, cacheName?: string }} options Absolute or root-relative `baseUrl`. */
export function createOfflineStore({ baseUrl, cacheName = 'evd-data' }) {
  const supported = typeof window !== 'undefined' && 'caches' in window && 'serviceWorker' in navigator;
  const abs = (url) => new URL(url, document.baseURI).href;
  const indexUrl = () => abs(`${baseUrl}index.json`);
  const cached = (url) => caches.match(url, { cacheName });

  /** The index of the downloaded copy, or null. It is stored last, so it also marks completeness. */
  async function downloaded() {
    if (!supported) return null;
    const res = await cached(indexUrl());
    return res ? res.json() : null;
  }

  /** Shards: the copy first. index.json: the network first, so that new data is noticed. */
  async function offlineFetch(url, init) {
    if (!supported) return fetch(url, init);
    if (abs(url) === indexUrl()) {
      try {
        return await fetch(url, init);
      } catch (err) {
        const copy = await cached(abs(url));
        if (copy) return copy;
        throw err;
      }
    }
    return (await cached(abs(url))) || fetch(url, init);
  }

  /**
   * Stores every shard, then the index. `shell` lists page files to keep in `shellCache` as well.
   * `onProgress(done, total)` counts bytes of uncompressed data.
   */
  async function download({ shell = [], shellCache, onProgress, signal } = {}) {
    if (shell.length) await (await caches.open(shellCache)).addAll(shell.map(abs));

    const res = await fetch(indexUrl(), { cache: 'reload', signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const index = await res.clone().json();
    const cache = await caches.open(cacheName);
    const url = (i) => abs(`${baseUrl}${index.version}/${i}.json`);

    let next = 0;
    let done = 0;
    let failed = false;
    const worker = async () => {
      while (next < index.shards.length && !failed) {
        const i = next++;
        try {
          if (!(await cache.match(url(i)))) {
            const shard = await fetch(url(i), { signal });
            if (!shard.ok) throw new Error(`HTTP ${shard.status}`);
            await cache.put(url(i), shard);
          }
        } catch (err) {
          failed = true;
          throw err;
        }
        done += index.shards[i][1];
        if (onProgress) onProgress(done, index.bytes);
      }
    };
    await Promise.all([1, 2, 3, 4, 5, 6].map(worker));
    await cache.put(indexUrl(), res);

    const keep = abs(`${baseUrl}${index.version}/`);
    for (const req of await cache.keys()) {
      if (req.url !== indexUrl() && !req.url.startsWith(keep)) await cache.delete(req);
    }
    // Ask the browser not to evict the data under storage pressure.
    if (navigator.storage && navigator.storage.persist) await navigator.storage.persist().catch(() => {});
    return index;
  }

  async function remove() {
    await caches.delete(cacheName);
  }

  return { supported, downloaded, fetch: offlineFetch, download, remove };
}
