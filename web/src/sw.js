/* Service worker for the English–Vietnamese Dictionary: it keeps the page itself available offline.
 *
 * - Static assets have content-hashed names and are cached on first use.
 * - Pages are network-first with a cached fallback, so ?q= links work offline.
 * - The dictionary data is not handled here: the page reads the downloaded copy from Cache Storage
 *   itself (core/offline.js).
 */
const VERSION = '__VERSION__';
const SHELL_CACHE = 'evd-shell-' + VERSION;
const SCOPE = self.registration.scope;

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith('evd-shell-') && name !== SHELL_CACHE) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

async function networkFirstPage(request) {
  const cache = await caches.open(SHELL_CACHE);
  try {
    const res = await fetch(request);
    // Every ?q= URL is served by the same index.html, so cache it under the scope URL.
    if (res.ok && new URL(request.url).pathname === new URL(SCOPE).pathname) {
      cache.put(SCOPE, res.clone());
    }
    return res;
  } catch (err) {
    const cached = await cache.match(SCOPE);
    if (cached) return cached;
    throw err;
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(SHELL_CACHE);
  const cached = await cache.match(request);
  if (cached) return cached;
  const res = await fetch(request);
  if (res.ok) cache.put(request, res.clone());
  return res;
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || !request.url.startsWith(SCOPE) || request.method !== 'GET') return;

  if (request.mode === 'navigate') {
    event.respondWith(networkFirstPage(request));
  } else if (url.pathname.includes('/assets/') || /\.(svg|png|webmanifest)$/.test(url.pathname)) {
    event.respondWith(cacheFirst(request));
  }
});
