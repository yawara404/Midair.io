<template>
  <div class="player">
    <div class="player__head">
      <div class="player__tag-wrap">
        <span class="player__tag">NOW PLAYING</span>
        <span class="player__sync" :class="{ 'is-on': !isStatic }">SYNCED</span>
      </div>
      <MarqueeText class="player__program" :text="channelName || '—'" />
    </div>

    <!-- 楽曲タイトルとアーティスト（Kiite Cafe スタイル） -->
    <div v-if="!isStatic && (trackTitle || videoId)" class="player__track-info">
      <div class="player__track-main">
        <span class="player__track-icon">♪</span>
        <MarqueeText
          class="player__track-title"
          :text="trackTitle || '読み込み中…'"
          :title="trackTitle || ''"
        />
      </div>
      <div v-if="trackAuthor" class="player__track-author">
        {{ trackAuthor }}
      </div>
    </div>

    <div class="player__box">
      <div ref="playerEl" class="player__frame" :class="{ 'is-off': isStatic }"></div>

      <!-- パーティクル演出（イチ推し連打でハートや音符が舞い上がる） -->
      <div class="player__particles" aria-hidden="true">
        <span
          v-for="p in particles"
          :key="p.id"
          class="player__particle"
          :style="{
            left: `${p.x}%`,
            bottom: `${p.y}%`,
            color: p.color,
            fontSize: `${p.size}px`,
            transform: `scale(${p.scale}) rotate(${p.rot}deg)`,
            animationDuration: `${p.dur}ms`,
          }"
        >
          {{ p.char }}
        </span>
      </div>

      <!-- 自動再生ブロック時（無音）の大きなワンタップ再生案内 -->
      <div
        v-if="videoId && !isStatic && (!playing || isMuted)"
        class="player__unmute-overlay"
        @click="resumeWithSound"
      >
        <button class="player__unmute-banner" type="button">
          <span class="player__unmute-icon">🔊</span>
          <span class="player__unmute-text">タップして音を出す</span>
        </button>
      </div>

      <!-- 再生できる曲が無いとき（停波 / 曲なし）は砂嵐にする -->
      <div v-if="isStatic" class="player__static">
        <div class="player__noise"></div>
        <div class="player__scan"></div>
        <span class="player__static-label">{{ staticLabel }}</span>
        <span v-if="staticNote" class="player__static-note">{{ staticNote }}</span>
      </div>
    </div>

    <!-- プログレスバー（進行状況ゲージ） -->
    <div v-if="!isStatic && videoId" class="player__progress">
      <div class="player__progress-bar">
        <div
          class="player__progress-fill"
          :style="{ width: `${progressPercent}%` }"
        ></div>
      </div>
      <div class="player__time-row">
        <span class="player__elapsed">{{ timeDisplay }}</span>
        <span class="player__duration">{{ durationDisplay }}</span>
      </div>
    </div>

    <!-- コントロールバー: 音量スライダー / ミュート / イチ推し / 共有 -->
    <div class="player__controls">
      <!-- 音量コントロール -->
      <div class="player__volume" @wheel.prevent="onWheelVolume">
        <button
          class="player__vol-btn"
          type="button"
          :title="isMuted ? 'ミュート解除 (クリックで解除)' : `ミュート切替 (現在: ${volume}%)`"
          :aria-label="isMuted ? 'ミュート解除' : 'ミュート'"
          @click="toggleMute"
        >
          {{ volIcon }}
        </button>
        <input
          class="player__vol-slider"
          type="range"
          min="0"
          max="100"
          step="1"
          :value="isMuted ? 0 : volume"
          title="音量調節（ホイールでも調節可能）"
          aria-label="音量調節"
          @input="onVolumeInput"
        />
        <span class="player__vol-val">{{ isMuted ? '0%' : `${volume}%` }}</span>
      </div>

      <!-- アクション群: イチ推しボタン & 共有 & YouTube -->
      <div class="player__actions">
        <!-- イチ推し！ボタン（Kiite Cafe のコア機能） -->
        <button
          v-if="videoId && !isStatic"
          class="player__fav-btn"
          :class="{ 'is-faved': isFavSong, 'is-active': favActive }"
          type="button"
          title="イチ推し！共感リアクションを送る（連打OK）"
          @click="onPushFav"
        >
          <span class="player__fav-icon">{{ isFavSong ? '♥' : '♡' }}</span>
          <span class="player__fav-label">イチ推し！</span>
          <span v-if="favCount > 0" class="player__fav-count">×{{ favCount }}</span>
        </button>

        <!-- YouTube で開く -->
        <a
          v-if="videoId"
          class="btn btn--ghost player__action-btn"
          :href="`https://youtu.be/${videoId}`"
          target="_blank"
          rel="noopener"
          title="YouTube で開く"
        >
          ▶ YouTube
        </a>

        <!-- 𝕏 でシェア -->
        <button
          v-if="videoId && !isStatic"
          class="btn btn--ghost player__action-btn"
          type="button"
          title="この曲をシェア"
          @click="shareOnX"
        >
          𝕏
        </button>

        <!-- 曲名コピー -->
        <button
          v-if="videoId"
          class="btn btn--ghost player__action-btn"
          type="button"
          :title="copied ? 'コピーしました！' : '曲名とURLをコピー'"
          @click="copyTrackInfo"
        >
          {{ copied ? '✓' : '📋' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import MarqueeText from './MarqueeText.vue'
import { useSongFavoritesStore } from '../stores/songFavorites'
import { toastOk, toastInfo } from '../toast'

const props = defineProps({
  videoId: { type: String, default: null },
  startedAt: { type: String, default: null },
  channelName: { type: String, default: '' },
  status: { type: String, default: '' },
})
const emit = defineEmits(['player-error', 'ended', 'track-info', 'fav'])

const songFavStore = useSongFavoritesStore()

// 砂嵐判定
const isStatic = computed(() => props.status === 'off_air' || !props.videoId)
const staticLabel = computed(() =>
  props.status === 'off_air' ? 'OFF AIR — 砂嵐' : 'NO MUSIC — 砂嵐'
)
const staticNote = computed(() =>
  !props.videoId && props.status !== 'off_air' ? '次の曲を待っています。「抽選」から参加できます。' : ''
)

const playerEl = ref(null)
const error = ref(false)
const playing = ref(false)
let player = null
let ytReady = false
let timer = null

// 音量設定（localStorageに保存・初期値 80）
const savedVol = parseInt(localStorage.getItem('midair_volume') || '80', 10)
const volume = ref(isNaN(savedVol) ? 80 : Math.max(0, Math.min(100, savedVol)))
const isMuted = ref(localStorage.getItem('midair_muted') === 'true')

// 曲メタ情報
const trackTitle = ref('')
const trackAuthor = ref('')
const durationSec = ref(0)
const currentSec = ref(0)

// イチ推し
const favCount = ref(0)
const favActive = ref(false)
const particles = ref([])
let nextParticleId = 0
const copied = ref(false)

const isFavSong = computed(() => songFavStore.isFavorite(props.videoId))

const volIcon = computed(() => {
  if (isMuted.value || volume.value === 0) return '🔇'
  if (volume.value < 35) return '🔈'
  if (volume.value < 75) return '🔉'
  return '🔊'
})

const progressPercent = computed(() => {
  if (!durationSec.value || durationSec.value <= 0) return 0
  const pct = (currentSec.value / durationSec.value) * 100
  return Math.min(100, Math.max(0, pct))
})

function formatSeconds(s) {
  if (isNaN(s) || s == null || s < 0) return '00:00'
  const total = Math.floor(s)
  const m = Math.floor(total / 60)
  const sec = total % 60
  return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
}

const timeDisplay = computed(() => formatSeconds(currentSec.value))
const durationDisplay = computed(() =>
  durationSec.value > 0 ? formatSeconds(durationSec.value) : '--:--'
)

function loadApi() {
  if (window.YT && window.YT.Player) {
    ytReady = true
    createPlayer()
    return
  }
  if (window.__ytLoading) return
  window.__ytLoading = true
  const tag = document.createElement('script')
  tag.src = 'https://www.youtube.com/iframe_api'
  document.head.appendChild(tag)
  window.onYouTubeIframeAPIReady = () => {
    ytReady = true
    window.__ytLoading = false
    createPlayer()
  }
}

function applyVolume() {
  if (!player) return
  try {
    if (isMuted.value) {
      player.mute()
    } else {
      player.unMute()
      player.setVolume(volume.value)
    }
  } catch (e) {}
}

function createPlayer() {
  if (!ytReady || !playerEl.value) return
  const opts = {
    width: '100%',
    height: '100%',
    playerVars: {
      autoplay: 1,
      mute: isMuted.value ? 1 : 0,
      controls: 1,
      rel: 0,
      playsinline: 1,
      origin: window.location.origin,
    },
    events: {
      onReady: () => {
        applyVolume()
        syncVideo()
      },
      onStateChange: (e) => {
        playing.value = e.data === 1 // 1 = PLAYING
        if (e.data === 1) {
          fetchTrackMetadata()
        }
        // 0 = ENDED: 曲が終わったら呼び出し側で次曲へ
        if (e.data === 0) emit('ended', { videoId: props.videoId })
      },
      onError: (e) => {
        error.value = true
        emit('player-error', { videoId: props.videoId, code: e && e.data })
      },
    },
  }
  if (props.videoId) opts.videoId = props.videoId
  player = new window.YT.Player(playerEl.value, opts)
}

function fetchTrackMetadata(retryCount = 0) {
  if (!player || isStatic.value) return
  try {
    let gotTitle = false
    if (player.getVideoData) {
      const data = player.getVideoData()
      if (data && data.title) {
        gotTitle = true
        trackTitle.value = data.title
        trackAuthor.value = data.author || ''
        emit('track-info', {
          videoId: props.videoId,
          title: data.title,
          author: data.author,
          duration: durationSec.value,
        })
      }
    }
    if (player.getDuration) {
      const dur = player.getDuration()
      if (dur > 0) durationSec.value = dur
    }
    // タイトルがまだ取れていない場合は数回リトライ
    if (!gotTitle && retryCount < 4) {
      setTimeout(() => fetchTrackMetadata(retryCount + 1), (retryCount + 1) * 800)
    }
  } catch (e) {}
}

function onWheelVolume(e) {
  const delta = e.deltaY < 0 ? 5 : -5
  const nextVal = Math.max(0, Math.min(100, volume.value + delta))
  volume.value = nextVal
  localStorage.setItem('midair_volume', String(nextVal))
  if (isMuted.value && nextVal > 0) {
    isMuted.value = false
    localStorage.setItem('midair_muted', 'false')
  }
  applyVolume()
}

function toggleMute() {
  isMuted.value = !isMuted.value
  localStorage.setItem('midair_muted', String(isMuted.value))
  applyVolume()
  if (!isMuted.value && volume.value === 0) {
    volume.value = 50
    localStorage.setItem('midair_volume', '50')
    applyVolume()
  }
}

function onVolumeInput(e) {
  const val = parseInt(e.target.value, 10)
  volume.value = isNaN(val) ? 80 : Math.max(0, Math.min(100, val))
  localStorage.setItem('midair_volume', String(volume.value))
  if (isMuted.value && volume.value > 0) {
    isMuted.value = false
    localStorage.setItem('midair_muted', 'false')
  }
  applyVolume()
}

// 音を出して再生する（自動再生がブロックされた場合の再開も兼ねる）
function resumeWithSound() {
  if (!player || isStatic.value) return
  isMuted.value = false
  localStorage.setItem('midair_muted', 'false')
  if (volume.value <= 0) {
    volume.value = 80
    localStorage.setItem('midair_volume', '80')
  }
  applyVolume()
  try {
    player.playVideo()
  } catch (e) {}
}

function onFirstGesture() {
  if (player && props.videoId && !playing.value && !isStatic.value) {
    resumeWithSound()
  }
}

function offsetSeconds() {
  if (!props.startedAt) return 0
  const t = new Date(props.startedAt).getTime()
  if (isNaN(t)) return 0
  return Math.max(0, (Date.now() - t) / 1000)
}

function syncVideo() {
  if (!player || !props.videoId || isStatic.value) return
  applyVolume()
  const data = player.getVideoData ? player.getVideoData() : null
  if (data && data.video_id === props.videoId) {
    player.seekTo(offsetSeconds(), true)
  } else {
    player.loadVideoById({
      videoId: props.videoId,
      startSeconds: Math.floor(offsetSeconds()),
    })
  }
  setTimeout(fetchTrackMetadata, 800)
}

function updateElapsed() {
  if (isStatic.value || !props.videoId) {
    currentSec.value = 0
    return
  }
  if (player && player.getCurrentTime) {
    try {
      const cur = player.getCurrentTime()
      if (cur != null && !isNaN(cur)) {
        currentSec.value = cur
      } else {
        currentSec.value = offsetSeconds()
      }
      if (player.getDuration && (!durationSec.value || durationSec.value <= 0)) {
        const d = player.getDuration()
        if (d > 0) durationSec.value = d
      }
      if (!trackTitle.value && player.getVideoData) {
        fetchTrackMetadata()
      }
      return
    } catch (e) {}
  }
  currentSec.value = offsetSeconds()
}

function startTimer() {
  stopTimer()
  updateElapsed()
  timer = setInterval(updateElapsed, 500)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

function stopPlayback() {
  stopTimer()
  currentSec.value = 0
  durationSec.value = 0
  trackTitle.value = ''
  trackAuthor.value = ''
  playing.value = false
  if (!player) return
  try {
    player.stopVideo()
  } catch (e) {}
  try {
    player.mute()
  } catch (e) {}
}

// Kiite Cafe 風「イチ推し！」パーティクル & アクション
function onPushFav(e) {
  if (!props.videoId) return
  favCount.value += 1
  favActive.value = true
  setTimeout(() => {
    favActive.value = false
  }, 180)

  // お気に入り楽曲リストに保存
  songFavStore.addSong({
    videoId: props.videoId,
    title: trackTitle.value || props.videoId,
    author: trackAuthor.value || '',
  })

  // 親へイベント通知（チャットへのリアクションなどに連動可能）
  emit('fav', {
    videoId: props.videoId,
    title: trackTitle.value,
    count: favCount.value,
  })

  // パーティクル生成（5〜8個のハート・音符・星を散らす）
  const chars = ['♥', '💖', '🎵', '✨', '🌟', '推し!', '8888']
  const colors = ['#ffffff', '#ff6b8b', '#ffd166', '#06d6a0', '#118ab2', '#e8e8e8']
  const count = 5 + Math.floor(Math.random() * 4)

  // 連打でDOM・アニメーションが増えすぎないよう上限を設ける。
  // 「視差効果を減らす」設定のときはパーティクルを出さない。
  const reduceMotion = typeof window !== 'undefined' && window.matchMedia
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (!reduceMotion && particles.value.length < 40) {
    for (let i = 0; i < count; i++) {
      const id = nextParticleId++
      const p = {
        id,
        char: chars[Math.floor(Math.random() * chars.length)],
        color: colors[Math.floor(Math.random() * colors.length)],
        x: 30 + Math.random() * 40, // 30% 〜 70% の位置から出現
        y: 10 + Math.random() * 20,
        size: 14 + Math.random() * 12,
        scale: 0.8 + Math.random() * 0.5,
        rot: (Math.random() - 0.5) * 40,
        dur: 1000 + Math.random() * 600,
      }
      particles.value.push(p)
      setTimeout(() => {
        particles.value = particles.value.filter((item) => item.id !== id)
      }, p.dur + 50)
    }
  }
}

// 𝕏 でシェア（Kiite Cafe の「なうぷれ」を参考にした3行形式）
//   1行目: #Midair #NowPlaying
//   2行目: ♪ 曲名 / アーティスト
//   3行目: Midair_io [局名] で聴いています <YouTube URL>
//   - 「Midair.io」はURLとして自動リンクされYouTubeのカードを邪魔するため、
//     ピリオドをアンダーバーにした「Midair_io」と表記する
//   - サイトのURLは載せず、最後のリンクを YouTube の動画URLにすると、
//     X は最後のリンクのカードを出すため YouTube の「なうぷれプレビュー」が表示される
function shareOnX() {
  if (!props.videoId) return
  const title = trackTitle.value ? `♪ ${trackTitle.value}` : '♪ オンエア曲'
  const author = trackAuthor.value ? ` / ${trackAuthor.value}` : ''
  const ch = props.channelName ? ` [${props.channelName}]` : ''
  const videoUrl = `https://youtu.be/${props.videoId}`
  const text = [
    '#Midair #NowPlaying',
    `${title}${author}`,
    `Midair_io${ch} で聴いています ${videoUrl}`,
  ].join('\n')
  const xUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}`
  window.open(xUrl, '_blank', 'noopener,noreferrer')
}

// 曲名とURLのコピー
async function copyTrackInfo() {
  if (!props.videoId) return
  const title = trackTitle.value || 'YouTube'
  const text = `${title} https://youtu.be/${props.videoId}`
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text)
      copied.value = true
      toastOk('曲名とYouTube URLをコピーしました')
      setTimeout(() => {
        copied.value = false
      }, 2000)
      return
    }
    throw new Error('clipboard unavailable')
  } catch (e) {
    toastInfo(text)
  }
}

watch(
  () => [props.videoId, props.status],
  ([newVid]) => {
    error.value = false
    favCount.value = 0
    trackTitle.value = ''
    trackAuthor.value = ''
    if (newVid && !isStatic.value) {
      if (!ytReady) loadApi()
      else syncVideo()
      startTimer()
    } else {
      stopPlayback()
    }
  }
)

onMounted(() => {
  if (props.videoId && !isStatic.value) loadApi()
  window.addEventListener('pointerdown', onFirstGesture)
  window.addEventListener('keydown', onFirstGesture)
})

onBeforeUnmount(() => {
  stopTimer()
  window.removeEventListener('pointerdown', onFirstGesture)
  window.removeEventListener('keydown', onFirstGesture)
  if (player) {
    try {
      player.destroy()
    } catch (e) {}
  }
})
</script>

<style scoped>
.player {
  background: var(--panel);
  border: 1px solid var(--line-strong);
  border-radius: 0;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  position: relative;
}

.player__head {
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: space-between;
}
.player__tag-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.player__tag {
  font-size: 10px;
  letter-spacing: 2px;
  color: var(--text-dim);
}
.player__sync {
  font-size: 9px;
  letter-spacing: 1px;
  color: var(--faint);
  border: 1px solid var(--line);
  padding: 1px 4px;
}
.player__sync.is-on {
  color: var(--green);
  border-color: var(--line-strong);
}
.player__program {
  font-size: 13px;
  color: var(--green);
  flex: 1;
  min-width: 0;
  text-align: right;
}

/* 楽曲タイトル & アーティスト表示（Kiite Cafe スタイル） */
.player__track-info {
  background: var(--panel-deep);
  border: 1px solid var(--line-strong);
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 3px;
  overflow: hidden;
}
.player__track-main {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.player__track-icon {
  color: var(--green);
  font-weight: 700;
  font-size: 13px;
  flex-shrink: 0;
}
.player__track-title {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--text);
  min-width: 0;
  flex: 1;
}
.player__track-author {
  font-size: 11px;
  color: var(--text-dim);
  padding-left: 18px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.player__box {
  position: relative;
  aspect-ratio: 16 / 9;
  background-color: #000;
  background-image: radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1px);
  background-size: 16px 16px;
  border: 1px solid var(--line-strong);
  overflow: hidden;
}

.player__frame {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
}
.player__frame.is-off {
  visibility: hidden;
}
.player__frame :deep(iframe) {
  width: 100%;
  height: 100%;
}

/* 自動再生ブロック時の大きなワンタップボタン */
.player__unmute-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 5;
  background: rgba(0, 0, 0, 0.65);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  backdrop-filter: blur(2px);
  transition: background 0.15s ease;
}
.player__unmute-overlay:hover {
  background: rgba(0, 0, 0, 0.75);
}
.player__unmute-banner {
  background: var(--green);
  color: #000;
  border: none;
  font-family: inherit;
  font-size: 14px;
  font-weight: 800;
  padding: 10px 18px;
  border-radius: 999px;
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.8), 0 0 16px rgba(255, 255, 255, 0.4);
  animation: pulse-grow 2s infinite ease-in-out;
}
@keyframes pulse-grow {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.05);
  }
}
.player__unmute-icon {
  font-size: 16px;
}

/* パーティクル */
.player__particles {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
  overflow: hidden;
  z-index: 10;
}
.player__particle {
  position: absolute;
  font-weight: 800;
  text-shadow: 0 0 8px rgba(0, 0, 0, 0.8);
  animation: particle-rise linear forwards;
  will-change: transform, opacity;
}
@keyframes particle-rise {
  0% {
    opacity: 0;
    transform: translate(0, 0) scale(0.6);
  }
  15% {
    opacity: 1;
    transform: translate(0, -10px) scale(1.2);
  }
  80% {
    opacity: 0.9;
  }
  100% {
    opacity: 0;
    transform: translate(calc((var(--rot, 0) * 1px)), -120px) scale(0.8);
  }
}

/* 砂嵐 */
.player__static {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: #050505;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.player__noise {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    radial-gradient(rgba(255, 255, 255, 0.06) 1px, transparent 1.5px),
    radial-gradient(rgba(255, 255, 255, 0.04) 1px, transparent 1.5px);
  background-size: 4px 4px, 7px 7px;
  animation: player-noise 0.4s steps(3) infinite;
}
.player__scan {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image: repeating-linear-gradient(
    0deg,
    rgba(0, 0, 0, 0.28) 0 2px,
    transparent 2px 4px
  );
}
.player__static-label {
  position: relative;
  color: var(--text-dim);
  font-size: 12px;
  letter-spacing: 2px;
}
.player__static-note {
  position: relative;
  padding: 0 14px;
  font-size: 11px;
  line-height: 1.6;
  color: var(--faint);
  text-align: center;
}
@keyframes player-noise {
  0% {
    background-position: 0 0, 3px 3px;
  }
  33% {
    background-position: 1px 2px, 5px 1px;
  }
  66% {
    background-position: 2px 1px, 4px 4px;
  }
  100% {
    background-position: 0 0, 3px 3px;
  }
}

/* プログレスバー */
.player__progress {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.player__progress-bar {
  height: 4px;
  background: var(--line);
  position: relative;
  overflow: hidden;
}
.player__progress-fill {
  height: 100%;
  background: var(--green);
  transition: width 0.25s linear;
}
.player__time-row {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
}
.player__elapsed {
  color: var(--green);
}

/* コントロールバー */
.player__controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

/* 音量 */
.player__volume {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 140px;
}
.player__vol-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 14px;
  padding: 2px 4px;
  color: var(--text);
  transition: transform 0.1s ease;
}
.player__vol-btn:hover {
  transform: scale(1.15);
}
.player__vol-slider {
  width: 74px;
  accent-color: var(--green);
  cursor: pointer;
}
.player__vol-val {
  font-size: 10px;
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
  width: 28px;
}

/* アクションボタン群 */
.player__actions {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  flex-wrap: wrap;
}

/* Kiite Cafe 風「イチ推し！」ボタン */
.player__fav-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 700;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--panel-deep);
  color: var(--text);
  cursor: pointer;
  transition: all 0.12s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  user-select: none;
}
.player__fav-btn:hover {
  border-color: #ff6b8b;
  color: #ff6b8b;
  transform: scale(1.04);
}
.player__fav-btn:active,
.player__fav-btn.is-active {
  transform: scale(0.92);
  background: rgba(255, 107, 139, 0.15);
  border-color: #ff6b8b;
  color: #ff6b8b;
}
.player__fav-btn.is-faved {
  border-color: #ff6b8b;
  color: #ff6b8b;
}
.player__fav-icon {
  font-size: 13px;
  color: #ff6b8b;
}
.player__fav-count {
  font-size: 11px;
  color: var(--green);
  background: rgba(255, 255, 255, 0.1);
  padding: 1px 5px;
  border-radius: 8px;
}

.player__action-btn {
  font-size: 11px;
  padding: 5px 8px;
  line-height: 1;
}

@media (max-width: 640px) {
  .player {
    padding: 10px 12px;
    gap: 8px;
  }
  .player__controls {
    gap: 8px;
  }
  .player__volume {
    min-width: 120px;
  }
  .player__vol-slider {
    width: 60px;
  }
  .player__fav-btn {
    padding: 5px 10px;
    font-size: 11.5px;
  }
}
</style>
