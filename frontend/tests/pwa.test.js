import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import vm from 'node:vm'

const source = readFileSync(new URL('../pwa/service-worker.js', import.meta.url), 'utf8')
function worker(fetcher = async () => new Response('live')) {
  const handlers = {}
  const fallback = new Response('offline reconnect screen')
  const added = []
  const deleted = []
  const cache = { add: async request => added.push(request.url), match: async () => fallback }
  const caches = { open: async () => cache, keys: async () => ['midair-offline-old', 'another-app'], delete: async key => deleted.push(key) }
  vm.runInNewContext(source, { URL, Request, fetch: fetcher, caches, self: {
    registration: { scope: 'https://radio.example/Midair.io/' },
    clients: { claim: async () => {} },
    addEventListener: (name, handler) => { handlers[name] = handler },
  } })
  function request(path, overrides = {}) {
    let response
    handlers.fetch({ request: { url: `https://radio.example${path}`, method: 'GET', mode: 'navigate', ...overrides }, respondWith: promise => { response = promise } })
    return response
  }
  return { handlers, request, added, deleted }
}

test('does not intercept API, OAuth, WebSocket, POST, media or other apps', () => {
  const w = worker()
  for (const path of ['/Midair.io/api/stations', '/Midair.io/api/auth/discord/callback?code=private', '/Midair.io/ws/8', '/other-app/', '/Midair.io-other/station/1']) assert.equal(w.request(path), undefined)
  assert.equal(w.request('/Midair.io/stations', { method: 'POST' }), undefined)
  assert.equal(w.request('/Midair.io/assets/app.js', { mode: 'cors' }), undefined)
  assert.equal(w.request('/Midair.io/', { url: 'https://youtube.com/embed/abc' }), undefined)
})

test('always uses the live server response for navigation', async () => {
  const w = worker()
  assert.equal(await (await w.request('/Midair.io/station/8')).text(), 'live')
  assert.deepEqual(w.added, [])
})

test('serves the reconnect screen when offline', async () => {
  const w = worker(async () => { throw new TypeError('offline') })
  assert.equal(await (await w.request('/Midair.io/station/8')).text(), 'offline reconnect screen')
})

test('serves the reconnect screen if the server is unavailable', async () => {
  const w = worker(async () => new Response('unavailable', { status: 503 }))
  assert.equal(await (await w.request('/Midair.io/stations')).text(), 'offline reconnect screen')
})

test('keeps ordinary HTTP responses intact', async () => {
  const w = worker(async () => new Response('not found', { status: 404 }))
  assert.equal((await w.request('/Midair.io/missing')).status, 404)
})

test('install caches only the public offline page under the correct subpath', async () => {
  const w = worker()
  let installed
  w.handlers.install({ waitUntil: promise => { installed = promise } })
  await installed
  assert.deepEqual(w.added, ['https://radio.example/Midair.io/offline.html'])
})

test('cache cleanup does not delete another app’s cache', async () => {
  const w = worker()
  let activated
  w.handlers.activate({ waitUntil: promise => { activated = promise } })
  await activated
  assert.deepEqual(w.deleted, ['midair-offline-old'])
})
