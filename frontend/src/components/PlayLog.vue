<template>
  <div class="playlog">
    <div class="playlog__head">
      <!-- タブ切り替え: 再生ログ / お気に入り楽曲 -->
      <div class="playlog__tabs">
        <button
          class="playlog__tab"
          :class="{ 'is-active': activeTab === 'log' }"
          type="button"
          @click="activeTab = 'log'"
        >
          📜 再生ログ ({{ tracks.length }})
        </button>
        <button
          class="playlog__tab"
          :class="{ 'is-active': activeTab === 'lottery' }"
          type="button"
          @click="activeTab = 'lottery'"
        >
          🎯 抽選候補 ({{ candidates.length }})
        </button>
        <button
          class="playlog__tab"
          :class="{ 'is-active': activeTab === 'fav' }"
          type="button"
          @click="activeTab = 'fav'"
        >
          ♡ 推し曲 ({{ songFavStore.favorites.length }})
        </button>
      </div>

      <button class="playlog__toggle" type="button" @click="open = !open">
        {{ open ? '閉じる ▲' : '開く ▼' }}
      </button>
    </div>

    <!-- リスト表示エリア（開いているとき） -->
    <div v-if="open" class="playlog__body">
      <!-- 1. 再生ログ一覧 -->
      <ul v-if="activeTab === 'log'" class="playlog__list">
        <li v-if="!tracks.length" class="playlog__empty">まだ再生ログがありません。</li>
        <li v-for="t in tracks" :key="t.id" class="playlog__item">
          <div class="playlog__item-main">
            <span class="playlog__time">{{ fmt(t.played_at) }}</span>
            <a
              class="playlog__track-title"
              :href="`https://youtu.be/${t.youtube_id}`"
              target="_blank"
              rel="noopener"
              :title="t.title || t.youtube_id"
            >
              ♪ {{ t.title || t.youtube_id }}
            </a>
          </div>
          <div class="playlog__item-actions">
            <!-- ワンクリックリクエスト -->
            <button
              class="playlog__action-btn playlog__action-btn--req"
              type="button"
              title="この曲を抽選候補に追加"
              @click="$emit('select-request', `https://youtu.be/${t.youtube_id}`)"
            >
              抽選
            </button>

            <!-- お気に入り楽曲トグル -->
            <button
              class="playlog__action-btn playlog__action-btn--fav"
              :class="{ 'is-faved': songFavStore.isFavorite(t.youtube_id) }"
              type="button"
              :title="songFavStore.isFavorite(t.youtube_id) ? 'お気に入りから外す' : 'お気に入りに追加'"
              @click="toggleFavTrack(t)"
            >
              {{ songFavStore.isFavorite(t.youtube_id) ? '♥' : '♡' }}
            </button>
          </div>
        </li>
      </ul>

      <!-- 2. 抽選候補一覧 -->
      <LotteryCandidates
        v-else-if="activeTab === 'lottery'"
        :candidates="candidates"
        :winner="winner"
        :error="lotteryError"
        @reload="emit('reload-lottery')"
      />

      <!-- 3. お気に入り楽曲一覧 -->
      <ul v-else class="playlog__list">
        <li v-if="!songFavStore.favorites.length" class="playlog__empty">
          お気に入りの楽曲がまだありません。<br />
          プレイヤーの「♡ イチ推し！」や曲横の「♡」で追加できます。
        </li>
        <li v-for="s in songFavStore.favorites" :key="s.videoId" class="playlog__item">
          <div class="playlog__item-main">
            <a
              class="playlog__track-title"
              :href="`https://youtu.be/${s.videoId}`"
              target="_blank"
              rel="noopener"
              :title="s.title || s.videoId"
            >
              ♪ {{ s.title || s.videoId }}
            </a>
            <span v-if="s.author" class="playlog__track-author">{{ s.author }}</span>
          </div>
          <div class="playlog__item-actions">
            <button
              class="playlog__action-btn playlog__action-btn--req"
              type="button"
              title="この曲を抽選候補に追加"
              @click="$emit('select-request', `https://youtu.be/${s.videoId}`)"
            >
              抽選
            </button>
            <button
              class="playlog__action-btn playlog__action-btn--del"
              type="button"
              title="お気に入りから削除"
              @click="songFavStore.removeSong(s.videoId)"
            >
              ✕
            </button>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { api } from '../api'
import { useSongFavoritesStore } from '../stores/songFavorites'
import LotteryCandidates from './LotteryCandidates.vue'

const props = defineProps({
  stationId: { type: [Number, String], default: null },
  latest: { type: Object, default: null },
  reloadKey: { type: Number, default: 0 },
  // 「抽選候補」タブに表示するデータ（親の StationView が WebSocket で更新）
  candidates: { type: Array, default: () => [] },
  winner: { type: Object, default: null },
  lotteryError: { type: Boolean, default: false },
})
const emit = defineEmits(['select-request', 'reload-lottery', 'tracks'])

const songFavStore = useSongFavoritesStore()

const tracks = ref([])
// デフォルトで開いておく（曲の履歴がすぐ見えてリクエストできる）
const open = ref(true)
const activeTab = ref('log') // 'log' | 'lottery' | 'fav'
const MAX_TRACKS = 40

// 抽選に参加できたときなど、候補タブをすぐ見せたいときに使う
function showLottery() {
  activeTab.value = 'lottery'
  open.value = true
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

async function load() {
  if (!props.stationId) {
    tracks.value = []
    return
  }
  try {
    const res = await api(`/stations/${props.stationId}/tracks?limit=${MAX_TRACKS}`)
    tracks.value = res.tracks || []
  } catch (e) {
    tracks.value = []
  }
}

function prepend(track) {
  if (!track || !track.youtube_id) return
  const id = track.id
  const rest = id ? tracks.value.filter((t) => t.id !== id) : tracks.value
  if (!id && rest[0] && rest[0].youtube_id === track.youtube_id) return
  tracks.value = [
    {
      id: id || `ws-${Date.now()}`,
      youtube_id: track.youtube_id,
      title: track.title,
      played_at: track.played_at || new Date().toISOString(),
    },
    ...rest,
  ].slice(0, MAX_TRACKS)
}

function toggleFavTrack(t) {
  songFavStore.toggleFavorite({
    videoId: t.youtube_id,
    title: t.title || t.youtube_id,
  })
}

watch(
  () => props.latest,
  (t) => {
    if (t) prepend(t)
  }
)
watch(() => props.reloadKey, load)
watch(() => props.stationId, load)
// 取得した再生ログを親（StationView）へ渡し、OGP/ページタイトルの二重取得をなくす
watch(tracks, (list) => emit('tracks', list), { immediate: true })
onMounted(load)

defineExpose({ showLottery })
</script>

<style scoped>
.playlog {
  background: var(--panel);
  border: 1px solid var(--line-strong);
  border-radius: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.playlog__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 10px;
  background: var(--panel-deep);
  border-bottom: 1px solid var(--line);
}

.playlog__tabs {
  display: flex;
  gap: 4px;
}
.playlog__tab {
  background: none;
  border: none;
  font-family: inherit;
  font-size: 11px;
  color: var(--text-dim);
  padding: 4px 8px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: all 0.12s ease;
}
.playlog__tab:hover {
  color: var(--text);
}
.playlog__tab.is-active {
  color: var(--green);
  font-weight: 700;
  border-bottom-color: var(--green);
}

.playlog__toggle {
  background: none;
  border: 1px solid var(--line-strong);
  color: var(--text-dim);
  font-size: 10px;
  padding: 2px 8px;
  cursor: pointer;
  border-radius: 0;
}
.playlog__toggle:hover {
  border-color: var(--green);
  color: var(--green);
}

.playlog__body {
  max-height: 260px;
  overflow-y: auto;
  overscroll-behavior: contain;
}

/* 「抽選候補」タブはプレイヤー下のパネル内に収める（カードの二重枠を外す） */
.playlog__body :deep(.lottery) {
  border: 0;
  background: transparent;
}
.playlog__body :deep(.lottery__list) {
  max-height: none;
}

.playlog__list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.playlog__item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
  transition: background 0.1s ease;
}
.playlog__item:last-child {
  border-bottom: none;
}
.playlog__item:hover {
  background: rgba(255, 255, 255, 0.02);
}

.playlog__item-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.playlog__time {
  color: var(--text-dim);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  font-size: 10px;
}

.playlog__track-title {
  color: var(--text);
  text-decoration: none;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: block;
}
.playlog__track-title:hover {
  color: var(--green);
  text-decoration: underline;
}

.playlog__track-author {
  font-size: 10.5px;
  color: var(--text-dim);
}

.playlog__item-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.playlog__action-btn {
  font-family: inherit;
  font-size: 11px;
  border: 1px solid var(--line-strong);
  background: var(--panel-deep);
  color: var(--text);
  padding: 3px 6px;
  cursor: pointer;
  border-radius: 0;
  transition: all 0.1s ease;
}
.playlog__action-btn:hover {
  border-color: var(--green);
  color: var(--green);
}

.playlog__action-btn--req {
  font-size: 10px;
  color: var(--green);
}
.playlog__action-btn--fav {
  color: var(--text-dim);
}
.playlog__action-btn--fav.is-faved {
  color: #ff6b8b;
  border-color: #ff6b8b;
}
.playlog__action-btn--del {
  color: var(--faint);
  font-size: 10px;
  padding: 3px 5px;
}
.playlog__action-btn--del:hover {
  color: #ff8080;
  border-color: #ff8080;
}

.playlog__empty {
  padding: 16px 12px;
  color: var(--text-dim);
  font-size: 12px;
  text-align: center;
  line-height: 1.6;
}
</style>
