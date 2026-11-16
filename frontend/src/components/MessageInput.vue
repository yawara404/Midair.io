<template>
  <div class="input">
    <!-- チャット入力欄 -->
    <form class="input__chat" @submit.prevent="submit">
      <input
        ref="chatField"
        aria-label="チャットメッセージ"
        v-model="text"
        class="input__field"
        type="text"
        :disabled="disabled"
        placeholder="ひとこと送信…（匿名 / Enterで送信）"
        maxlength="500"
      />
      <button class="btn btn--primary" type="submit" :disabled="disabled || !text.trim()">
        送信
      </button>
    </form>

    <button class="input__tools-toggle" type="button" :aria-expanded="toolsOpen" @click="toolsOpen = !toolsOpen">{{ toolsOpen ? 'リクエスト・DJを閉じる ▴' : '♪ 曲のリクエスト・DJ ▾' }}</button>
    <div class="input__extras" :class="{ 'is-open': toolsOpen }">
    <!-- リクエスト入力欄 -->
    <div class="input__row">
      <div class="input__yt-wrap">
        <input
          ref="ytField"
          aria-label="リクエストするYouTubeのURLまたは動画ID"
          v-model="youtube"
          class="input__field input__field--yt"
          type="text"
          :disabled="disabled"
          placeholder="YouTube URL / 動画ID を入力（Enterで送信）"
          @keydown.enter.prevent="request"
        />
        <button
          v-if="youtube"
          class="input__clear-btn"
          type="button"
          title="クリア"
          @click="youtube = ''"
        >
          ✕
        </button>
      </div>
      <button
        class="btn btn--amber input__btn-req"
        :disabled="disabled || !youtube.trim()"
        @click="request"
      >
        ♪ リクエスト
      </button>
      <button class="btn btn--ghost input__btn-dj" :disabled="disabled" @click="callDj">
        DJを呼ぶ
      </button>
    </div>

    <!-- 検出された動画IDのプレビュー（親切・安心UI） -->
    <div v-if="parsedVideoId" class="input__yt-preview">
      <span class="input__yt-tag">✓ 検出</span>
      <span class="input__yt-id">{{ parsedVideoId }}</span>
      <span class="input__yt-desc">としてリクエストします</span>
    </div>

    <p class="input__hint">
      DJは「DJさん」「hey DJ」と呼びかけたときだけ返事します（大文字小文字は問いません）。
      呼ぶとしばらく（既定10分）DJが滞在して独り口も話し、呼ばれなければ自動退出します。
    </p>
    <p v-if="!broadcaster" class="input__hint input__hint--sub">
      リクエストは掲示板への投稿になります（曲の切り替えは開局者・管理者のみ）
    </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'

const props = defineProps({
  disabled: { type: Boolean, default: false },
  broadcaster: { type: Boolean, default: false },
})
const emit = defineEmits(['send', 'request-youtube', 'call-dj'])

const toolsOpen = ref(false)
const text = ref('')
const youtube = ref('')
const chatField = ref(null)
const ytField = ref(null)

// YouTube URL から動画IDを抽出するユーティリティ（前後の文章や余分なパラメータを除去）
function extractYouTubeId(url) {
  if (!url) return null
  const trimmed = url.trim()
  if (/^[a-zA-Z0-9_-]{11}$/.test(trimmed)) {
    return trimmed
  }
  const match = trimmed.match(
    /(?:youtu\.be\/|youtube\.com\/(?:embed\/|v\/|watch\?[^\s]*v=|shorts\/|live\/))([a-zA-Z0-9_-]{11})/
  )
  return match ? match[1] : null
}

const parsedVideoId = computed(() => extractYouTubeId(youtube.value))

function submit() {
  const t = text.value.trim()
  if (!t) return
  emit('send', t)
  text.value = ''
}

function request() {
  const v = youtube.value.trim()
  if (!v) return
  const extracted = extractYouTubeId(v)
  // 動画IDが抽出できればそれを送信、できなければそのまま送信（バックエンドのバリデーションに委ねる）
  emit('request-youtube', extracted || v)
  youtube.value = ''
}

function callDj() {
  emit('call-dj', text.value)
}

// 外部からリクエスト曲を代入してフォーカスする（PlayLogやお気に入りから利用）
function setRequestUrl(url, autoSubmit = false) {
  youtube.value = url
  toolsOpen.value = true
  if (autoSubmit) {
    request()
  } else {
    nextTick(() => ytField.value?.focus())
  }
}

defineExpose({
  setRequestUrl,
})
</script>

<style scoped>
.input {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}

.input__chat {
  display: flex;
  gap: 8px;
}

.input__row {
  display: flex;
  gap: 8px;
}

.input__yt-wrap {
  position: relative;
  flex: 1;
  display: flex;
  min-width: 0;
}

.input__field {
  flex: 1;
  min-width: 0;
  background: var(--panel-deep);
  border: 1px solid var(--line-strong);
  color: var(--text);
  font-family: inherit;
  font-size: 13.5px;
  padding: 9px 12px;
  outline: none;
  border-radius: 0;
}
.input__field::placeholder {
  color: var(--faint);
}
.input__field:focus {
  border-color: var(--green);
}
.input__field:disabled {
  opacity: 0.4;
}
.input__field--yt {
  font-size: 12.5px;
  padding-right: 28px;
}

.input__clear-btn {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  color: var(--text-dim);
  font-size: 11px;
  cursor: pointer;
  padding: 4px;
}
.input__clear-btn:hover {
  color: var(--green);
}

.input__btn-req {
  white-space: nowrap;
  flex-shrink: 0;
}
.input__btn-dj {
  white-space: nowrap;
  flex-shrink: 0;
}

/* 検出された動画IDプレビュー */
.input__yt-preview {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  padding: 4px 8px;
  background: var(--panel-deep);
  border-left: 2px solid var(--green);
  color: var(--text-dim);
}
.input__yt-tag {
  color: var(--green);
  font-weight: 700;
}
.input__yt-id {
  color: var(--text);
  font-family: monospace;
  background: #000;
  padding: 1px 4px;
}
.input__yt-desc {
  color: var(--faint);
}

.input__hint {
  margin: 0;
  font-size: 11px;
  color: var(--faint);
  line-height: 1.5;
}
.input__hint--sub {
  border-left: 2px solid var(--line-strong);
  padding-left: 8px;
}

@media (max-width: 640px) {
  .input {
    gap: 6px;
    margin-top: 6px;
  }
  .input__row {
    flex-wrap: wrap;
  }
  .input__yt-wrap {
    flex-basis: 100%;
  }
  .input__btn-req,
  .input__btn-dj {
    flex: 1;
  }
}
.input__extras { display: flex; flex-direction: column; gap: 8px; }
.input__tools-toggle { display: none; }
@media (max-width: 1080px) {
  .input__tools-toggle { display: block; align-self: flex-start; min-height: 30px; padding: 4px 0; background: none; border: 0; color: var(--text-dim); font-size: 11px; }
  .input__extras:not(.is-open) { display: none; }
}
</style>
