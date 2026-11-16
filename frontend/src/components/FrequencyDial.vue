<template>
  <div class="frequency-dial">
    <div
      class="frequency-dial__knob"
      role="slider"
      tabindex="0"
      aria-label="選局ダイヤル"
      aria-orientation="horizontal"
      :aria-valuemin="min"
      :aria-valuemax="max"
      :aria-valuenow="modelValue"
      :aria-valuetext="`${modelValue.toFixed(1)}メガヘルツ。上下にドラッグ、または矢印キーで選局。Enterで受信。`"
      :class="{ 'is-dragging': dragging }"
      :style="{ transform: `rotate(${angle}deg)` }"
      @pointerdown="startDrag"
      @pointermove="onDrag"
      @pointerup="stopDrag"
      @pointercancel="cancelDrag"
      @lostpointercapture="cancelDrag"
      @keydown="onKeydown"
      @wheel.prevent="onWheel"
    ><i class="frequency-dial__notch"></i></div>
  </div>
</template>
<script setup>
import { ref, computed } from 'vue'
const props = defineProps({
  modelValue: { type: Number, required: true },
  min: { type: Number, default: 76 },
  max: { type: Number, default: 89 },
})
const emit = defineEmits(['update:modelValue', 'finish', 'commit'])
const dragging = ref(false)
const angle = computed(() => ((props.modelValue - props.min) / (props.max - props.min)) * 270 - 135)
let startY = 0, startFrequency = 80, pointerId = null
function update(value) { emit('update:modelValue', Math.min(props.max, Math.max(props.min, Math.round(value * 10) / 10))) }
function startDrag(event) {
  if (event.button !== 0 || dragging.value) return
  event.preventDefault()
  event.currentTarget.focus({ preventScroll: true })
  event.currentTarget.setPointerCapture(event.pointerId)
  startY = event.clientY
  startFrequency = props.modelValue
  pointerId = event.pointerId
  dragging.value = true
}
function onDrag(event) { if (dragging.value && event.pointerId === pointerId) update(startFrequency - (event.clientY - startY) * .02) }
function stopDrag(event) {
  if (!dragging.value || event.pointerId !== pointerId) return
  dragging.value = false
  pointerId = null
  if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId)
  emit('finish')
}
function cancelDrag() { dragging.value = false; pointerId = null }
function onKeydown(event) {
  const deltas = { ArrowUp: .1, ArrowRight: .1, ArrowDown: -.1, ArrowLeft: -.1, PageUp: 1, PageDown: -1 }
  if (event.key in deltas) { event.preventDefault(); update(props.modelValue + deltas[event.key]) }
  else if (event.key === 'Home' || event.key === 'End') { event.preventDefault(); update(event.key === 'Home' ? props.min : props.max) }
  else if (event.key === 'Enter') { event.preventDefault(); emit('commit') }
}
function onWheel(event) { if (event.deltaY) update(props.modelValue + (event.deltaY < 0 ? .1 : -.1)) }
</script>
<style scoped>
.frequency-dial { width: var(--dial-size, 120px); height: var(--dial-size, 120px); aspect-ratio: 1; flex: 0 0 auto; margin: 0 auto; }
.frequency-dial__knob { width: 100%; height: 100%; border-radius: 50%; background: repeating-conic-gradient(from 0deg, #2b2b2b 0deg 2deg, #101010 2deg 30deg), radial-gradient(circle at 35% 30%, #2c2c2c, #0b0b0b 70%); border: 2px solid var(--line-strong); box-shadow: inset 0 0 14px #000; position: relative; cursor: ns-resize; transition: transform .08s linear; touch-action: none; user-select: none; }
.frequency-dial__knob.is-dragging { transition: none; }
.frequency-dial__notch { position: absolute; top: var(--notch-top, 8px); left: 50%; transform: translateX(-50%); width: var(--notch-width, 6px); height: var(--notch-height, 22px); background: var(--green); }
</style>
