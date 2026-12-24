/* Retires the former offline mode. Browsers that registered the old worker at this URL fetch this one on
 * their next visit: it deletes the dictionary's own Cache Storage entries and unregisters itself. It has no
 * fetch handler, so every request goes to the network and the normal HTTP cache is untouched.
 * Keep this file: without it, returning browsers would keep the old worker and its downloaded data.
 */
self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      // evd-data: the shards; evd-db: the earlier SQLite copy; evd-shell-*: the page and its assets.
      if (name === 'evd-data' || name === 'evd-db' || name.startsWith('evd-shell-')) await caches.delete(name);
    }
    await self.registration.unregister();
  })());
});
