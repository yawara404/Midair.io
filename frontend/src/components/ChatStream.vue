<template>
  <div class="chat">
    <div ref="log" class="chat__log" @scroll.passive="onScroll">
      <div v-if="!messages.length" class="chat__empty">
        まだ誰もいない…。周波数を合わせて、最初のひとことをどうぞ。
      </div>
      <div
        v-for="msg in messages"
        :key="msg.id"
        class="msg"
        :class="[
          `msg--${msg.message_type}`,
          { 'msg--reaction': isReactionMsg(msg.content) }
        ]"
      >
        <span class="msg__author" :class="{ 'is-me': msg.author === myHandle }">
          {{ msg.author }}
        </span>
        <span class="msg__time">{{ formatTime(msg.created_at) }}</span>

        <!-- メッセージ本文（YouTube リンクやリアクションをリッチに処理） -->
        <p class="msg__content">
          <template v-for="(part, idx) in parseContent(msg.content)" :key="idx">
            <span v-if="part.type === 'text'">{{ part.value }}</span>
            <span v-else-if="part.type === 'yt'" class="msg__yt-chip">
              <a
                class="msg__yt-link"
                :href="part.url"
                target="_blank"
                rel="noopener"
              >
                ▶ {{ part.url }}
              </a>
              <button
                class="msg__yt-req-btn"
                type="button"
                title="この曲を抽選候補に追加"
                @click="$emit('request-track', part.url)"
              >
                抽選
              </button>
            </span>
          </template>
        </p>
      </div>
    </div>

    <!-- 未読件数付き「最新へジャンプ」ボタン -->
    <button
      v-if="messages.length && !atBottom"
      class="chat__jump"
      type="button"
      @click="scrollToBottom(true)"
    >
      ↓ {{ unreadCount > 0 ? `新着 ${unreadCount} 件` : '最新へ' }}
    </button>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, onMounted } from 'vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  myHandle: { type: String, default: '' },
})
const emit = defineEmits(['request-track'])

const log = ref(null)
const atBottom = ref(true)
const unreadCount = ref(0)

function isNearBottom() {
  const el = log.value
  if (!el) return true
  return el.scrollHeight - el.scrollTop - el.clientHeight < 56
}

function onScroll() {
  const near = isNearBottom()
  atBottom.value = near
  if (near) {
    unreadCount.value = 0
  }
}

function scrollToBottom(smooth) {
  const el = log.value
  if (!el) return
  el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' })
  atBottom.value = true
  unreadCount.value = 0
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// 拍手や絵文字リアクションの判定
function isReactionMsg(text) {
  if (!text) return false
  return /8888|神曲|すき|熱い|かわいい|草|イチ推し/.test(text)
}

// メッセージ中の YouTube URL をパーツ分割
function parseContent(content) {
  if (!content) return []
  const ytRegex = /(https?:\/\/(?:www\.)?(?:youtube\.com\/(?:watch\?[^\s]+|shorts\/[^\s]+)|youtu\.be\/[a-zA-Z0-9_-]+)[^\s]*)/g
  const parts = []
  let lastIndex = 0
  let match

  while ((match = ytRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      parts.push({
        type: 'text',
        value: content.slice(lastIndex, match.index),
      })
    }
    parts.push({
      type: 'yt',
      url: match[0],
    })
    lastIndex = match.index + match[0].length
  }

  if (lastIndex < content.length) {
    parts.push({
      type: 'text',
      value: content.slice(lastIndex),
    })
  }
  return parts
}

// 新着時: 最下部にいれば追従、読んでいる途中なら未読カウント加算
// （自分が送ったメッセージは、どこを読んでいても必ず見えるようにする）
watch(
  () => props.messages.length,
  async (newLen, oldLen) => {
    const last = props.messages[newLen - 1]
    const isMine = Boolean(last && props.myHandle && last.author === props.myHandle)
    const stick = atBottom.value || isMine
    if (!stick) {
      const added = newLen - (oldLen || 0)
      if (added > 0) unreadCount.value += added
    }
    await nextTick()
    if (stick) {
      scrollToBottom(false)
    }
  }
)

onMounted(async () => {
  await nextTick()
  scrollToBottom(false)
})
</script>

<style scoped>
.chat {
  flex: 1;
  min-height: 0;
  position: relative;
  background: var(--panel);
  border: 1px solid var(--line-strong);
  border-radius: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.chat__log {
  flex: 1;
  overflow-y: auto;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
}

.chat__empty {
  margin: auto;
  color: var(--text-dim);
  font-size: 13px;
  text-align: center;
  line-height: 1.8;
}

/* 未読件数付き「最新へジャンプ」ボタン */
.chat__jump {
  position: absolute;
  right: 12px;
  bottom: 12px;
  z-index: 10;
  font-family: inherit;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.5px;
  padding: 6px 14px;
  background: #000;
  border: 1px solid var(--green);
  color: var(--green);
  cursor: pointer;
  border-radius: 999px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.7);
  transition: all 0.12s ease;
  animation: bounce-subtle 2s infinite ease-in-out;
}
.chat__jump:hover {
  background: var(--green);
  color: #000;
  transform: translateY(-2px);
}
@keyframes bounce-subtle {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-3px);
  }
}

.msg {
  border-left: 2px solid var(--line-strong);
  padding-left: 10px;
  transition: background 0.1s ease;
}
.msg__author {
  font-size: 12px;
  color: var(--green);
  margin-right: 8px;
  letter-spacing: 0.02em;
}
.msg__author.is-me {
  color: var(--text-dim);
  text-decoration: underline;
}
.msg__time {
  font-size: 10.5px;
  color: var(--faint);
  font-variant-numeric: tabular-nums;
}
.msg__content {
  margin: 3px 0 0;
  font-size: 13.5px;
  line-height: 1.55;
  word-break: break-word;
  white-space: pre-wrap;
}

/* リアクションメッセージのほんのり強調 */
.msg--reaction .msg__content {
  color: #ffde59;
  font-weight: 600;
}

.msg--dj {
  border-left: 2px solid var(--green);
  background-image: repeating-linear-gradient(
    45deg,
    transparent 0 6px,
    rgba(255, 255, 255, 0.03) 6px 12px
  );
  padding: 8px 10px;
}
.msg--dj .msg__author {
  color: var(--green);
  font-weight: 700;
}
.msg--dj .msg__content {
  color: var(--text);
}
.msg--system {
  border-left: none;
  opacity: 0.65;
  font-size: 11.5px;
}
.msg--system .msg__content {
  color: var(--text-dim);
  font-size: 11.5px;
}
.msg--youtube {
  border-left-color: var(--green);
}

/* メッセージ内 YouTube チップ */
.msg__yt-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--panel-deep);
  border: 1px solid var(--line);
  padding: 2px 6px;
  margin: 2px 0;
  border-radius: 4px;
}
.msg__yt-link {
  color: var(--green);
  text-decoration: underline;
  font-size: 12px;
  word-break: break-all;
}
.msg__yt-req-btn {
  font-family: inherit;
  font-size: 10px;
  color: #000;
  background: var(--green);
  border: none;
  padding: 2px 6px;
  border-radius: 2px;
  cursor: pointer;
  white-space: nowrap;
  font-weight: 700;
}
.msg__yt-req-btn:hover {
  background: #d6d6d6;
}

@media (max-width: 560px) {
  .chat__log {
    padding: 10px;
    gap: 8px;
  }
  .msg__content {
    font-size: 13px;
    line-height: 1.5;
  }
  .msg--dj {
    padding: 6px 8px;
  }
}
</style>
