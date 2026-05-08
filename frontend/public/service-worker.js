// GYES Service Worker — KILL SWITCH (v16+)
// This SW exists only to clean up the previous version's cache + unregister itself.
// It does NOT cache or intercept any network traffic. After this SW activates once,
// the page reloads with no SW in control and all stale caches purged.

self.addEventListener('install', (event) => {
  // Take over immediately so we can clean up before the page does anything else.
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // 1) Nuke every cache name we ever created.
    try {
      const keys = await caches.keys();
      await Promise.all(keys.map((k) => caches.delete(k)));
    } catch (_) { /* ignore */ }

    // 2) Tell every controlled tab/page to reload exactly once.
    try {
      const allClients = await self.clients.matchAll({ type: 'window' });
      for (const c of allClients) {
        try { c.postMessage({ type: 'SW_KILL_RELOAD' }); } catch (_) {}
      }
    } catch (_) {}

    // 3) Unregister ourselves so future loads have no SW at all.
    try {
      await self.registration.unregister();
    } catch (_) {}
  })());
});

// No fetch handler → browser handles every request directly. No interception.
