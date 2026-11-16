// Google 検索向けの正規URL（canonical）管理。
//
// 公開URLは 2026-09-28 に https://music.wawa-app.me/Midair.io/ から
// https://radio.wawa-app.me/Midair.io/ へ移行しました（旧URLは退役）。
//
// SPA なので index.html は全ルート共通ですが、サブドメインのルート側
// （例: https://radio.wawa-app.me/privacy）でも同じ画面が返るため、
// 何もしないと「/Midair.io/privacy」と「/privacy」が重複ページとして
// 見えかねません。そこでルート遷移ごとに <link rel="canonical"> と
// og:url を「新URLの現在のページ」に揃え、シグナルを新URLへ集約します。
//
// - スタンドアロン版（Live Server 等のローカル確認用）では何もしません。
// - クエリ（?freq= など）は正規URLに含めません（同一ページの重複を避けるため）。

// Vite の base（末尾スラッシュ付き）。通常ビルドでは '/Midair.io/'。
// ルート直下配信に変えた場合は '/' になり、それに追従します。
const BASE_URL = !__STANDALONE__ && import.meta.env.BASE_URL ? import.meta.env.BASE_URL : '/'

/** 現在のページの正規URL（絶対URL・クエリ／ハッシュ無し）。standalone では空文字 */
export function canonicalUrl(path) {
  if (__STANDALONE__) return ''
  if (typeof window === 'undefined') return ''
  // ルーターの fullPath（例: '/privacy?x=1'）からクエリ・ハッシュを落とす
  const clean = String(path || '/').split('?')[0].split('#')[0]
  const base = BASE_URL.replace(/\/+$/, '') // '/Midair.io/' → '/Midair.io'（ルート直下なら ''）
  const suffix = clean.startsWith('/') ? clean : `/${clean}`
  return `${window.location.origin}${base}${suffix}`
}

/** <head> の <link rel="..."> を取得（無ければ作る） */
function upsertLink(rel, href) {
  let el = document.head.querySelector(`link[rel="${rel}"]`)
  if (!el) {
    el = document.createElement('link')
    el.setAttribute('rel', rel)
    document.head.appendChild(el)
  }
  el.setAttribute('href', href)
}

/** <head> の <meta property="..."> を取得（無ければ作る） */
function upsertMetaProperty(property, content) {
  let el = document.head.querySelector(`meta[property="${property}"]`)
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute('property', property)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
}

/** <head> の <meta name="..."> を取得（無ければ作る） */
function upsertMetaName(name, content) {
  let el = document.head.querySelector(`meta[name="${name}"]`)
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute('name', name)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
}

// OGP / Twitterカードの既定値（index.html と同じ）
const DEFAULT_TITLE = 'Midair.io - 深夜ラジオのアジト'
const DEFAULT_DESC = '周波数を合わせて各チャンネルに入る、24時間リアルタイム匿名ラジオBBS。'
const DEFAULT_IMAGE = 'https://radio.wawa-app.me/Midair.io/favicon-card.png'

/** YouTube のサムネイルURL（OGPのプレビュー画像に使う） */
export function youtubeThumbnail(videoId) {
  return videoId ? `https://i.ytimg.com/vi/${encodeURIComponent(videoId)}/hqdefault.jpg` : ''
}

/**
 * Now Playing（再生中の曲）に合わせて OGP / Twitterカードを更新する。
 *
 * Kiite Cafe の「なうぷれ」と同じ考え方で、曲のタイトル・アーティスト・
 * YouTube のサムネイルをプレビューに使う。曲がないときはサイト既定に戻す。
 */
export function applyNowPlayingMeta({ title = '', author = '', videoId = '', callsign = '', frequency = '', url = '' } = {}) {
  if (typeof document === 'undefined') return
  const hasTrack = Boolean(videoId)
  const station = callsign ? `${callsign}${frequency ? ` (${frequency})` : ''}` : 'Midair.io'
  const heading = title ? `♪ ${title}${author ? ` / ${author}` : ''}` : ''
  const ogTitle = heading ? `${heading} | ${station}` : (callsign ? `${station} | Midair.io` : DEFAULT_TITLE)
  const ogDesc = hasTrack
    ? `${station} でオンエア中。Midair.io で一緒に聴こう。`
    : DEFAULT_DESC
  const image = hasTrack ? youtubeThumbnail(videoId) : DEFAULT_IMAGE

  upsertMetaProperty('og:title', ogTitle)
  upsertMetaProperty('og:description', ogDesc)
  upsertMetaProperty('og:image', image)
  upsertMetaProperty('og:image:type', hasTrack ? 'image/jpeg' : 'image/png')
  upsertMetaProperty('og:image:alt', title || station)
  upsertMetaProperty('og:image:width', hasTrack ? '480' : '512')
  upsertMetaProperty('og:image:height', hasTrack ? '360' : '512')
  if (url) upsertMetaProperty('og:url', url)

  // YouTube のサムネイル（16:9に近い）は大きいカードで表示する
  upsertMetaName('twitter:card', hasTrack ? 'summary_large_image' : 'summary')
  upsertMetaName('twitter:title', ogTitle)
  upsertMetaName('twitter:description', ogDesc)
  upsertMetaName('twitter:image', image)
  upsertMetaName('twitter:image:alt', title || station)
}

/** canonical / og:url を現在のルートに合わせて更新する */
export function applyCanonical(path) {
  if (typeof document === 'undefined') return ''
  const url = canonicalUrl(path)
  if (!url) return ''
  upsertLink('canonical', url)
  upsertMetaProperty('og:url', url)
  return url
}

/** ルーターと接続して、遷移のたびに canonical を更新する */
export function initSeo(router) {
  if (__STANDALONE__) return
  if (!router || typeof router.afterEach !== 'function') return
  applyCanonical(router.currentRoute.value.fullPath)
  router.afterEach((to) => {
    applyCanonical(to.fullPath)
  })
}
