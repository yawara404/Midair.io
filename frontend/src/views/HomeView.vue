<template>
  <div class="home">
    <div class="home-listening">
    <section class="home-intro" aria-labelledby="home-title">
      <div>
        <p class="eyebrow"><span class="intro-dot"></span> A LITTLE RADIO, A LITTLE COMPANY.</p>
        <h1 id="home-title">砂嵐の向こうに、<br class="mobile-break" />誰かがいる。</h1>
        <p class="home-intro__description">ダイヤルを回して、周波数を合わせる。<br class="mobile-break" />音楽と会話が流れる、深夜ラジオのアジト。</p>
      </div>
      <div class="home-intro__status" v-if="!loading && !error">
        <span class="live-label"><i></i> LIVE FREQUENCIES</span>
        <span class="home-intro__count">{{ liveStations.length }}<small>局がオンエア中</small></span>
        <span class="home-intro__listeners"><AppIcon name="headphones" />{{ totalListeners }} 人が、この空の下で受信中</span>
      </div>
    </section>

    <div class="home-console">
      <section class="receiver" aria-label="周波数チューナー">
        <div class="receiver__head"><span><AppIcon name="radio" />YOUR FREQUENCY</span><span>FM 76.0 — 89.0</span></div>
        <div class="receiver__body">
        <div class="receiver__screen" :class="{ 'has-signal': currentStation }">
          <div class="receiver__noise" aria-hidden="true"></div>
          <div class="receiver__scanlines" aria-hidden="true"></div>
          <div class="receiver__screen-top"><span class="live-label" :class="{ 'live-label--off': !currentStation?.is_live }"><i></i>{{ loading ? 'SEARCHING' : error ? 'CONNECTION ERROR' : currentStation?.is_live ? 'ON AIR' : currentStation ? 'OFF AIR' : 'NO SIGNAL' }}</span><span>STEREO / FM</span></div>
          <div class="receiver__frequency">{{ display }}<span>MHz</span></div>
          <div class="receiver__station" aria-live="polite"><h2>{{ loading ? '放送局を探しています…' : error ? '放送局を読み込めませんでした' : currentStation?.callsign || 'まだ、誰もいない周波数。' }}</h2><p>{{ error ? '下の「もう一度読み込む」から再接続できます。' : currentStation?.description || 'ダイヤルを回して、あなただけの居場所を見つけよう。' }}</p></div>
          <div v-if="currentStation" class="receiver__station-meta"><span>LISTENER {{ currentStation.listener_count || 0 }}</span><span>{{ currentStation.is_bot ? 'AUTO DJ' : 'DJ ' + (currentStation.owner_username || '—') }}</span></div>
          <div class="receiver__screen-foot"><span>{{ dialBand }}</span><span><AppIcon name="signal" />{{ currentStation ? 'SIGNAL FOUND' : 'TUNE IN' }}</span></div>
        </div>
        <div class="receiver__controls">
          <div class="receiver__knob-wrap"><FrequencyDial :model-value="frequency" @update:model-value="changeFrequency" @finish="snapToStation" @commit="receiveStation" /></div>
          <div class="receiver__tuning">
            <div class="receiver__range-label"><label for="home-frequency">TUNING</label><span>0.1 MHz STEP</span></div>
            <div class="receiver__range-row">
              <button class="tune-step" type="button" aria-label="周波数を0.1下げる" @pointerdown="startStep(-0.1, $event)" @pointerup="stopStep" @pointercancel="stopStep" @pointerleave="stopStep" @keydown.enter.prevent="nudge(-0.1)" @keydown.space.prevent="nudge(-0.1)" @contextmenu.prevent>−0.1</button>
              <input id="home-frequency" type="range" min="76" max="89" step="0.1" :value="frequency" :aria-valuetext="`${display}メガヘルツ`" @input="changeFrequency(Number($event.target.value))" />
              <button class="tune-step" type="button" aria-label="周波数を0.1上げる" @pointerdown="startStep(0.1, $event)" @pointerup="stopStep" @pointercancel="stopStep" @pointerleave="stopStep" @keydown.enter.prevent="nudge(0.1)" @keydown.space.prevent="nudge(0.1)" @contextmenu.prevent>＋0.1</button>
            </div>
            <div class="receiver__scale"><span>76.0</span><span>80.0</span><span>84.0</span><span>89.0</span></div>
          </div>
          <router-link v-if="currentStation" :to="`/station/${currentStation.id}`" class="btn btn--primary receiver__listen"><AppIcon name="play" />この周波数で受信</router-link>
          <router-link v-else to="/frequencies" class="btn btn--ghost receiver__listen"><AppIcon name="compass" />周波数マップへ</router-link>
        </div>
        </div>
        <div class="receiver__presets" v-if="stations.length"><span>PRESETS</span><button v-for="station in stations" :key="station.id" type="button" :class="{ 'is-active': currentStation?.id === station.id }" :aria-pressed="currentStation?.id === station.id" :aria-label="`${station.frequency.toFixed(1)}MHz ${station.callsign}に合わせる`" @click="changeFrequency(station.frequency)">{{ station.frequency.toFixed(1) }}</button></div>
      </section>

      <aside class="home-aside">
        <section class="quick-tune" aria-labelledby="quick-title">
          <div class="aside-heading"><span class="eyebrow">FIND YOUR MOOD</span><AppIcon name="compass" /></div>
          <h2 id="quick-title">今夜は、どんな気分？</h2>
          <p>音楽に浸るのも、誰かと話すのも。</p>
          <div class="quick-tune__list">
            <router-link v-for="(station, i) in quickStations" :key="station.id" :to="`/station/${station.id}`" class="quick-tune__item"><span class="quick-tune__icon" :class="`quick-tune__icon--${i}`"><AppIcon :name="station.is_bot ? 'music' : 'message'" /></span><span><strong>{{ station.callsign }}</strong><small>{{ station.frequency.toFixed(1) }} MHz · {{ station.is_bot ? '音楽を聴きつづける' : '会話を楽しむ' }}</small></span><AppIcon name="arrow" /></router-link>
            <p v-if="!quickStations.length" class="quick-tune__empty">{{ loading ? '放送局を読み込み中…' : error ? '接続を確認してください。' : '放送局が開かれるのを待っています。' }}</p>
          </div>
          <router-link to="/stations" class="text-link">すべての放送局を探す<AppIcon name="arrow" /></router-link>
        </section>
        <section class="today-schedule" aria-labelledby="schedule-title">
          <div class="aside-heading"><h2 id="schedule-title"><AppIcon name="calendar" />今日の番組</h2><span>{{ today }}</span></div>
          <p v-if="scheduleError" class="schedule-message">番組表を読み込めませんでした。<button class="text-button" @click="loadPrograms">再読み込み</button></p>
          <p v-else-if="programsLoading" class="schedule-message" role="status">番組表を読み込み中…</p>
          <div v-else-if="!programs.length" class="today-schedule__empty"><AppIcon name="clock" /><p>今日は、自由なオンエアを。<small>予約番組がなくても、放送中の局を聴けます。</small></p></div>
          <router-link v-for="program in programs.slice(0, 2)" :key="program.id" :to="`/station/${program.station_id}`" class="program"><span>{{ formatTime(program.start_time) }}</span><strong>{{ program.title }}</strong><small>{{ program.frequency?.toFixed(1) }} MHz</small></router-link>
          <router-link to="/timetable" class="text-link">番組表を見る<AppIcon name="arrow" /></router-link>
        </section>
      </aside>
    </div>

    </div>

    <section class="home-stations" aria-labelledby="stations-title" :aria-busy="loading">
      <div class="section-heading"><div><p class="eyebrow">ON THE AIR</p><h2 id="stations-title">今、つながる周波数</h2><p>気になる局を選んで、そのまま受信。登録なしで楽しめます。</p></div><router-link to="/stations" class="text-link">すべての放送局<AppIcon name="arrow" /></router-link></div>
      <div v-if="loading" class="station-grid" role="status" aria-label="放送局を読み込み中"><div v-for="n in 4" :key="n" class="skeleton-card"></div></div>
      <div v-else-if="error" class="feedback-panel" role="alert"><AppIcon name="signal" /><p>{{ error }}</p><button class="btn btn--ghost" @click="load">もう一度読み込む</button></div>
      <div v-else-if="!stations.length" class="feedback-panel"><AppIcon name="radio" /><h3>最初の放送を、ここから。</h3><p>まだ放送局がありません。あなたの周波数を見つけてみませんか。</p><router-link to="/stations" class="btn btn--primary">放送局を開く</router-link></div>
      <div v-else class="station-grid"><StationCard v-for="(station, i) in featuredStations" :key="station.id" :station="station" :index="i" /></div>
    </section>

    <section class="home-invitation"><span class="home-invitation__icon"><AppIcon name="mic" /></span><div><p class="eyebrow">FROM LISTENER TO DJ</p><h2>次は、あなたの周波数で。</h2><p>好きな音楽を流して、小さな居場所をつくろう。あなたも今日からパーソナリティ。</p></div><router-link to="/studio" class="btn btn--ghost">自分の局をはじめる<AppIcon name="arrow" /></router-link></section>
    <SiteFooter />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { useStations } from '../composables/useStations'
import AppIcon from '../components/AppIcon.vue'
import FrequencyDial from '../components/FrequencyDial.vue'
import StationCard from '../components/StationCard.vue'
import SiteFooter from '../components/SiteFooter.vue'

const route = useRoute()
const router = useRouter()
const { stations, loading, error, loadStations } = useStations()
const programs = ref([])
const programsLoading = ref(true)
const scheduleError = ref(false)
const frequency = ref(80)
const bands = ref([])
const liveStations = computed(() => stations.value.filter(s => s.is_live))
const totalListeners = computed(() => stations.value.reduce((sum, s) => sum + (s.listener_count || 0), 0))
const currentStation = computed(() => stations.value.find(s => Math.abs(s.frequency - frequency.value) < .05))
const featuredStations = computed(() => [...stations.value].sort((a, b) => Number(b.is_live) - Number(a.is_live)).slice(0, 4))
const quickStations = computed(() => {
  const available = liveStations.value.length ? liveStations.value : stations.value
  const music = available.find(s => s.is_bot)
  const talk = available.find(s => !s.is_bot)
  return [...new Set([music, talk].filter(Boolean))]
})
const display = computed(() => frequency.value.toFixed(1))
const dialBand = computed(() => {
  const band = bands.value.find(b => frequency.value >= b.min && frequency.value <= b.max)
  return band?.dedicated ? 'DEDICATED AREA / 専用局' : band ? 'FREE AREA / 自由な周波数' : 'FM FREQUENCY'
})
const today = new Intl.DateTimeFormat('ja-JP', { month: '2-digit', day: '2-digit', weekday: 'short' }).format(new Date())
function formatTime(value) {
  if (!value) return ''
  // Program times are entered and returned in local time by the studio.
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '' : new Intl.DateTimeFormat('ja-JP', { hour: '2-digit', minute: '2-digit' }).format(date)
}
function changeFrequency(value) { frequency.value = Math.max(76, Math.min(89, Math.round(value * 10) / 10)) }
function nudge(delta) { changeFrequency(frequency.value + delta) }
let stepTimer, stepRepeat
function startStep(delta, event) {
  stopStep()
  event.currentTarget.setPointerCapture?.(event.pointerId)
  nudge(delta)
  stepTimer = setTimeout(() => { stepRepeat = setInterval(() => nudge(delta), 90) }, 380)
}
function stopStep() { clearTimeout(stepTimer); clearInterval(stepRepeat) }
function snapToStation() {
  const closest = stations.value.reduce((best, station) => !best || Math.abs(station.frequency - frequency.value) < Math.abs(best.frequency - frequency.value) ? station : best, null)
  if (closest && Math.abs(closest.frequency - frequency.value) <= .2) changeFrequency(closest.frequency)
}
function receiveStation() { if (currentStation.value) router.push(`/station/${currentStation.value.id}`) }
async function loadPrograms() {
  programsLoading.value = true
  scheduleError.value = false
  try {
    const now = new Date()
    const day = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
    programs.value = (await api(`/timetable?date=${day}`)).programs || []
  }
  catch (_) { scheduleError.value = true }
  finally { programsLoading.value = false }
}
function syncFrequency(value) {
  const f = Number.parseFloat(value)
  if (Number.isFinite(f) && f >= 76 && f <= 89) { changeFrequency(f); return true }
  return false
}
async function load() {
  await loadStations()
  if (!syncFrequency(route.query.freq) && !currentStation.value && stations.value.length) changeFrequency(stations.value[0].frequency)
}
onMounted(() => {
  syncFrequency(route.query.freq)
  load()
  loadPrograms()
  api('/bands').then(data => { bands.value = data.bands || [] }).catch(() => {})
})
onBeforeUnmount(stopStep)
watch(() => route.query.freq, syncFrequency)
</script>

<style scoped>
.home { flex-shrink: 0; }
.mobile-break { display: none; }
.home-intro { display: flex; align-items: center; justify-content: space-between; gap: 30px; margin: 10px 0 36px; }
.intro-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--green); }
h1 { margin: 0 0 15px; font-size: clamp(30px, 3.2vw, 45px); letter-spacing: -.04em; line-height: 1.5; font-weight: 650; }
.home-intro__description { margin: 0; color: var(--text-dim); font-size: 13px; line-height: 1.9; }
.home-intro__status { display: flex; flex-direction: column; gap: 9px; padding: 0 10px 0 28px; border-left: 1px solid var(--line); flex-shrink: 0; }
.home-intro__count { display: flex; align-items: baseline; gap: 10px; font-size: 36px; font-weight: 500; line-height: 1.3; }
.home-intro__count small { font-size: 12px; color: var(--text-dim); }
.home-intro__listeners { color: var(--faint); font-size: 10px; display: flex; align-items: center; gap: 7px; }
.home-intro__listeners .app-icon { width: 13px; height: 13px; }
.home-console { display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(270px, 1fr); gap: 24px; margin-bottom: 44px; }
.receiver { border: 1px solid var(--line-strong); border-radius: 15px; padding: 22px; background: #1d1d1d; min-width: 0; box-shadow: 0 10px 40px #00000022; }
.receiver__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-bottom: 17px; color: var(--faint); font-size: 9px; letter-spacing: 1.7px; }
.receiver__head > span:first-child { display: flex; align-items: center; gap: 8px; color: var(--text); font-weight: 600; }
.receiver__head .app-icon { width: 16px; height: 16px; color: var(--green); }
.receiver__screen { background: #141414; border: 1px solid #3b3b3b; border-radius: 10px; padding: 21px 26px 13px; position: relative; overflow: hidden; }
.receiver__screen::after { content: ''; pointer-events: none; position: absolute; inset: 0; background: repeating-linear-gradient(0deg, transparent 0 3px, #d4d4d402 3px 4px); }
.receiver__screen-top { display: flex; justify-content: space-between; align-items: center; color: #898989; font-size: 8px; letter-spacing: 1.5px; }
.receiver__frequency { font-size: clamp(62px, 6.8vw, 98px); font-variant-numeric: tabular-nums; font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', monospace; letter-spacing: -7px; color: #dfdfdf; line-height: 1.3; margin: 12px 0 0; text-shadow: 0 0 26px #d4d4d412; }
.receiver__frequency > span { font-family: inherit; font-size: 14px; letter-spacing: 1px; color: #8b8b8b; margin-left: 16px; }
.receiver__station { min-height: 72px; }
.receiver__station h2 { font-size: 16px; font-weight: 500; color: #d7d7d7; margin: 0 0 6px; line-height: 1.5; overflow-wrap: anywhere; }
.receiver__station p { margin: 0; font-size: 11px; color: #a5a5a5; line-height: 1.8; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.receiver__screen-foot { display: flex; justify-content: space-between; gap: 12px; border-top: 1px solid #333333; padding-top: 11px; font-size: 8px; letter-spacing: 1px; color: #949494; }
.receiver__screen-foot > span:last-child { display: flex; align-items: center; gap: 5px; }
.receiver__screen-foot .app-icon { width: 11px; height: 11px; }
.receiver__tuning { flex: 0 0 auto; width: 100%; min-width: 0; }
.receiver__range-label, .receiver__scale { display: flex; justify-content: space-between; color: var(--faint); font-size: 8px; letter-spacing: 1px; }
.receiver__range-label { margin-bottom: 12px; }
.receiver__range-label label { color: var(--text-dim); }
.receiver__range-row { display: flex; align-items: center; gap: 7px; }
.receiver__range-row input { width: 100%; min-width: 0; cursor: pointer; height: 24px; }
.tune-step { display: grid; place-items: center; min-width: 37px; height: 30px; padding: 0 3px; white-space: nowrap; font-size: 10px; background: #171717; border: 1px solid var(--line-strong); border-radius: 5px; color: var(--text); touch-action: manipulation; }
.tune-step:hover { border-color: var(--green); color: var(--green); }
.receiver__scale { margin: 6px 0 0; letter-spacing: 0; }
.receiver__body { display: grid; grid-template-columns: 1fr; gap: 20px; }
.receiver__controls { display: grid; grid-template-columns: 70px minmax(0, 1fr) auto; align-items: center; gap: 24px; margin: 0; }
.receiver__knob-wrap { display: flex; flex-direction: column; align-items: center; gap: 3px; --dial-size: 60px; --notch-top: 4px; --notch-width: 3.5px; --notch-height: 11px; }
.receiver__dial-label { color: var(--text); font-size: 9px; letter-spacing: 2px; }
.receiver__dial-help { color: var(--text-dim); font-size: 10px; margin-top: 2px; }
.receiver__screen { display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; min-height: 360px; background: #050505; border-color: #000; border-radius: 13px; box-shadow: inset 0 0 100px #000b; padding: 62px 26px; }
.receiver__screen > :not(.receiver__noise, .receiver__scanlines) { position: relative; z-index: 1; }
.receiver__noise { position: absolute; inset: 0; pointer-events: none; background-image: radial-gradient(#ffffff16 1px, transparent 1.5px), radial-gradient(#ffffff0d 1px, transparent 1.5px); background-size: 4px 4px, 7px 7px; background-position: 0 0, 3px 3px; animation: noise-shift .4s steps(3) infinite; }
.receiver__scanlines { position: absolute; inset: 0; pointer-events: none; background: repeating-linear-gradient(0deg, #0005 0 2px, transparent 2px 4px); }
.receiver__screen-top { position: absolute !important; top: 22px; left: 26px; right: 26px; }
.receiver__screen-foot { position: absolute !important; bottom: 17px; left: 26px; right: 26px; }
.receiver__frequency { font-family: inherit; font-weight: 750; font-size: clamp(76px, 7vw, 106px); letter-spacing: 2px; color: #f6f6f6; text-shadow: 0 0 20px #ffffff40; margin: 0 0 10px; line-height: 1.1; }
.receiver__station h2 { font-size: 20px; font-weight: 600; }
.receiver__station { min-height: auto; max-width: 420px; }
.receiver__station p { font-size: 12px; color: #aaa; }
.receiver__station-meta { display: flex; justify-content: center; flex-wrap: wrap; gap: 18px; font-size: 10px; letter-spacing: 1px; color: #aaa; margin-top: 17px; }
@keyframes noise-shift { 0% { background-position: 0 0, 3px 3px; } 33% { background-position: 1px 2px, 5px 1px; } 66% { background-position: 2px 1px, 4px 4px; } 100% { background-position: 0 0, 3px 3px; } }
.receiver__listen { min-height: 46px; font-size: 11px; padding: 12px 14px; }
.receiver__listen .app-icon { width: 17px; height: 17px; }
.receiver__presets { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; border-top: 1px solid var(--line); padding-top: 17px; margin-top: 20px; }
.receiver__presets > span { font-size: 8px; letter-spacing: 1.2px; color: var(--faint); margin-right: 8px; }
.receiver__presets button { background: transparent; border: 1px solid var(--line-strong); color: var(--text-dim); border-radius: 5px; padding: 7px 11px; font-size: 11px; font-variant-numeric: tabular-nums; }
.receiver__presets button:hover { color: var(--green); border-color: var(--green); }
.receiver__presets button.is-active { background: var(--green); border-color: var(--green); color: #191919; }
.home-aside { display: flex; flex-direction: column; gap: 18px; }
.quick-tune, .today-schedule { border: 1px solid var(--line); border-radius: 13px; padding: 24px; background: var(--panel); }
.quick-tune { flex: 1; }
.aside-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.aside-heading > .app-icon { width: 18px; height: 18px; color: var(--faint); }
.aside-heading .eyebrow { margin: 0; font-size: 9px; letter-spacing: 1.7px; }
.quick-tune h2 { font-size: 19px; margin: 17px 0 8px; letter-spacing: -.5px; }
.quick-tune > p { color: var(--text-dim); font-size: 11px; margin: 0; }
.quick-tune__list { margin: 16px 0 20px; }
.quick-tune__item { display: flex; align-items: center; gap: 12px; padding: 13px 0; text-decoration: none; color: var(--text); border-bottom: 1px solid var(--line); }
.quick-tune__icon { width: 38px; height: 38px; display: grid; place-items: center; background: #2f2f2f; color: var(--green); border-radius: 9px; }
.quick-tune__icon--1 { background: #2a2a2a; color: #adadad; }
.quick-tune__item strong, .quick-tune__item small { display: block; }
.quick-tune__item strong { font-size: 12px; font-weight: 500; margin-bottom: 5px; }
.quick-tune__item small { font-size: 10px; color: var(--faint); }
.quick-tune__item > .app-icon { width: 14px; margin-left: auto; color: var(--faint); transition: transform .2s; }
.quick-tune__item:hover strong { color: var(--green); }
.quick-tune__item:hover > .app-icon { transform: translateX(3px); }
.quick-tune__empty { color: var(--text-dim); font-size: 12px; line-height: 1.8; }
.today-schedule { padding: 20px 24px; }
.aside-heading h2 { font-size: 12px; margin: 0; display: flex; align-items: center; gap: 8px; font-weight: 500; }
.aside-heading h2 .app-icon { width: 16px; height: 16px; color: var(--text-dim); }
.aside-heading > span { color: var(--faint); font-size: 10px; }
.today-schedule__empty { display: flex; gap: 12px; align-items: center; margin: 20px 0; color: var(--faint); }
.today-schedule__empty > .app-icon { width: 25px; height: 25px; }
.today-schedule__empty p { margin: 0; font-size: 11px; color: var(--text-dim); line-height: 1.8; }
.today-schedule__empty small { display: block; font-size: 9px; color: var(--faint); }
.program { display: grid; grid-template-columns: 45px 1fr; gap: 5px 10px; text-decoration: none; padding: 14px 0; border-bottom: 1px solid var(--line); font-size: 11px; }
.program strong { color: var(--text); font-weight: 500; }
.program small { grid-column: 2; color: var(--faint); }
.today-schedule > .text-link { margin-top: 4px; font-size: 11px; }
.schedule-message { font-size: 11px; color: var(--text-dim); line-height: 1.9; }
.text-button { border: 0; background: none; color: var(--green); padding: 5px; font-size: inherit; text-decoration: underline; }
.home-stations { margin-bottom: 38px; }
.home-invitation { display: flex; align-items: center; gap: 24px; padding: 28px; background: #1c1c1c; border: 1px solid var(--line); border-radius: 13px; }
.home-invitation__icon { width: 52px; height: 52px; border: 1px solid var(--line-strong); border-radius: 50%; display: grid; place-items: center; color: var(--green); flex-shrink: 0; }
.home-invitation__icon .app-icon { width: 24px; height: 24px; }
.home-invitation .eyebrow { font-size: 8px; margin-bottom: 9px; }
.home-invitation h2 { font-size: 19px; margin: 0 0 9px; }
.home-invitation p:last-child { color: var(--text-dim); font-size: 11px; margin: 0; line-height: 1.8; }
.home-invitation > .btn { margin-left: auto; white-space: nowrap; }
@media (max-width: 1180px) { .home-stations .station-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .receiver__controls { gap: 16px; } }
@media (max-width: 1100px) { .home-console { grid-template-columns: 1fr; } .home-aside { display: grid; grid-template-columns: 1fr 1fr; } }
@media (max-width: 860px) { .home-console { grid-template-columns: 1fr; } .home-aside { display: grid; grid-template-columns: 1fr 1fr; } .receiver__frequency { font-size: 88px; } .home-intro__status { padding-left: 20px; } .home-invitation { gap: 18px; flex-wrap: wrap; } .home-invitation > .btn { margin-left: 70px; } }
@media (max-width: 600px) {
  .home-intro { margin-top: 0; margin-bottom: 26px; }
  .home-intro .eyebrow { font-size: 7px; letter-spacing: 1.5px; }
  .home-intro h1 { font-size: 30px; line-height: 1.6; }
  .home-intro__status { display: none; }
  .home-intro__description { font-size: 11px; }
  .mobile-break { display: block; }
  .home-console { gap: 18px; margin-bottom: 32px; }
  .receiver { padding: 16px; border-radius: 12px; }
  .receiver__head { font-size: 7px; letter-spacing: 1px; }
  .receiver__screen { padding: 18px 18px 12px; }
  .receiver__frequency { font-size: 75px; letter-spacing: -5px; }
  .receiver__station h2 { font-size: 14px; }
  .receiver__station p { font-size: 10px; }
  .receiver__screen-foot { font-size: 6px; letter-spacing: .5px; }
  .receiver__body { grid-template-columns: 1fr; gap: 20px; }
  .receiver__controls { display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 12px 18px; align-items: center; }
  .receiver__knob-wrap { grid-column: 1; grid-row: 1 / 3; --dial-size: 60px; --notch-top: 4px; --notch-width: 3.5px; --notch-height: 11px; gap: 3px; }
  .receiver__dial-label { font-size: 8px; }
  .receiver__dial-help { font-size: 8px; }
  .receiver__tuning { grid-column: 2; width: 100%; }
  .receiver__range-label { font-size: 7px; letter-spacing: .5px; margin-bottom: 6px; }
  .receiver__range-label > span { display: none; }
  .receiver__range-row { gap: 5px; }
  .receiver__range-row .tune-step { min-width: 32px; padding: 3px; font-size: 9px; }
  .receiver__scale { margin: 4px 0 0; font-size: 7px; }
  .receiver__listen { grid-column: 2; width: 100%; font-size: 10px; padding: 10px 7px; }
  .receiver__listen .app-icon { width: 13px; height: 13px; }
  .receiver__screen { min-height: 280px; padding: 58px 18px; }
  .receiver__screen-top { top: 18px; left: 18px; right: 18px; }
  .receiver__screen-foot { left: 18px; right: 18px; bottom: 14px; }
  .receiver__frequency { font-size: 72px; letter-spacing: 1px; margin-bottom: 14px; }
  .receiver__station h2 { font-size: 15px; }
  .receiver__station p { font-size: 10px; }
  .receiver__station-meta { font-size: 8px; margin-top: 14px; gap: 12px; }
  .receiver__presets { gap: 6px; padding-top: 15px; margin-top: 16px; }
  .receiver__presets > span { flex-basis: 100%; margin-bottom: 4px; }
  .receiver__presets button { flex: 1; min-width: 48px; min-height: 36px; padding: 8px; }
  .home-aside { grid-template-columns: 1fr; gap: 14px; }
  .quick-tune, .today-schedule { padding: 20px; }
  .quick-tune h2 { font-size: 18px; }
  .quick-tune__list { margin: 12px 0 16px; }
  .home-stations .station-grid { grid-template-columns: 1fr; }
  .home-invitation { padding: 22px; align-items: flex-start; }
  .home-invitation__icon { width: 40px; height: 40px; }
  .home-invitation > div { flex: 1; min-width: 0; }
  .home-invitation h2 { font-size: 16px; line-height: 1.6; }
  .home-invitation > .btn { margin-left: 0; width: 100%; }
}
/* Keep the complete receiver inside the first viewport, including its controls. */
.home-listening { margin-bottom: 36px; }
.home-intro { margin: 0 0 20px; }
.home-intro h1 { font-size: clamp(25px, 2.6vw, 36px); margin-bottom: 9px; }
.home-intro .eyebrow { margin-bottom: 8px; }
.home-intro__description { font-size: 12px; }
.receiver { display: flex; flex-direction: column; min-height: 0; padding: 18px; }
.receiver__head { flex: 0 0 auto; padding-bottom: 13px; }
.receiver__body { flex: 1; min-height: 0; grid-template-rows: minmax(0, 1fr) auto; gap: 16px; }
.receiver__screen { min-height: 0; padding: 44px 22px; }
.receiver__frequency { font-size: clamp(52px, 10dvh, 88px); margin-bottom: 10px; }
.receiver__station h2 { font-size: 18px; }
.receiver__station p { font-size: 11px; }
.receiver__station-meta { margin-top: 12px; font-size: 9px; }
.receiver__controls { gap: 18px; }
.receiver__presets { flex: 0 0 auto; padding-top: 13px; margin-top: 14px; }
.home-console { min-height: 0; margin-bottom: 0; }
@media (min-width: 1101px) {
  .home-listening { height: calc(100dvh - var(--nav-height) - var(--page-block) * 2); display: grid; grid-template-rows: auto minmax(0, 1fr); gap: 20px; }
  .home-intro { margin: 0; }
  .home-aside { min-height: 0; gap: 14px; }
  .quick-tune { min-height: 0; padding: 20px; overflow-y: auto; }
  .quick-tune h2 { font-size: 18px; margin-top: 13px; }
  .quick-tune__list { margin: 12px 0 14px; }
  .quick-tune__item { padding: 10px 0; }
  .today-schedule { padding: 18px 20px; flex: 0 0 auto; max-height: 40%; overflow-y: auto; }
  .today-schedule__empty { margin: 14px 0; }
}
@media (min-width: 601px) and (max-width: 1100px) {
  .receiver { height: clamp(370px, calc(100dvh - 230px), 530px); }
}
@media (min-width: 1101px) and (max-height: 680px) {
  .home-listening { height: calc(100dvh - var(--nav-height) - var(--page-block) * 2); gap: 12px; }
  .home-intro h1 { font-size: 25px; margin-bottom: 5px; }
  .home-intro .eyebrow { font-size: 8px; margin-bottom: 4px; }
  .home-intro__description { font-size: 11px; }
  .home-intro__count { font-size: 27px; }
  .receiver { padding: 14px; }
  .receiver__head { padding-bottom: 9px; }
  .receiver__body { gap: 12px; }
  .receiver__screen { padding-top: 36px; padding-bottom: 36px; }
  .receiver__frequency { font-size: 54px; margin-bottom: 7px; }
  .receiver__station h2 { font-size: 16px; }
  .receiver__station p { font-size: 10px; }
  .receiver__station-meta { margin-top: 7px; font-size: 8px; }
  .receiver__screen-top { top: 12px; }
  .receiver__screen-foot { bottom: 10px; padding-top: 7px; }
  .receiver__presets { margin-top: 10px; padding-top: 10px; }
  .quick-tune h2 { margin-top: 10px; }
  .quick-tune__list { margin: 8px 0; }
  .quick-tune__item { padding: 8px 0; }
}
@media (max-width: 600px) {
  .home-intro { margin-bottom: 16px; }
  .home-intro h1 { font-size: 24px; line-height: 1.5; margin-bottom: 8px; }
  .home-intro__description { font-size: 10px; line-height: 1.8; }
  .receiver { height: clamp(364px, calc(100dvh - 255px), 490px); padding: 14px; }
  .receiver__screen { min-height: 0; padding: 40px 16px; }
  .receiver__frequency { font-size: clamp(48px, 8dvh, 66px); margin-bottom: 10px; }
  .receiver__station h2 { font-size: 14px; }
  .receiver__station p { font-size: 9px; }
  .receiver__station-meta { font-size: 7px; gap: 10px; margin-top: 10px; }
  .receiver__controls { gap: 8px 14px; }
  .receiver__presets { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; margin-top: 12px; padding-top: 10px; }
  .receiver__presets > span { grid-column: 1 / -1; margin-bottom: 0; font-size: 7px; }
  .receiver__presets button { min-width: 0; min-height: 30px; padding: 5px; font-size: 10px; }
  .receiver__listen { min-height: 36px; }
}
@media (max-width: 600px) {
  .home-intro h1 { font-size: clamp(17px, 4.7vw, 22px); line-height: 1.5; }
  .home-intro h1 .mobile-break { display: none; }
  .receiver { height: clamp(420px, calc(100dvh - 210px), 520px); }
  .receiver__body { gap: 12px; }
  .receiver__screen { padding-top: 35px; padding-bottom: 35px; }
  .receiver__screen-top { top: 14px; }
  .receiver__screen-foot { bottom: 12px; }
  .receiver__presets > span { display: none; }
  .receiver__presets { padding-top: 10px; margin-top: 10px; }
}
@media (max-width: 600px) and (max-height: 640px) {
  .home-intro .eyebrow, .home-intro__description { display: none; }
  .home-intro { margin-bottom: 10px; }
  .home-intro h1 { margin-bottom: 0; }
  .receiver__frequency { font-size: 44px; }
  .receiver__station-meta { margin-top: 7px; }
}
@media (max-width: 600px) {
  .receiver__screen { display: grid; grid-template-rows: auto minmax(44px, 1fr) auto auto auto; align-content: stretch; gap: 6px; padding: 12px 16px; }
  .receiver__screen-top, .receiver__screen-foot { position: relative !important; inset: auto; width: 100%; }
  .receiver__screen-top { font-size: 7px; }
  .receiver__screen-foot { padding-top: 7px; }
  .receiver__frequency { font-size: clamp(40px, 7dvh, 56px); margin: 0; align-self: center; }
  .receiver__station-meta { margin: 0; }
}
@media (max-width: 600px) and (max-height: 640px) {
  .receiver__station p { display: none; }
  .receiver__frequency { font-size: 40px; }
}
</style>
