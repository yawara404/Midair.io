<template>
  <div class="profile">
    <header class="page-heading"><div><p class="eyebrow">YOUR RADIO LIFE</p><h1>マイページ</h1><p class="page-heading__description">お気に入りの周波数と、これまでのオンエア。</p></div></header>
    <p v-if="!auth.isLoggedIn" class="profile__guest">
      マイページを見るにはログインしてください。
      <router-link to="/login">ログイン</router-link>
    </p>

    <template v-else>
      <!-- プロフィール -->
      <div class="profile__card">
        <div class="profile__avatar">{{ initial }}</div>
        <div class="profile__info">
          <h2 class="profile__name">{{ user.username || '—' }}</h2>
          <p class="profile__meta">
            <span class="role" :class="`role--${user.role}`">{{ roleLabel }}</span>
            <span v-if="user.email">{{ user.email }}</span>
            <span v-if="user.created_at">登録: {{ fmtDate(user.created_at) }}</span>
          </p>
        </div>
      </div>

      <!-- 統計カード（5つのやつ）: クリックで各簡易ログへ切り替え -->
      <div class="stats-intro">
        <span class="stats-intro__hint">▼ カードをクリックすると、それぞれの簡易ログ（詳細履歴）を表示・切り替えできます</span>
      </div>
      <div class="stats">
        <button
          class="stat"
          :class="{ 'is-active': activeTab === 'stations' }"
          type="button"
          title="保有局の簡易ログを表示"
          @click="selectTab('stations')"
        >
          <span class="stat__num">{{ stats.stations }}</span>
          <span class="stat__label">保有局</span>
          <span class="stat__indicator">▼ ログ</span>
        </button>

        <button
          class="stat"
          :class="{ 'is-active': activeTab === 'sessions' }"
          type="button"
          title="放送セッションの簡易ログを表示"
          @click="selectTab('sessions')"
        >
          <span class="stat__num">{{ stats.sessions }}</span>
          <span class="stat__label">放送セッション</span>
          <span class="stat__indicator">▼ ログ</span>
        </button>

        <button
          class="stat"
          :class="{ 'is-active': activeTab === 'tracks' }"
          type="button"
          title="過去の曲ログを表示"
          @click="selectTab('tracks')"
        >
          <span class="stat__num">{{ stats.tracks }}</span>
          <span class="stat__label">曲ログ</span>
          <span class="stat__indicator">▼ ログ</span>
        </button>

        <button
          class="stat"
          :class="{ 'is-active': activeTab === 'messages' }"
          type="button"
          title="メッセージログを表示"
          @click="selectTab('messages')"
        >
          <span class="stat__num">{{ stats.messages }}</span>
          <span class="stat__label">メッセージ</span>
          <span class="stat__indicator">▼ ログ</span>
        </button>

        <button
          class="stat"
          :class="{ 'is-active': activeTab === 'favorites' }"
          type="button"
          title="お気に入りの簡易ログを表示"
          @click="selectTab('favorites')"
        >
          <span class="stat__num">{{ stats.favorites }}</span>
          <span class="stat__label">お気に入り</span>
          <span class="stat__indicator">▼ ログ</span>
        </button>
      </div>

      <!-- 簡易ログ表示エリア（選択中のタブを表示） -->
      <div ref="logAnchor" class="profile__logs">
        <!-- 1. 保有局ログ -->
        <section v-if="activeTab === 'stations'" class="block">
          <div class="block__head">
            <div class="block__head-title">
              <h3>📻 保有局 簡易ログ ({{ stations.length }}局)</h3>
              <span class="block__head-desc">あなたが管理・開局しているステーションの一覧です</span>
            </div>
            <div class="block__head-actions">
              <button class="btn btn--ghost" type="button" @click="loadStations">↻ 更新</button>
              <router-link class="btn btn--primary" to="/stations">＋ 開局する</router-link>
            </div>
          </div>
          <p v-if="!stations.length" class="block__empty">まだ局を持っていません。「＋ 開局する」から空き周波数を取得できます。</p>
          <div v-for="s in stations" :key="s.id" class="st">
            <div class="st__main">
              <span class="st__freq">{{ s.frequency.toFixed(1) }} MHz</span>
              <span class="st__name">{{ s.callsign }}</span>
              <span class="st__live" :class="{ 'is-live': s.is_live }">{{ s.is_live ? '● ON AIR' : '○ OFF' }}</span>
              <span class="st__listeners">👥 {{ s.listener_count }}</span>
            </div>
            <div class="st__actions">
              <router-link class="btn btn--ghost" :to="`/station/${s.id}`">掲示板へ</router-link>
              <button v-if="s.status !== 'live'" class="btn btn--ghost" type="button" @click="setAir(s, 'on-air')">ON AIR</button>
              <button v-else class="btn btn--ghost" type="button" @click="setAir(s, 'off-air')">OFF AIR</button>
              <button class="btn btn--ghost btn--danger" type="button" @click="closeStation(s)">廃局</button>
            </div>
          </div>
        </section>

        <!-- 2. 放送セッションログ -->
        <section v-else-if="activeTab === 'sessions'" class="block">
          <div class="block__head">
            <div class="block__head-title">
              <h3>🎙 放送セッション 簡易ログ ({{ sessions.length }}件)</h3>
              <span class="block__head-desc">過去の放送セッション（開始日時・放送時間・メッセージ数）の履歴です</span>
            </div>
            <button class="btn btn--ghost" type="button" @click="loadSessions">↻ 更新</button>
          </div>
          <p v-if="!sessions.length" class="block__empty">まだ放送セッションがありません。</p>
          <div v-for="s in sessions" :key="s.id" class="sess">
            <div class="sess__main">
              <span class="sess__title">{{ s.session_title || '無題のセッション' }}</span>
              <span class="sess__meta">{{ s.frequency != null ? s.frequency.toFixed(1) : '—' }}MHz {{ s.station_callsign }}</span>
              <span class="sess__meta">{{ fmt(s.started_at) }} ・ 放送時間: {{ mmss(s.duration_seconds || 0) }} ・ メッセージ: {{ s.total_messages }}件</span>
            </div>
            <span v-if="s.is_live" class="sess__live">● 放送中</span>
          </div>
        </section>

        <!-- 3. 曲ログ -->
        <section v-else-if="activeTab === 'tracks'" class="block">
          <div class="block__head">
            <div class="block__head-title">
              <h3>🎵 曲ログ 簡易履歴 (最新{{ tracks.length }}件)</h3>
              <span class="block__head-desc">保有局でオンエアされた楽曲の履歴です。クリックでYouTube再生や再リクエストができます</span>
            </div>
            <button class="btn btn--ghost" type="button" @click="loadTracks">↻ 更新</button>
          </div>
          <p v-if="!tracks.length" class="block__empty">まだ選曲ログがありません。</p>
          <div v-else class="log-wrap">
            <table class="log">
              <thead>
                <tr>
                  <th>日時</th>
                  <th>局</th>
                  <th>曲名</th>
                  <th>セッション</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="t in tracks" :key="t.id">
                  <td class="log__time" data-label="日時">{{ fmt(t.played_at) }}</td>
                  <td class="log__freq" data-label="局">
                    {{ t.frequency != null ? t.frequency.toFixed(1) : '—' }}
                    <span class="log__st">{{ t.station_callsign }}</span>
                  </td>
                  <td class="log__track" data-label="曲">
                    <a :href="`https://youtu.be/${t.youtube_id}`" target="_blank" rel="noopener" :title="t.title || t.youtube_id">
                      ♪ {{ t.title || t.youtube_id }}
                    </a>
                  </td>
                  <td class="log__session" data-label="セッション">{{ t.session_title || '—' }}</td>
                  <td class="log__actions" data-label="操作">
                    <button
                      class="btn btn--ghost btn--mini"
                      type="button"
                      :class="{ 'is-faved': songFavStore.isFavorite(t.youtube_id) }"
                      :title="songFavStore.isFavorite(t.youtube_id) ? '推し曲から外す' : '推し曲に追加'"
                      @click="toggleFavSong(t)"
                    >
                      {{ songFavStore.isFavorite(t.youtube_id) ? '♥ 推し' : '♡' }}
                    </button>
                    <button
                      class="btn btn--ghost btn--mini"
                      type="button"
                      title="YouTube URLをコピー"
                      @click="copyUrl(`https://youtu.be/${t.youtube_id}`)"
                    >
                      📋 コピー
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- 4. メッセージログ -->
        <section v-else-if="activeTab === 'messages'" class="block">
          <div class="block__head">
            <div class="block__head-title">
              <h3>💬 メッセージ 簡易ログ (最新{{ messages.length }}件)</h3>
              <span class="block__head-desc">保有局に投稿されたメッセージおよびご自身の投稿履歴です</span>
            </div>
            <button class="btn btn--ghost" type="button" @click="loadMessages">↻ 更新</button>
          </div>
          <p v-if="!messages.length" class="block__empty">まだメッセージ履歴がありません。</p>
          <div v-else class="msg-log-list">
            <div v-for="m in messages" :key="m.id" class="msg-log-item">
              <div class="msg-log-item__head">
                <span class="msg-log-item__author" :class="{ 'is-dj': m.is_dj, 'is-broadcaster': m.is_broadcaster }">
                  {{ m.sender_name || m.author || '名無し' }}
                </span>
                <span v-if="m.station_callsign" class="msg-log-item__station">
                  [{{ m.frequency != null ? m.frequency.toFixed(1) + 'MHz ' : '' }}{{ m.station_callsign }}]
                </span>
                <span class="msg-log-item__time">{{ fmt(m.created_at) }}</span>
              </div>
              <p class="msg-log-item__content">{{ m.content }}</p>
              <div v-if="m.youtube_id" class="msg-log-item__yt">
                <a :href="`https://youtu.be/${m.youtube_id}`" target="_blank" rel="noopener">
                  ▶ https://youtu.be/{{ m.youtube_id }}
                </a>
              </div>
            </div>
          </div>
        </section>

        <!-- 5. お気に入りログ -->
        <section v-else-if="activeTab === 'favorites'" class="block">
          <div class="block__head">
            <div class="block__head-title">
              <h3>★ お気に入り局 & ♡ 推し曲 簡易ログ</h3>
              <span class="block__head-desc">星を付けた局（{{ favorites.length }}局）と、イチ推し保存した楽曲（{{ songFavStore.favorites.length }}曲）です</span>
            </div>
            <button class="btn btn--ghost" type="button" @click="loadFavorites">↻ 更新</button>
          </div>

          <!-- お気に入り局 -->
          <div class="fav-section">
            <h4 class="fav-section__title">★ お気に入り局 ({{ favorites.length }})</h4>
            <p v-if="!favorites.length" class="block__empty">お気に入りの局はまだありません。局画面の「☆」で追加できます。</p>
            <div v-else class="fav">
              <router-link
                v-for="f in favorites"
                :key="f.id"
                class="fav__item"
                :to="`/station/${f.id}`"
              >
                <span class="fav__freq">{{ f.frequency.toFixed(1) }} MHz</span>
                <span class="fav__name">{{ f.callsign }}</span>
                <span class="fav__arrow">▶ 聴く</span>
              </router-link>
            </div>
          </div>

          <!-- お気に入り楽曲（推し曲） -->
          <div class="fav-section">
            <h4 class="fav-section__title">♡ 保存した推し曲 ({{ songFavStore.favorites.length }})</h4>
            <p v-if="!songFavStore.favorites.length" class="block__empty">
              まだ推し曲がありません。プレイヤーの「♡ イチ推し！」を押すとここに保存されます。
            </p>
            <div v-else class="fav-songs-grid">
              <div v-for="s in songFavStore.favorites" :key="s.videoId" class="fav-song-card">
                <a
                  class="fav-song-card__title"
                  :href="`https://youtu.be/${s.videoId}`"
                  target="_blank"
                  rel="noopener"
                  :title="s.title || s.videoId"
                >
                  ♪ {{ s.title || s.videoId }}
                </a>
                <div class="fav-song-card__actions">
                  <button
                    class="btn btn--ghost btn--mini"
                    type="button"
                    title="URLをコピー"
                    @click="copyUrl(`https://youtu.be/${s.videoId}`)"
                  >
                    📋 コピー
                  </button>
                  <button
                    class="btn btn--ghost btn--mini btn--danger"
                    type="button"
                    title="削除"
                    @click="songFavStore.removeSong(s.videoId)"
                  >
                    ✕ 削除
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { toastOk, toastInfo, toastError } from '../toast'
import { useAuthStore } from '../stores/auth'
import { useSongFavoritesStore } from '../stores/songFavorites'

const auth = useAuthStore()
const songFavStore = useSongFavoritesStore()

const user = ref(auth.user || {})
const stats = ref({ stations: 0, sessions: 0, tracks: 0, messages: 0, favorites: 0 })
const stations = ref([])
const tracks = ref([])
const sessions = ref([])
const messages = ref([])
const favorites = ref([])

// 現在選択されている簡易ログタブ ('stations' | 'sessions' | 'tracks' | 'messages' | 'favorites')
const activeTab = ref('stations')
const logAnchor = ref(null)

const initial = computed(() => (user.value.username || '?').slice(0, 1).toUpperCase())
const roleLabel = computed(
  () =>
    ({ listener: 'リスナー', broadcaster: 'パーソナリティ', admin: '管理者' }[user.value.role] ||
      user.value.role ||
      '')
)

function selectTab(tabKey) {
  activeTab.value = tabKey
  // スムーズスクロールでログ表示位置に合わせる
  if (logAnchor.value) {
    logAnchor.value.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }
}

function pad(n) {
  return String(n).padStart(2, '0')
}
function fmt(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  return `${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
function fmtDate(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()}`
}
function mmss(s) {
  s = Math.max(0, Math.floor(s || 0))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  if (h > 0) {
    return `${h}:${pad(m)}:${pad(sec)}`
  }
  return `${pad(m)}:${pad(sec)}`
}

async function copyUrl(url) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(url)
      toastOk('URLをコピーしました')
      return
    }
    throw new Error('clipboard unavailable')
  } catch (e) {
    toastInfo(url)
  }
}

function toggleFavSong(t) {
  songFavStore.toggleFavorite({
    videoId: t.youtube_id,
    title: t.title || t.youtube_id,
  })
}

async function loadProfile() {
  try {
    const res = await api('/me')
    user.value = res.user || {}
    stats.value = res.stats || stats.value
  } catch (e) {
    console.error(e)
  }
}
async function loadStations() {
  try {
    const res = await api('/stations/mine')
    stations.value = res.stations || []
  } catch (e) {
    stations.value = []
  }
}
async function loadTracks() {
  try {
    const res = await api('/me/tracks?limit=100')
    tracks.value = res.tracks || []
  } catch (e) {
    tracks.value = []
  }
}
async function loadSessions() {
  try {
    const res = await api('/me/sessions?limit=50')
    sessions.value = res.sessions || []
  } catch (e) {
    sessions.value = []
  }
}
async function loadMessages() {
  try {
    const res = await api('/me/messages?limit=60')
    messages.value = res.messages || []
  } catch (e) {
    messages.value = []
  }
}
async function loadFavorites() {
  try {
    const res = await api('/favorites')
    favorites.value = res.favorites || []
  } catch (e) {
    favorites.value = []
  }
}

async function setAir(s, action) {
  try {
    const res = await api(`/stations/${s.id}/${action}`, { method: 'POST' })
    s.status = res.status
    s.is_live = res.status === 'live'
    toastOk(res.status === 'live' ? 'ON AIR にしました' : '停波しました（OFF AIR）')
  } catch (e) {
    toastError(`切替に失敗しました: ${e.message}`)
  }
}

async function closeStation(s) {
  if (!confirm('廃局して周波数を返還しますか？（チャット・番組も削除されます）')) return
  try {
    await api(`/stations/${s.id}`, { method: 'DELETE' })
    stations.value = stations.value.filter((x) => x.id !== s.id)
    await loadProfile()
    toastOk('廃局しました（周波数を返還）')
  } catch (e) {
    toastError(`廃局に失敗しました: ${e.message}`)
  }
}

onMounted(async () => {
  if (!auth.isLoggedIn) return
  await Promise.all([
    loadProfile(),
    loadStations(),
    loadTracks(),
    loadSessions(),
    loadMessages(),
    loadFavorites(),
  ])
})
</script>

<style scoped>
.profile__guest {
  color: var(--text-dim);
  font-size: 14px;
}
.profile__guest a {
  color: var(--green);
}

.profile__card {
  display: flex;
  align-items: center;
  gap: 18px;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  padding: 20px;
  position: relative;
}
.profile__card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background-image: repeating-linear-gradient(45deg, #1c1c1c 0 6px, #0a0a0a 6px 12px);
}
.profile__avatar {
  width: 64px;
  height: 64px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  font-weight: 800;
  color: #000;
  background: var(--green);
}
.profile__name {
  margin: 0 0 6px;
  font-size: 22px;
  color: var(--green);
}
.profile__meta {
  margin: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  font-size: 12px;
  color: var(--text-dim);
}
.role {
  font-size: 11px;
  letter-spacing: 1px;
  padding: 2px 8px;
  border: 1px solid var(--line-strong);
  color: var(--text-dim);
}
.role--broadcaster,
.role--admin {
  color: var(--green);
  border-color: var(--green);
}

.stats-intro {
  margin: 16px 0 6px;
}
.stats-intro__hint {
  font-size: 11px;
  color: var(--text-dim);
  letter-spacing: 0.5px;
}

/* 5つの統計カード（インタラクティブなボタン化） */
.stats {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
  margin: 0 0 16px;
}
.stat {
  background: var(--panel);
  border: 1px solid var(--line-strong);
  padding: 14px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: center;
  cursor: pointer;
  border-radius: 0;
  font-family: inherit;
  transition: all 0.15s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
  outline: none;
}
.stat:hover {
  border-color: var(--green);
  background: var(--panel-deep);
  transform: translateY(-2px);
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.6);
}
.stat.is-active {
  border-color: var(--green);
  background: #161616;
  border-bottom: 3px solid var(--green);
  box-shadow: 0 0 16px rgba(255, 255, 255, 0.08);
}
.stat__num {
  font-size: 26px;
  font-weight: 800;
  color: var(--green);
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}
.stat__label {
  font-size: 11px;
  color: var(--text-dim);
  letter-spacing: 1px;
  white-space: nowrap;
}
.stat__indicator {
  font-size: 9px;
  color: var(--faint);
  margin-top: 2px;
  letter-spacing: 0.5px;
}
.stat.is-active .stat__indicator {
  color: var(--green);
  font-weight: 700;
}

/* 簡易ログ表示ブロック */
.profile__logs {
  margin-top: 8px;
}

.block {
  background: var(--panel);
  border: 1px solid var(--line-strong);
  margin-bottom: 16px;
  animation: fadeIn 0.15s ease-out;
}
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line-strong);
  background: var(--panel-deep);
  flex-wrap: wrap;
}
.block__head-title {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.block__head h3 {
  margin: 0;
  font-size: 15px;
  color: var(--green);
  letter-spacing: 1px;
}
.block__head-desc {
  font-size: 11px;
  color: var(--text-dim);
}
.block__head-actions {
  display: flex;
  gap: 8px;
}
.block__empty {
  padding: 24px 16px;
  color: var(--text-dim);
  font-size: 12.5px;
  text-align: center;
  line-height: 1.6;
}

/* 局管理リスト */
.st {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  flex-wrap: wrap;
}
.st:last-child {
  border-bottom: none;
}
.st__main {
  flex: 1;
  min-width: 240px;
  display: flex;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
}
.st__freq {
  color: var(--green);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  font-size: 15px;
}
.st__name {
  color: var(--text);
  font-weight: 600;
  font-size: 14px;
}
.st__live {
  font-size: 11px;
  letter-spacing: 1px;
  color: var(--text-dim);
}
.st__live.is-live {
  color: var(--green);
}
.st__listeners {
  font-size: 12px;
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
}
.st__actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.btn--danger:hover {
  border-color: #ff8080;
  color: #ff8080;
}

/* 放送セッション */
.sess {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  font-size: 13px;
}
.sess:last-child {
  border-bottom: none;
}
.sess__main {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  flex: 1;
}
.sess__title {
  color: var(--text);
  font-weight: 700;
}
.sess__meta {
  color: var(--text-dim);
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
}
.sess__live {
  color: var(--green);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1px;
  white-space: nowrap;
}

/* 曲ログ */
.log-wrap {
  overflow-x: auto;
}
.log {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
.log th {
  text-align: left;
  padding: 10px 14px;
  background: var(--panel-deep);
  border-bottom: 1px solid var(--line-strong);
  font-size: 11px;
  letter-spacing: 1px;
  color: var(--text-dim);
}
.log td {
  padding: 9px 14px;
  border-bottom: 1px solid var(--line);
}
.log tr:last-child td {
  border-bottom: none;
}
.log__time {
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  font-size: 11px;
}
.log__freq {
  color: var(--green);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.log__st {
  color: var(--text-dim);
  font-size: 11px;
  margin-left: 4px;
}
.log__track a {
  color: var(--text);
  text-decoration: none;
}
.log__track a:hover {
  color: var(--green);
  text-decoration: underline;
}
.log__session {
  color: var(--text-dim);
  font-size: 11.5px;
}
.log__actions {
  white-space: nowrap;
  display: flex;
  gap: 4px;
}
.btn--mini {
  font-size: 10.5px;
  padding: 3px 6px;
}
.btn--mini.is-faved {
  color: #ff6b8b;
  border-color: #ff6b8b;
}

/* メッセージログ一覧 */
.msg-log-list {
  display: flex;
  flex-direction: column;
}
.msg-log-item {
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.msg-log-item:last-child {
  border-bottom: none;
}
.msg-log-item__head {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 11.5px;
  flex-wrap: wrap;
}
.msg-log-item__author {
  font-weight: 700;
  color: var(--green);
}
.msg-log-item__author.is-dj {
  color: #ffde59;
}
.msg-log-item__station {
  color: var(--text-dim);
  font-size: 11px;
}
.msg-log-item__time {
  margin-left: auto;
  color: var(--faint);
  font-variant-numeric: tabular-nums;
  font-size: 10.5px;
}
.msg-log-item__content {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--text);
  word-break: break-word;
}
.msg-log-item__yt a {
  font-size: 11.5px;
  color: var(--green);
  text-decoration: underline;
}

/* お気に入り */
.fav-section {
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
}
.fav-section:last-child {
  border-bottom: none;
}
.fav-section__title {
  margin: 0 0 10px;
  font-size: 13px;
  color: var(--green);
  letter-spacing: 0.5px;
}
.fav {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 10px;
}
.fav__item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  background: var(--panel-deep);
  border: 1px solid var(--line-strong);
  color: var(--text);
  text-decoration: none;
  transition: all 0.12s ease;
}
.fav__item:hover {
  border-color: var(--green);
  transform: translateY(-1px);
}
.fav__freq {
  color: var(--green);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.fav__name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
}
.fav__arrow {
  color: var(--text-dim);
  font-size: 11px;
}

.fav-songs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 10px;
}
.fav-song-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 12px;
  background: var(--panel-deep);
  border: 1px solid var(--line);
}
.fav-song-card__title {
  color: var(--text);
  font-size: 12.5px;
  text-decoration: none;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}
.fav-song-card__title:hover {
  color: var(--green);
  text-decoration: underline;
}
.fav-song-card__actions {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}

@media (max-width: 900px) {
  .stats {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 600px) {
  .stats {
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
  }
  .stat {
    padding: 10px 6px;
  }
  .stat__num {
    font-size: 22px;
  }
  .st {
    flex-direction: column;
    align-items: stretch;
  }
  .st__actions {
    justify-content: flex-end;
  }
}
</style>
