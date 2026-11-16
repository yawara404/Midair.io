<template>
  <div class="station-view">
    <div v-if="stationLoadError" class="feedback-panel" role="alert"><h3>放送局に接続できませんでした</h3><p>通信環境を確認して、もう一度お試しください。</p><button class="btn btn--primary" @click="loadStations">もう一度接続する</button></div>
    <div v-else class="station-view__grid">
      <!-- チューナーは PC では常時表示。モバイル（幅1080px以下）のみ開閉式（既定は閉じた状態） -->
      <div class="station-view__tuner" :class="{ 'is-collapsed': !tunerOpen }">
        <button
          class="station-view__tuner-toggle"
          type="button"
          :aria-expanded="tunerOpen ? 'true' : 'false'"
          @click="tunerOpen = !tunerOpen"
        >
          <span>{{ tunerOpen ? '▲ チューナーを閉じる' : '▼ チューナーを開く' }}</span>
          <span class="station-view__tuner-freq">{{ frequency.toFixed(1) }} MHz</span>
        </button>
        <RadioTuner
          :channels="stations"
          :current-frequency="dialFrequency"
          :tuned-frequency="frequency"
          :listener-count="listenerCount"
          show-commit
          :can-commit="canCommit"
          @change-frequency="onDial"
          @commit="commitDial"
        />
        <!-- ダイヤルが空き周波数を指しているときは、そのまま切り替えずに案内する -->
        <p v-if="dialDiffers && !pendingStation" class="station-view__hint">
          {{ dialFrequency.toFixed(1) }}MHz は空き周波数です（放送なし）。
          <router-link to="/frequencies">周波数マップ</router-link> から開局できます。
        </p>
      </div>

      <!-- メインエリア: チャットストリーム -->
      <section class="station-view__stream">
        <div class="now">
          <span class="now__dot" :class="{ 'is-live': currentStation && currentStation.is_live }"></span>
          <span class="now__callsign">{{ currentStation ? currentStation.callsign : '—' }}</span>
          <span v-if="currentStation && currentStation.is_bot" class="now__bot">🤖 AUTO DJ</span>
          <span class="now__freq">{{ frequency.toFixed(1) }} MHz</span>
          <span class="now__listeners" title="いま聴いている人数">👥 {{ listenerCount }}</span>

          <!-- 推し曲一覧ボタン -->
          <button
            class="btn btn--ghost now__fav-songs-btn"
            type="button"
            title="お気に入り楽曲一覧（抽選に参加できます）"
            @click="favModalOpen = true"
          >
            ♡ 推し曲 ({{ songFavStore.favorites.length }})
          </button>

          <button
            class="btn btn--ghost now__share"
            type="button"
            title="この局のURLをコピー"
            @click="copyLink"
          >🔗</button>
          <button
            v-if="auth.isLoggedIn"
            class="btn btn--ghost now__fav"
            title="この局をお気に入り登録"
            @click="toggleFavorite"
          >
            {{ favorited ? '★' : '☆' }}
          </button>
        </div>

        <!-- モバイル専用: ミニプレイヤーバー（Kiite Cafe スタイル: スクロール不要で曲把握・音量・イチ推し） -->
        <div v-if="currentTrackTitle || playerTrack.videoId" class="station-view__mini-player">
          <div class="mini-player__left">
            <span class="mini-player__icon">♪</span>
            <MarqueeText
              class="mini-player__title"
              :text="currentTrackTitle || 'オンエア中'"
            />
          </div>
          <div class="mini-player__right">
            <button
              class="mini-player__fav-btn"
              type="button"
              title="イチ推し！"
              @click="triggerPlayerFav"
            >
              ♥ 推し!
            </button>
            <button
              class="mini-player__scroll-btn"
              type="button"
              title="プレイヤーを見る"
              @click="scrollToPlayer"
            >
              📻
            </button>
          </div>
        </div>

        <!-- スレッド情報（2chライク） -->
        <div class="thread-bar">
          <span class="thread-bar__no">第{{ thread ? thread.number : 1 }}スレ</span>
          <span class="thread-bar__title">{{ currentStation ? currentStation.callsign : '—' }}</span>
          <span class="thread-bar__count">{{ thread ? thread.post_count : 0 }} / {{ maxPosts }}</span>
          <router-link
            v-if="currentStation"
            class="thread-bar__archive"
            :to="`/archive?station=${currentStation.id}`"
          >過去スレ</router-link>
          <!-- 開局者・管理者のみ: DJの自動退出などの設定 -->
          <button
            v-if="isBroadcaster"
            class="thread-bar__djset"
            type="button"
            title="DJ設定（自動退出までの時間）"
            @click="openDjSettings"
          >🎙 DJ設定</button>
        </div>

        <div v-if="!connected && currentStation" class="connection-note" role="status">
          <template v-if="connecting || reconnectScheduled">チャットに再接続しています…</template>
          <template v-else>チャットに接続していません。</template>
          <button type="button" @click="connect(currentStation.id)">今すぐ再接続</button>
        </div>
        <ChatStream
          :messages="messages"
          :my-handle="handle"
          @request-track="onRequestFromItem"
        />
        <MessageInput
          ref="messageInputRef"
          :disabled="!connected"
          :broadcaster="isBroadcaster"
          @send="sendChat"
          @request-youtube="requestYoutube"
          @call-dj="openDjCall"
        />
      </section>

      <!-- サイドエリア: プレイヤー & 再生ログ -->
      <div ref="sideEl" class="station-view__side">
        <RadioPlayer
          ref="radioPlayerRef"
          :video-id="playerTrack.videoId"
          :started-at="playerTrack.startedAt"
          :channel-name="currentStation ? currentStation.callsign : ''"
          :status="currentStation ? currentStation.status : ''"
          @player-error="onPlayerError"
          @ended="onPlayerEnded"
          @track-info="onTrackInfo"
          @fav="onPlayerFav"
        />
        <PlayLog
          ref="playLogRef"
          :station-id="currentStation ? currentStation.id : null"
          :latest="latestTrack"
          :reload-key="trackReloadKey"
          :candidates="lotteryCandidates"
          :winner="lotteryWinner"
          :lottery-error="lotteryError"
          @select-request="onRequestFromItem"
          @reload-lottery="loadLottery"
          @tracks="onTracksLoaded"
        />
      </div>
    </div>

    <!-- お気に入り楽曲モーダル -->
    <div v-if="favModalOpen" class="fav-modal" @click.self="favModalOpen = false">
      <div class="fav-modal__panel" role="dialog" aria-modal="true" aria-label="お気に入り楽曲一覧">
        <div class="fav-modal__head">
          <span>♡ お気に入り楽曲一覧（{{ songFavStore.favorites.length }}曲）</span>
          <button class="fav-modal__close" type="button" @click="favModalOpen = false">✕</button>
        </div>
        <div class="fav-modal__body">
          <p v-if="!songFavStore.favorites.length" class="fav-modal__empty">
            お気に入り楽曲がまだありません。<br />
            オンエア中に「♡ イチ推し！」を押すとここに保存されます。
          </p>
          <ul v-else class="fav-modal__list">
            <li v-for="s in songFavStore.favorites" :key="s.videoId" class="fav-modal__item">
              <div class="fav-modal__item-info">
                <a
                  class="fav-modal__title"
                  :href="`https://youtu.be/${s.videoId}`"
                  target="_blank"
                  rel="noopener"
                >
                  ♪ {{ s.title || s.videoId }}
                </a>
                <span v-if="s.author" class="fav-modal__author">{{ s.author }}</span>
              </div>
              <div class="fav-modal__item-actions">
                <button
                  class="btn btn--amber btn--sm"
                  type="button"
                  @click="requestAndCloseFav(s.videoId)"
                >
                  抽選
                </button>
                <button
                  class="btn btn--ghost btn--sm"
                  type="button"
                  title="削除"
                  @click="songFavStore.removeSong(s.videoId)"
                >
                  ✕
                </button>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <!-- 「DJを呼ぶ」/ DJ設定 モーダル（呼び出し＋自動退出までの時間） -->
    <DjModal
      :open="djModalOpen"
      :mode="djModalMode"
      :station="currentStation"
      :can-edit="isBroadcaster"
      :initial-message="djCallText"
      @close="djModalOpen = false"
      @saved="onDjSettingsSaved"
      @call="onDjCall"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import RadioTuner from '../components/RadioTuner.vue'
import ChatStream from '../components/ChatStream.vue'
import MessageInput from '../components/MessageInput.vue'
import RadioPlayer from '../components/RadioPlayer.vue'
import PlayLog from '../components/PlayLog.vue'
import DjModal from '../components/DjModal.vue'
import MarqueeText from '../components/MarqueeText.vue'
import { api, getToken, wsHost, wsPath } from '../api'
import { trackEvent } from '../analytics'
import { applyNowPlayingMeta, canonicalUrl } from '../seo'
import { toastOk, toastInfo, toastError } from '../toast'
import { useAuthStore } from '../stores/auth'
import { useSongFavoritesStore } from '../stores/songFavorites'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const songFavStore = useSongFavoritesStore()

const lotteryCandidates = ref([])
const lotteryWinner = ref(null)
const lotteryError = ref(false)
const stations = ref([])
const stationLoadError = ref(false)
const frequency = ref(80.0)
const dialFrequency = ref(80.0)
const messages = ref([])
const thread = ref(null)
const maxPosts = ref(1000)
const handle = ref('')
const connected = ref(false)
const listenerCount = ref(0)
const track = ref({ videoId: null, startedAt: null })
const latestTrack = ref(null)
const trackReloadKey = ref(0)
const favorited = ref(false)
const isBroadcaster = ref(false)

// 現在の楽曲タイトル（Kiite Cafe スタイル: タブタイトル連動用）
const currentTrackTitle = ref('')

// Refs
const messageInputRef = ref(null)
const radioPlayerRef = ref(null)
const playLogRef = ref(null)
const sideEl = ref(null)

// モーダル
const djModalOpen = ref(false)
const djModalMode = ref('call')
const djCallText = ref('')
const favModalOpen = ref(false)

function openDjCall(text) {
  djCallText.value = (text || '').trim()
  djModalMode.value = 'call'
  djModalOpen.value = true
}

function openDjSettings() {
  djCallText.value = ''
  djModalMode.value = 'settings'
  djModalOpen.value = true
}

async function copyLink() {
  const url = new URL(router.resolve(`/station/${currentStation.value?.id || route.params.id}`).href, location.href).href
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(url)
      toastOk('この局のURLをコピーしました')
      return
    }
    throw new Error('clipboard unavailable')
  } catch (e) {
    toastInfo(url)
  }
}

function onDjCall(message) {
  callDj((message || '').trim())
  trackEvent('dj_call', {
    station_id: currentStation.value ? currentStation.value.id : null,
    with_message: Boolean((message || '').trim()),
  })
}

function onDjSettingsSaved(station) {
  if (!station) return
  const i = stations.value.findIndex((s) => s.id === station.id)
  if (i >= 0) stations.value[i] = { ...stations.value[i], ...station }
}

const tunerOpen = ref(false)
let socket = null
let reconnectTimer = null
let reconnectAttempt = 0
let activeStationId = null
let connectedOnce = false
let manualClose = false
const connecting = ref(false)
const reconnectScheduled = ref(false)

const currentStation = computed(
  () => stations.value.find((s) => Math.abs(s.frequency - frequency.value) < 0.05) || null
)
const pendingStation = computed(
  () => stations.value.find((s) => Math.abs(s.frequency - dialFrequency.value) < 0.05) || null
)
const dialDiffers = computed(() => Math.abs(dialFrequency.value - frequency.value) >= 0.05)
const canCommit = computed(() => Boolean(pendingStation.value) && dialDiffers.value)

const playerTrack = computed(() => {
  if (currentStation.value && currentStation.value.status === 'off_air') {
    return { videoId: null, startedAt: null }
  }
  return track.value
})

function wsUrl(stationId) {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  const token = getToken()
  const qs = token ? `?token=${encodeURIComponent(token)}` : ''
  return `${proto}://${wsHost()}${wsPath()}/${stationId}${qs}`
}

function clearReconnect() {
  if (reconnectTimer) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
  reconnectScheduled.value = false
}

// 切断されたら自動で再接続する（1s→2s→4s…最大15s）。
// オフラインの間は待機し、オンライン復帰時にすぐつなぎ直す。
function scheduleReconnect() {
  if (manualClose || !activeStationId) return
  clearReconnect()
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    reconnectScheduled.value = true
    return
  }
  reconnectScheduled.value = true
  const delay = Math.min(1000 * 2 ** reconnectAttempt, 15000)
  reconnectAttempt += 1
  reconnectTimer = setTimeout(() => {
    reconnectTimer = null
    if (manualClose || !activeStationId) return
    connect(activeStationId, true)
  }, delay)
}

function onOnline() {
  if (!activeStationId || manualClose || connected.value) return
  clearReconnect()
  connect(activeStationId, true)
}

// スマホのスリープ復帰など、タブが再表示されたときもつなぎ直す
function onVisibilityChange() {
  if (!document.hidden) onOnline()
}

function connect(stationId, isRetry = false) {
  manualClose = false
  const changed = activeStationId !== stationId
  if (changed) {
    reconnectAttempt = 0
    connectedOnce = false
  }
  activeStationId = stationId
  clearReconnect()
  if (socket) {
    socket.onopen = null
    socket.onclose = null
    socket.onmessage = null
    socket.onerror = null
    try {
      socket.close()
    } catch (e) {}
    socket = null
  }
  connected.value = false
  connecting.value = true
  const ws = new WebSocket(wsUrl(stationId))
  socket = ws
  ws.onopen = () => {
    if (socket !== ws) return
    connected.value = true
    connecting.value = false
    reconnectScheduled.value = false
    reconnectAttempt = 0
    // 再接続時は、切断中に流れたチャットを取りこぼさないよう読み直す
    if (isRetry || connectedOnce) loadThread(stationId)
    connectedOnce = true
  }
  ws.onclose = (event) => {
    if (socket !== ws) return
    connected.value = false
    connecting.value = false
    // 局が存在しない（4404）場合は再接続しない
    if (event && event.code === 4404) return
    // onerror で既に予約済みなら二重に増やさない
    if (reconnectTimer) return
    scheduleReconnect()
  }
  ws.onerror = () => {
    if (socket !== ws) return
    connecting.value = false
    // onclose が来ない環境もあるため、未接続なら再接続を予約する
    if (!connected.value) scheduleReconnect()
  }
  ws.onmessage = (event) => {
    if (socket !== ws) return
    let data
    try {
      data = JSON.parse(event.data)
    } catch {
      return
    }
    handleEvent(data)
  }
}

function handleEvent(data) {
  switch (data.type) {
    case 'lottery_update':
      lotteryCandidates.value = data.candidates || []
      lotteryError.value = false
      break
    case 'lottery_drawn':
      lotteryWinner.value = data.winner
      break
    case 'lottery_entered':
      toastOk('抽選候補に追加しました')
      // 追加できたことがすぐ分かるよう「抽選候補」タブを開く
      playLogRef.value?.showLottery?.()
      break
    case 'welcome':
      lotteryCandidates.value = data.candidates || []
      lotteryError.value = false
      handle.value = data.handle
      isBroadcaster.value = Boolean(data.is_broadcaster)
      if (data.track) {
        track.value = { videoId: data.track.youtube_video_id, startedAt: data.track.playback_started_at }
      }
      syncNowPlayingMeta({
        videoId: data.track ? data.track.youtube_video_id : '',
        title: data.track ? data.track.title : '',
      })
      break
    case 'message':
      messages.value.push(data)
      if (thread.value) thread.value.post_count += 1
      break
    case 'message_deleted':
      messages.value = messages.value.filter((m) => m.id !== data.id)
      break
    case 'thread_update':
      if (data.thread) {
        thread.value = data.thread
        messages.value = []
      }
      break
    case 'system':
      messages.value.push({
        id: `sys-${Date.now()}-${Math.random()}`,
        author: 'SYS',
        content: data.content,
        message_type: 'system',
      })
      if (data.listener_count != null) listenerCount.value = data.listener_count
      break
    case 'track_update':
      track.value = { videoId: data.youtube_video_id, startedAt: data.playback_started_at }
      currentTrackTitle.value = ''
      if (data.track) {
        latestTrack.value = { ...data.track, _at: Date.now() }
      } else {
        trackReloadKey.value += 1
      }
      syncNowPlayingMeta({ videoId: data.youtube_video_id, title: data.track ? data.track.title : '' })
      break
    case 'live_update':
      if (currentStation.value) {
        currentStation.value.is_live = data.is_live
        if (data.status) currentStation.value.status = data.status
      }
      syncNowPlayingMeta({ videoId: playerTrack.value.videoId, title: currentTrackTitle.value })
      break
    case 'frequency_status':
      if (currentStation.value && Math.abs(currentStation.value.frequency - data.frequency) < 0.05) {
        currentStation.value.status = data.status
        currentStation.value.is_live = data.status === 'live'
        syncNowPlayingMeta({ videoId: playerTrack.value.videoId, title: currentTrackTitle.value })
      }
      break
    case 'error':
      messages.value.push({
        id: `err-${Date.now()}-${Math.random()}`,
        author: 'SYS',
        content: data.content,
        message_type: 'system',
      })
      break
  }
}

async function loadThread(stationId) {
  try {
    const res = await api(`/stations/${stationId}/thread`)
    thread.value = res.thread || null
    maxPosts.value = res.max_posts || 1000
    messages.value = res.messages || []
  } catch (e) {
    // 通信が一時的に失敗しても、表示中のメッセージは消さない
  }
}

async function loadStations() {
  stationLoadError.value = false
  try {
    const res = await api('/stations')
    stations.value = res.stations || []
    if (!stations.value.length) { router.replace('/stations'); return }
    const routeId = Number(route.params.id)
    const target = stations.value.find((s) => s.id === routeId)
    if (!target) {
      router.replace('/')
      return
    }
    tuneTo(target)
  } catch (e) {
    stationLoadError.value = true
  }
}

function onDial(freq) {
  dialFrequency.value = Math.round(freq * 10) / 10
}

function commitDial() {
  const s = pendingStation.value
  if (!s || !dialDiffers.value) return
  trackEvent('tune_station', {
    station_id: s.id,
    frequency: s.frequency,
    callsign: s.callsign,
  })
  if (Number(route.params.id) === s.id) {
    tuneTo(s)
    return
  }
  router.push(`/station/${s.id}`)
}

function tuneTo(station) {
  if (!station) return
  lotteryCandidates.value = []
  lotteryWinner.value = null
  lotteryError.value = false
  frequency.value = station.frequency
  dialFrequency.value = station.frequency
  listenerCount.value = station.listener_count || 0
  track.value = { videoId: station.current_youtube_id, startedAt: station.playback_started_at }
  currentTrackTitle.value = ''
  syncNowPlayingMeta({ videoId: station.status === 'off_air' ? '' : station.current_youtube_id })
  messages.value = []
  thread.value = null
  loadThread(station.id)
  connect(station.id)
  refreshFavorite()
  updatePageTitle()
}

function sendChat(text) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: 'chat', content: text }))
  }
}

function requestYoutube(value) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: 'youtube_request', url: value }))
    trackEvent('track_request', {
      station_id: currentStation.value ? currentStation.value.id : null,
      broadcaster: isBroadcaster.value,
    })
  }
}

function callDj(text) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({ type: 'dj_call', content: text }))
  }
}

// 再生ログやお気に入りから曲を選択してリクエスト欄にセット（または即時送信）
function onRequestFromItem(url) {
  if (!connected.value) { toastError('チャットに接続してから抽選に参加してください'); return }
  requestYoutube(url)
}

async function loadLottery() {
  const id = currentStation.value?.id
  if (!id) return
  try {
    const result = await api(`/stations/${id}/lottery`)
    if (currentStation.value?.id === id) { lotteryCandidates.value = result.candidates || []; lotteryError.value = false }
  } catch (_) { if (currentStation.value?.id === id) lotteryError.value = true }
}

// お気に入りモーダルからリクエストしてモーダルを閉じる
function requestAndCloseFav(videoId) {
  if (!videoId) return
  const url = `https://youtu.be/${videoId}`
  onRequestFromItem(url)
  favModalOpen.value = false
}

// 同じ曲の間は、先に取得できたタイトル・アーティストを保持する
// （WebSocket の welcome / track_update がタイトル無しで届いても消さない）
let metaVideoId = ''
let metaTitle = ''
let metaAuthor = ''

// Now Playing（再生中の曲）に合わせて OGP / Twitterカードを更新する。
// Kiite Cafe の「なうぷれ」と同じく、YouTube のサムネイルをプレビュー画像に使う。
function syncNowPlayingMeta(info = {}) {
  const s = currentStation.value
  const offAir = !s || s.status === 'off_air'
  const videoId = offAir ? '' : (info.videoId || s.current_youtube_id || '')
  if (videoId !== metaVideoId) {
    metaVideoId = videoId
    metaTitle = ''
    metaAuthor = ''
  }
  if (info.title) metaTitle = info.title
  if (info.author) metaAuthor = info.author
  applyNowPlayingMeta({
    title: metaTitle,
    author: metaAuthor,
    videoId,
    callsign: s ? s.callsign : '',
    frequency: s ? `${s.frequency.toFixed(1)}MHz` : '',
    url: canonicalUrl(route.path),
  })
}

// PlayLog が取得した再生ログの最新曲を OGP / ページタイトルへ反映する
// （曲名のためのAPIを別途呼ばず、再生ログの取得結果を再利用する）
function onTracksLoaded(list) {
  const t = (list || [])[0]
  if (!t || !t.youtube_id) return
  if (currentStation.value && currentStation.value.status === 'off_air') return
  if (track.value.videoId && t.youtube_id !== track.value.videoId) return
  if (!currentTrackTitle.value && t.title) {
    currentTrackTitle.value = t.title
    updatePageTitle()
  }
  syncNowPlayingMeta({ videoId: t.youtube_id, title: t.title || '' })
}

// RadioPlayer からの曲情報通知
function onTrackInfo(info) {
  if (!info) return
  currentTrackTitle.value = info.title || ''
  updatePageTitle()
  syncNowPlayingMeta(info)
}

// ページのタイトルを Kiite Cafe スタイルで更新
function updatePageTitle() {
  const ch = currentStation.value ? currentStation.value.callsign : 'Midair'
  const freq = frequency.value ? `${frequency.value.toFixed(1)}MHz` : ''
  if (currentTrackTitle.value) {
    document.title = `♪ ${currentTrackTitle.value} - ${ch} (${freq}) | Midair.io`
  } else {
    document.title = `${ch} (${freq}) | Midair.io`
  }
}

// モバイルミニプレイヤーからプレイヤー本体の「イチ推し」を発火
function triggerPlayerFav() {
  if (radioPlayerRef.value && radioPlayerRef.value.onPushFav) {
    radioPlayerRef.value.onPushFav()
  }
}

function scrollToPlayer() {
  if (sideEl.value) {
    sideEl.value.scrollIntoView({ behavior: 'smooth' })
  }
}

function onPlayerFav(favData) {
  // イチ推し完了トースト（さりげなく）
  if (favData.count === 1) {
    toastOk(`♥ 『${favData.title || 'この曲'}』をイチ推ししました！`)
  }
}

async function onPlayerEnded({ videoId } = {}) {
  const s = currentStation.value
  if (!s || !videoId) return
  try {
    if (s.is_bot) {
      await api(`/stations/${s.id}/bot/ended`, {
        method: 'POST',
        body: JSON.stringify({ video_id: videoId }),
      })
    } else {
      await api(`/stations/${s.id}/track-ended`, {
        method: 'POST',
        body: JSON.stringify({ video_id: videoId, reason: 'ended' }),
      })
    }
  } catch (e) {}
}

async function onPlayerError({ videoId } = {}) {
  const s = currentStation.value
  if (!s || !videoId) return
  try {
    if (s.is_bot) {
      await api(`/stations/${s.id}/bot/report`, {
        method: 'POST',
        body: JSON.stringify({ video_id: videoId }),
      })
    } else {
      await api(`/stations/${s.id}/track-ended`, {
        method: 'POST',
        body: JSON.stringify({ video_id: videoId, reason: 'error' }),
      })
    }
  } catch (e) {}
}

async function refreshFavorite() {
  const s = currentStation.value
  if (!s || !auth.isLoggedIn) {
    favorited.value = false
    return
  }
  try {
    const res = await api('/favorites')
    favorited.value = (res.favorites || []).some((f) => f.id === s.id)
  } catch (e) {
    favorited.value = false
  }
}

async function toggleFavorite() {
  const s = currentStation.value
  if (!s || !auth.isLoggedIn) return
  try {
    if (favorited.value) {
      await api(`/stations/${s.id}/favorite`, { method: 'DELETE' })
      favorited.value = false
      toastInfo('お気に入りから外しました')
      trackEvent('favorite_remove', { station_id: s.id, frequency: s.frequency })
    } else {
      await api(`/stations/${s.id}/favorite`, { method: 'POST' })
      favorited.value = true
      toastOk('★ お気に入りに追加しました')
      trackEvent('favorite_add', { station_id: s.id, frequency: s.frequency })
    }
  } catch (e) {
    toastError(`お気に入りを更新できませんでした: ${e.message}`)
  }
}

watch(
  () => route.params.id,
  (id) => {
    const s = stations.value.find((x) => x.id === Number(id))
    if (s) tuneTo(s)
  }
)

function closeFavorites(event) { if (event.key === 'Escape') favModalOpen.value = false }
onMounted(() => {
  loadStations()
  document.addEventListener('keydown', closeFavorites)
  window.addEventListener('online', onOnline)
  document.addEventListener('visibilitychange', onVisibilityChange)
})
onBeforeUnmount(() => {
  manualClose = true
  clearReconnect()
  document.removeEventListener('keydown', closeFavorites)
  window.removeEventListener('online', onOnline)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  if (socket) {
    socket.onclose = null
    try {
      socket.close()
    } catch (e) {}
  }
  document.title = 'Midair.io'
  applyNowPlayingMeta()
})
</script>

<style scoped>
.connection-note { padding: 10px 12px; border: 1px solid var(--line-strong); color: var(--text-dim); font-size: 11px; line-height: 1.8; margin-bottom: 8px; }
.connection-note button { background: none; border: 0; color: var(--text); font-size: inherit; text-decoration: underline; }

.station-view {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.station-view__grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 290px 1fr 330px;
  gap: 14px;
}
.station-view__grid > * {
  min-width: 0;
}

.station-view__tuner {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
}
.station-view__tuner :deep(.tuner) {
  flex: 1;
  min-height: 0;
}
.station-view__stream {
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.station-view__side {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  overflow-y: auto;
}
/* プレイヤーは縮めず、再生ログ側が残りの高さを埋める（ログが狭くならないように） */
.station-view__side > :deep(.player) {
  flex-shrink: 0;
}
.station-view :deep(.tuner) {
  min-height: 0;
  overflow-y: auto;
}

.station-view__tuner-toggle {
  display: none;
}
.station-view__hint {
  margin: 8px 0 0;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--text-dim);
}
.station-view__hint a {
  color: var(--green);
  text-decoration: underline;
}

.now {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  font-size: 13.5px;
  color: var(--hi);
}
.now__dot {
  width: 9px;
  height: 9px;
  background: var(--dim);
}
.now__dot.is-live {
  background: var(--hi);
  animation: blink 1.6s infinite;
}
.now__callsign {
  font-weight: 700;
  white-space: nowrap;
}
.now__bot {
  font-size: 10px;
  letter-spacing: 1px;
  color: var(--green);
  border: 1px solid var(--line-strong);
  padding: 2px 6px;
  white-space: nowrap;
}
.now__freq {
  margin-left: auto;
  color: var(--green);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.now__listeners {
  margin-left: 8px;
  font-size: 12px;
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.now__fav-songs-btn {
  margin-left: 8px;
  font-size: 11px;
  padding: 3px 8px;
  color: #ff6b8b;
  border-color: rgba(255, 107, 139, 0.4);
  white-space: nowrap;
}
.now__fav-songs-btn:hover {
  border-color: #ff6b8b;
  color: #ff6b8b;
}

.now__share {
  margin-left: 6px;
  padding: 3px 7px;
  font-size: 12px;
}
.now__fav {
  margin-left: 6px;
  padding: 3px 7px;
}

/* モバイル用ミニプレイヤーバー（画面上部にコンパクト常駐） */
.station-view__mini-player {
  display: none;
}

/* スレッドバー（2chライク） */
.thread-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 12px;
  margin: 6px 0 8px;
  background: var(--panel-deep);
  border: 1px solid var(--line-strong);
  font-size: 12px;
  flex-wrap: wrap;
}
.thread-bar__no {
  color: #000;
  background: var(--green);
  font-weight: 700;
  padding: 2px 8px;
  letter-spacing: 1px;
}
.thread-bar__title {
  color: var(--text);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.thread-bar__count {
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
}
.thread-bar__archive {
  color: var(--green);
  text-decoration: none;
  border: 1px solid var(--line-strong);
  padding: 2px 8px;
}
.thread-bar__archive:hover {
  background: var(--green);
  color: #000;
}
.thread-bar__djset {
  margin-left: 6px;
  background: none;
  font-family: inherit;
  font-size: 11px;
  letter-spacing: 0.02em;
  color: var(--green);
  cursor: pointer;
  text-decoration: none;
  border: 1px solid var(--line-strong);
  padding: 2px 8px;
}
.thread-bar__djset:hover {
  background: var(--green);
  color: #000;
}

/* お気に入り楽曲モーダル */
.fav-modal {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 120;
  background: rgba(0, 0, 0, 0.75);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  backdrop-filter: blur(2px);
}
.fav-modal__panel {
  display: flex;
  flex-direction: column;
  width: min(500px, 100%);
  max-height: 80vh;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  border-top: 3px solid #ff6b8b;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8);
}
.fav-modal__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid var(--line-strong);
  font-size: 13px;
  font-weight: 700;
  color: #ff6b8b;
}
.fav-modal__close {
  background: none;
  border: none;
  color: var(--text-dim);
  cursor: pointer;
  font-size: 14px;
}
.fav-modal__close:hover {
  color: var(--text);
}
.fav-modal__body {
  padding: 12px;
  overflow-y: auto;
}
.fav-modal__empty {
  color: var(--text-dim);
  font-size: 12.5px;
  text-align: center;
  line-height: 1.7;
  padding: 24px 0;
}
.fav-modal__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.fav-modal__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 10px;
  background: var(--panel-deep);
  border: 1px solid var(--line);
}
.fav-modal__item-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}
.fav-modal__title {
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.fav-modal__title:hover {
  color: var(--green);
  text-decoration: underline;
}
.fav-modal__author {
  font-size: 11px;
  color: var(--text-dim);
}
.fav-modal__item-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.btn--sm {
  font-size: 11px;
  padding: 4px 8px;
}

@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.25;
  }
}

@media (max-width: 1080px) {
  .station-view {
    height: auto;
  }
  .station-view__grid {
    grid-template-columns: 1fr;
    gap: 10px;
  }
  .station-view__stream {
    height: calc(100vh - var(--nav-height) - 58px);
    height: calc(100dvh - var(--nav-height) - 58px);
    min-height: 500px;
    max-height: 1200px;
  }
  .station-view__side {
    overflow: visible;
  }
  .station-view :deep(.tuner) {
    overflow: visible;
  }

  /* モバイル専用ミニプレイヤーバー */
  .station-view__mini-player {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 6px 10px;
    margin: 4px 0;
    background: var(--panel-deep);
    border: 1px solid var(--line-strong);
    border-left: 3px solid var(--green);
  }
  .mini-player__left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    flex: 1;
  }
  .mini-player__icon {
    color: var(--green);
    font-size: 12px;
  }
  .mini-player__title {
    font-size: 12px;
    font-weight: 700;
    color: var(--text);
  }
  .mini-player__right {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-shrink: 0;
  }
  .mini-player__fav-btn {
    font-family: inherit;
    font-size: 11px;
    font-weight: 700;
    color: #ff6b8b;
    background: rgba(255, 107, 139, 0.12);
    border: 1px solid rgba(255, 107, 139, 0.5);
    padding: 3px 8px;
    border-radius: 999px;
    cursor: pointer;
  }
  .mini-player__fav-btn:active {
    transform: scale(0.92);
  }
  .mini-player__scroll-btn {
    font-family: inherit;
    font-size: 12px;
    background: var(--panel);
    border: 1px solid var(--line-strong);
    padding: 3px 7px;
    cursor: pointer;
  }

  .station-view__tuner-toggle {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    padding: 10px 12px;
    background: var(--panel);
    border: 1px solid var(--line-strong);
    color: var(--green);
    font-family: inherit;
    font-size: 13px;
    letter-spacing: 0.04em;
    cursor: pointer;
  }
  .station-view__tuner-freq {
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .station-view__tuner.is-collapsed :deep(.tuner) {
    display: none;
  }
  .station-view__tuner.is-collapsed .station-view__hint {
    display: none;
  }
}

@media (max-width: 560px) {
  .station-view__grid {
    gap: 8px;
  }
  .station-view__stream {
    height: calc(100vh - 108px);
    height: calc(100dvh - 108px);
    min-height: 460px;
  }
  .now {
    flex-wrap: wrap;
    font-size: 12px;
    gap: 6px;
    padding: 6px 10px;
    margin-bottom: 4px;
  }
  .now__freq {
    margin-left: auto;
  }
  .thread-bar {
    padding: 5px 9px;
    margin: 4px 0 6px;
    font-size: 11px;
    gap: 6px;
  }
}
/* Match the compact, softly rounded panels used by the station directory. */
.station-view { --station-radius: 5px; }
.station-view__grid { gap: 18px; }
.station-view__side { gap: 18px; }
.station-view :deep(.tuner),
.station-view :deep(.player),
.station-view :deep(.playlog),
.station-view :deep(.chat),
.station-view :deep(.input),
.station-view .now,
.station-view .thread-bar,
.station-view .connection-note { border: 1px solid var(--line); border-radius: var(--station-radius); }
.station-view :deep(.tuner) { padding: 16px; gap: 14px; }
.station-view :deep(.tuner__meter) { border-radius: 4px; border-color: var(--line); padding: 14px 10px; }
.station-view :deep(.tuner__display) { font-size: 38px; font-weight: 600; line-height: 1.25; }
.station-view :deep(.tuner__program-name) { font-size: 15px; }
.station-view :deep(.tuner__program-desc) { line-height: 1.8; }
.station-view :deep(.tuner__step),
.station-view :deep(.preset),
.station-view :deep(.playlog__action-btn),
.station-view :deep(.playlog__toggle),
.station-view .thread-bar__archive { border-radius: 3px; }
.station-view :deep(.preset) { min-height: 36px; }
.station-view .now { padding: 12px 14px; gap: 10px; }
.station-view .now__callsign { font-size: 14px; line-height: 1.6; }
.station-view .now__freq { font-size: 12px; color: var(--text-dim); }
.station-view .now .btn { min-height: 32px; margin-left: 0; padding: 6px 9px; }
.station-view .now__fav-songs-btn { color: var(--text); border-color: var(--line-strong); }
.station-view .now__share, .station-view .now__fav { min-width: 32px; }
.station-view .thread-bar { padding: 9px 12px; margin: 10px 0; background: var(--panel-deep); font-size: 11px; }
.station-view .thread-bar__no { border-radius: 3px; padding: 4px 7px; }
.station-view :deep(.chat__log) { padding: 16px; gap: 16px; scrollbar-gutter: stable; }
.station-view :deep(.msg) { padding: 4px 0 4px 12px; border-left: 2px solid var(--line); }
.station-view :deep(.msg__author) { font-size: 11px; font-weight: 600; }
.station-view :deep(.msg__time) { color: var(--text-dim); font-size: 10px; }
.station-view :deep(.msg__content) { font-size: 13px; line-height: 1.85; margin-top: 6px; }
.station-view :deep(.msg--dj) { padding: 12px 14px; background: #1b1b1b; background-image: none; border-left-color: #888; border-radius: 0 4px 4px 0; }
.station-view :deep(.msg--system) { opacity: 1; border-left: 0; padding: 2px 0; }
.station-view :deep(.msg--system .msg__content) { font-size: 11px; color: var(--faint); }
.station-view :deep(.input) { background: var(--panel); padding: 12px; margin-top: 10px; gap: 10px; }
.station-view :deep(.input__field) { border-radius: 4px; border-color: var(--line); min-height: 40px; font-size: 12px; }
.station-view :deep(.input__field:focus) { border-color: var(--text-dim); }
.station-view :deep(.input__hint) { font-size: 10px; line-height: 1.7; }
.station-view :deep(.input__hint--sub) { border-left: 0; padding-left: 0; }
.station-view :deep(.player) { padding: 16px; gap: 12px; }
.station-view :deep(.player__head) { flex-wrap: wrap; row-gap: 8px; }
.station-view :deep(.player__box), .station-view :deep(.player__track-info) { border-color: var(--line); border-radius: 4px; }
.station-view :deep(.player__tag) { font-size: 9px; letter-spacing: 1.5px; }
.station-view :deep(.player__static-note) { color: var(--text-dim); line-height: 1.8; }
.station-view :deep(.playlog) { flex: 1; min-height: 240px; overflow: hidden; }
.station-view :deep(.playlog__head) { padding: 10px 12px; border-color: var(--line); gap: 8px; flex-wrap: wrap; }
.station-view :deep(.playlog__tabs) { flex-wrap: wrap; }
.station-view :deep(.playlog__tab) { font-size: 12px; padding: 8px 6px; }
.station-view :deep(.playlog__toggle) { font-size: 11px; padding: 4px 10px; }
.station-view :deep(.playlog__body) { flex: 1; min-height: 0; max-height: none; }
.station-view :deep(.playlog__item) { padding: 12px; gap: 10px; }
.station-view :deep(.playlog__item-main) { gap: 5px; }
.station-view :deep(.playlog__track-title) { font-size: 13px; line-height: 1.6; }
.station-view :deep(.playlog__time) { font-size: 11px; color: var(--faint); }
.station-view :deep(.playlog__empty) { padding: 24px 12px; font-size: 12.5px; }
.station-view .fav-modal__panel { border-radius: var(--station-radius); overflow: hidden; }
@media (min-width: 1081px) {
  .station-view .station-view__grid { grid-template-columns: minmax(220px, .72fr) minmax(360px, 1.8fr) minmax(280px, .9fr); }
}
@media (max-width: 1080px) {
  .station-view__grid, .station-view__side { gap: 14px; }
  .station-view :deep(.tuner) { padding: 14px; }
  .station-view .station-view__tuner-toggle { border-radius: var(--station-radius); padding: 12px; }
}
@media (max-width: 600px) {
  .station-view .now { padding: 10px 12px; gap: 8px; }
  .station-view .now__callsign { font-size: 13px; }
  .station-view :deep(.chat__log) { padding: 12px; gap: 14px; }
  .station-view :deep(.msg__content) { font-size: 12px; line-height: 1.8; }
  .station-view :deep(.msg--dj) { padding: 10px 12px; }
  .station-view :deep(.input) { padding: 10px; }
  .station-view :deep(.input__row) { flex-wrap: wrap; }
  .station-view :deep(.input__yt-wrap) { flex-basis: 100%; }
  .station-view :deep(.input__btn-req), .station-view :deep(.input__btn-dj) { flex: 1; }
}
@media (max-width: 1080px) {
  .station-view { flex: 0 0 auto; height: auto; }
  .station-view .station-view__grid { flex: 0 0 auto; grid-auto-rows: auto; align-content: start; }
  .station-view__tuner { min-height: min-content; }
  .station-view__tuner-toggle { flex-shrink: 0; }
  .station-view__side > :deep(.playlog) { flex: 0 0 auto; min-height: 0; }
  .station-view :deep(.playlog__body) { max-height: 420px; }
}
/* Give conversation its own height; optional tools must never squeeze it. */
@media (max-width: 1080px) {
  /* 画面内にチャット入力欄まで収め、送信のたびにスクロールする負担をなくす */
  .station-view .station-view__stream {
    height: calc(100vh - var(--nav-height) - 80px);
    height: calc(100dvh - var(--nav-height) - 80px);
    min-height: 480px;
    max-height: none;
    display: flex;
    flex-direction: column;
  }
  .station-view :deep(.chat) { flex: 1 1 auto; height: auto; min-height: 220px; }
  .station-view :deep(.input) { flex: 0 0 auto; gap: 4px; padding-bottom: calc(10px + env(safe-area-inset-bottom)); }
  .station-view .thread-bar__title { display: none; }
}
@media (max-width: 600px) {
  .station-view .now { display: grid; grid-template-columns: minmax(0, 1fr) auto auto auto; gap: 6px 8px; }
  .station-view .now__dot { display: none; }
  .station-view .now__callsign { grid-column: 1 / 4; grid-row: 1; }
  .station-view .now__freq { grid-column: 4; grid-row: 1; }
  .station-view .now__listeners { grid-column: 1; grid-row: 2; margin: 0; }
  .station-view .now__fav-songs-btn { grid-column: 2; grid-row: 2; }
  .station-view .now__share { grid-column: 3; grid-row: 2; }
  .station-view .now__fav { grid-column: 4; grid-row: 2; }
  .station-view .now__bot { grid-column: 1 / -1; grid-row: 3; justify-self: start; }
  .station-view .thread-bar { margin: 8px 0; padding: 7px 10px; }
  .station-view :deep(.input__field) { font-size: 16px; } /* Prevent iOS focus zoom. */
}
@media (min-width: 1281px) {
  .station-view .station-view__grid { grid-template-columns: minmax(220px, .65fr) minmax(360px, 1.55fr) minmax(400px, 1.2fr); }
}
</style>
