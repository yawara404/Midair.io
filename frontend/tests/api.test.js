import { test, afterEach } from 'node:test'
import assert from 'node:assert/strict'

// Exercise the actual client without a browser or a running backend.
globalThis.__STANDALONE__ = true
globalThis.location = { hostname: 'localhost', host: 'localhost:5173', href: 'http://localhost:5173/' }
globalThis.localStorage = { getItem: () => 'test-token' }
const { api } = await import('../src/api.js')
const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch })

test('keeps caller headers and adds the session token', async () => {
  globalThis.fetch = async (url, options) => {
    assert.equal(url, 'http://localhost:8000/api/stations')
    assert.equal(options.headers.get('Authorization'), 'Bearer test-token')
    assert.equal(options.headers.get('X-Request-ID'), 'radio-test')
    return Response.json({ stations: [] })
  }
  assert.deepEqual(await api('/stations', { headers: new Headers({ 'X-Request-ID': 'radio-test' }) }), { stations: [] })
})

test('turns structured validation failures into a readable message', async () => {
  globalThis.fetch = async () => Response.json({ detail: [{ msg: '局名を入力してください' }] }, { status: 422 })
  await assert.rejects(api('/stations'), error => error.status === 422 && error.message === '局名を入力してください')
})

test('rejects an HTML success response instead of showing a misleading empty directory', async () => {
  globalThis.fetch = async () => new Response('<html>Proxy unavailable</html>')
  await assert.rejects(api('/stations'), /応答を読み込めませんでした/)
})

test('accepts no-content action responses', async () => {
  globalThis.fetch = async () => new Response(null, { status: 204 })
  assert.deepEqual(await api('/stations/1/favorite', { method: 'DELETE' }), {})
})

test('aborts a stalled connection and reports a useful timeout', async () => {
  globalThis.fetch = (_url, { signal }) => new Promise((_resolve, reject) => {
    signal.addEventListener('abort', () => reject(signal.reason), { once: true })
  })
  await assert.rejects(api('/stations', { timeout: 10 }), /タイムアウト/)
})

test('preserves explicit caller cancellation', async () => {
  const controller = new AbortController()
  globalThis.fetch = (_url, { signal }) => new Promise((_resolve, reject) => {
    signal.addEventListener('abort', () => reject(signal.reason), { once: true })
  })
  const pending = api('/stations', { signal: controller.signal })
  controller.abort()
  await assert.rejects(pending, error => error.name === 'AbortError')
})

test('shows a readable message when the network is unavailable', async () => {
  globalThis.fetch = async () => { throw new TypeError('Failed to fetch') }
  await assert.rejects(api('/stations'), /サーバーに接続できませんでした/)
})
