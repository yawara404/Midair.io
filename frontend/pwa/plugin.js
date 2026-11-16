import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

export function pwaPlugin() {
  return {
    name: 'midair-pwa',
    apply: 'build',
    generateBundle(_options, bundle) {
      const template = readFileSync(new URL('./service-worker.js', import.meta.url), 'utf8')
      const offline = readFileSync(new URL('../public/offline.html', import.meta.url), 'utf8')
      const version = createHash('sha256').update(Object.keys(bundle).sort().join('\n') + template + offline).digest('hex').slice(0, 16)
      this.emitFile({ type: 'asset', fileName: 'sw.js', source: template.replace('__PWA_VERSION__', version) })
    },
  }
}
