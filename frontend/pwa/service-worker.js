// Only the public offline screen is cached. API, OAuth, chat and media stay live.
const CACHE_PREFIX = 'midair-offline-'
const CACHE_NAME = `${CACHE_PREFIX}__PWA_VERSION__`
const OFFLINE_URL = new URL('offline.html', self.registration.scope).href

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.add(new Request(OFFLINE_URL, { cache: 'reload' }))))
  // Wait for existing tabs to close on updates; never reload a listening session.
})

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys()
    await Promise.all(keys.filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME).map(key => caches.delete(key)))
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  const scope = new URL(self.registration.scope)
  const path = url.pathname.slice(scope.pathname.length)
  if (request.method !== 'GET' || request.mode !== 'navigate' || url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return
  // Even direct visits to these routes must never receive a cached response.
  if (/^(?:api|ws)(?:\/|$)/.test(path)) return
  event.respondWith((async () => {
    try {
      const response = await fetch(request)
      if (response.status < 500) return response
    } catch (_) { /* Offline: show the static reconnect screen. */ }
    return (await caches.open(CACHE_NAME)).match(OFFLINE_URL)
  })())
})
