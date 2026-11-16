<template>
  <div class="stations-page">
    <header class="directory-heading page-heading"><div><p class="eyebrow">EXPLORE THE AIRWAVES</p><h1>あなたの周波数を、見つけよう。</h1><p>音楽、雑談、気ままなオンエア。<br class="mobile-only" />気になる局を選んで、ふらっと受信。</p></div><button class="btn btn--primary" type="button" :aria-expanded="showCreate" aria-controls="create-station" @click="showCreate = !showCreate"><AppIcon :name="showCreate ? 'close' : 'plus'" />{{ showCreate ? '閉じる' : '放送局を開く' }}</button></header>

    <section v-if="showCreate" id="create-station" class="create-panel" aria-labelledby="create-title">
      <h2 id="create-title">小さなラジオ局を、ここから。</h2>
      <p>自由な周波数（{{ freeRangeText }}）で、あなたの放送をはじめましょう。<router-link to="/frequencies">周波数マップを見る</router-link></p>
      <div v-if="!auth.isLoggedIn" class="create-panel__login"><AppIcon name="mic" /><div><strong>開局にはログインが必要です</strong><p>アカウントを作ると、自分の放送局を運営できます。</p></div><router-link to="/login?redirect=/stations" class="btn btn--primary">ログイン / 登録</router-link></div>
      <form v-else @submit.prevent="createStation">
        <div v-if="availabilityError" class="form-error" role="alert">空き周波数を読み込めませんでした。<button class="text-button" type="button" @click="loadAvailable">再読み込み</button></div>
        <p v-else-if="availabilityLoading" role="status">空き周波数を確認中…</p>
        <p v-else-if="!available.length">現在、開局できる空き周波数がありません。</p>
        <div class="create-panel__grid">
          <label class="field"><span>周波数</span><select v-model="form.frequency" required :disabled="availabilityLoading || !available.length"><option v-for="f in available" :key="f" :value="f">{{ f.toFixed(1) }} MHz</option></select></label>
          <label class="field"><span>コールサイン（局名）</span><input v-model="form.callsign" required maxlength="100" placeholder="例：Midnight Tokyo" /></label>
        </div>
        <label class="field"><span>どんな放送をしますか？</span><input v-model="form.description" maxlength="500" placeholder="例：眠れない夜に聴く、ゆったりした音楽と雑談。" /></label>
        <label class="field"><span>AI DJのキャラクター（任意）</span><input v-model="form.ai_dj_prompt" maxlength="2000" placeholder="例：落ち着いた声で、夜に寄り添うDJ。" /></label>
        <p v-if="createError" class="form-error" role="alert">{{ createError }}</p>
        <button class="btn btn--primary" type="submit" :disabled="creating || !form.frequency || !form.callsign.trim() || availabilityLoading || availabilityError">{{ creating ? '開局しています…' : 'この周波数で開局する' }}<AppIcon name="arrow" /></button>
      </form>
    </section>

    <div class="directory-tools"><div class="directory-filters" aria-label="放送局を絞り込む"><button v-for="tab in filters" :key="tab.value" type="button" :class="{ 'is-active': filter === tab.value }" :aria-pressed="filter === tab.value" @click="filter = tab.value">{{ tab.label }}<span>{{ countFor(tab.value) }}</span></button></div><label class="directory-search"><AppIcon name="search" /><input v-model="search" type="search" placeholder="局名・周波数・キーワードで検索" aria-label="放送局を検索" /></label></div>
    <div class="directory-caption"><span aria-live="polite">{{ loading ? '放送局を読み込み中…' : `${filteredStations.length} 局の放送局` }}</span><router-link to="/frequencies" class="text-link">周波数マップ<AppIcon name="arrow" /></router-link></div>
    <section :aria-busy="loading" aria-label="放送局の一覧">
      <div v-if="loading" class="station-grid" role="status" aria-label="読み込み中"><div v-for="n in 8" :key="n" class="skeleton-card"></div></div>
      <div v-else-if="error" class="feedback-panel" role="alert"><AppIcon name="signal" /><p>{{ error }}</p><button class="btn btn--ghost" @click="loadStations">もう一度読み込む</button></div>
      <div v-else-if="!filteredStations.length" class="feedback-panel"><AppIcon :name="stations.length ? 'search' : 'radio'" /><h3>{{ stations.length ? 'その周波数は、まだ見つかりません。' : '最初のオンエアを待っています。' }}</h3><p>{{ stations.length ? '別のキーワードや条件で探してみてください。' : 'あなたの放送局を開いて、誰かの居場所をつくりませんか。' }}</p><button v-if="stations.length" class="btn btn--ghost" @click="search = ''; filter = 'all'">検索条件をクリア</button><button v-else class="btn btn--primary" @click="showCreate = true">放送局を開く</button></div>
      <div v-else class="station-grid"><StationCard v-for="station in filteredStations" :key="station.id" :station="station" :index="stations.indexOf(station)" /></div>
    </section>
    <SiteFooter />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import { useStations } from '../composables/useStations'
import AppIcon from '../components/AppIcon.vue'
import StationCard from '../components/StationCard.vue'
import SiteFooter from '../components/SiteFooter.vue'

const router = useRouter()
const auth = useAuthStore()
const { stations, loading, error, loadStations } = useStations()
const search = ref('')
const filter = ref('all')
const filters = [{ value: 'all', label: 'すべて' }, { value: 'live', label: 'オンエア中' }, { value: 'bot', label: '自動DJ' }]
function matches(station, value) { return value === 'all' || (value === 'live' ? station.is_live : station.is_bot) }
function countFor(value) { return stations.value.filter(station => matches(station, value)).length }
const filteredStations = computed(() => {
  const query = search.value.normalize('NFKC').trim().toLocaleLowerCase('ja-JP')
  return stations.value.filter(station => matches(station, filter.value) && (!query || `${station.callsign} ${station.description || ''} ${station.frequency.toFixed(1)} ${station.owner_username || ''}`.normalize('NFKC').toLocaleLowerCase('ja-JP').includes(query)))
})
const available = ref([])
const bands = ref([])
const showCreate = ref(false)
const creating = ref(false)
const createError = ref('')
const availabilityLoading = ref(false)
const availabilityError = ref(false)
const form = reactive({ frequency: null, callsign: '', description: '', ai_dj_prompt: '' })
const freeRangeText = computed(() => bands.value.filter(b => !b.dedicated).map(b => `${b.min.toFixed(1)}〜${b.max.toFixed(1)}MHz`).join(' と ') || '80.0〜89.0MHz')
async function loadAvailable() {
  availabilityLoading.value = true
  availabilityError.value = false
  try {
    const data = await api('/stations/available')
    available.value = data.available || []
    bands.value = data.bands || []
    if (!available.value.includes(form.frequency)) form.frequency = available.value[0] ?? null
  } catch (_) { availabilityError.value = true }
  finally { availabilityLoading.value = false }
}
async function createStation() {
  if (creating.value || !auth.isLoggedIn || !form.callsign.trim() || !form.frequency) return
  createError.value = ''
  creating.value = true
  try {
    const result = await api('/stations', { method: 'POST', body: JSON.stringify({ ...form, callsign: form.callsign.trim(), frequency: Number(form.frequency) }) })
    await router.push(`/station/${result.station.id}`)
  } catch (err) { createError.value = err.message }
  finally { creating.value = false }
}
watch(showCreate, value => { if (value) loadAvailable() })
onMounted(loadStations)
</script>
<style scoped>
.stations-page { flex-shrink: 0; }
.directory-heading { display: flex; justify-content: space-between; gap: 30px; align-items: center; margin: 8px 0 32px; }
.directory-heading h1 { margin: 0 0 16px; font-size: clamp(23px, 2.8vw, 35px); font-weight: 650; letter-spacing: -.04em; line-height: 1.5; }
.directory-heading p:last-child { color: var(--text-dim); font-size: 12px; line-height: 1.9; margin: 0; }
.directory-heading > .btn { flex-shrink: 0; }
.directory-tools { display: flex; justify-content: space-between; align-items: center; gap: 24px; border-bottom: 1px solid var(--line); padding-bottom: 20px; }
.directory-filters { display: flex; gap: 7px; }
.directory-filters button { display: flex; align-items: center; gap: 9px; padding: 10px 14px; border: 1px solid transparent; border-radius: 7px; background: transparent; color: var(--text-dim); font-size: 12px; white-space: nowrap; }
.directory-filters button span { color: var(--faint); font-size: 10px; }
.directory-filters button:hover { color: var(--green); }
.directory-filters button.is-active { border-color: #d4d4d438; color: var(--green); background: #d4d4d40c; }
.directory-search { display: flex; align-items: center; gap: 9px; padding: 9px 13px; background: var(--panel); border: 1px solid var(--line); border-radius: 7px; width: 320px; color: var(--faint); }
.directory-search:focus-within { border-color: var(--green); }
.directory-search .app-icon { width: 17px; height: 17px; }
.directory-search input { width: 100%; color: var(--text); background: transparent; border: 0; outline: 0; font-size: 11px; min-height: 22px; }
.directory-search input::placeholder { color: var(--faint); }
.directory-caption { display: flex; align-items: center; justify-content: space-between; padding: 20px 0; color: var(--faint); font-size: 11px; }
.directory-caption .text-link { font-size: 11px; }
.create-panel { border: 1px solid var(--line-strong); background: var(--panel); border-radius: 12px; padding: 28px; margin-bottom: 28px; }
.create-panel h2 { margin: 0 0 10px; font-size: 20px; }
.create-panel > p { font-size: 12px; color: var(--text-dim); line-height: 1.9; margin: 0 0 24px; }
.create-panel > p a { margin-left: 10px; }
.create-panel__login { display: flex; align-items: center; gap: 18px; background: var(--panel-deep); padding: 22px; border-radius: 9px; }
.create-panel__login > .app-icon { color: var(--green); width: 28px; height: 28px; }
.create-panel__login strong { font-size: 13px; }
.create-panel__login p { margin: 8px 0 0; color: var(--text-dim); font-size: 12px; }
.create-panel__login > .btn { margin-left: auto; white-space: nowrap; }
.create-panel__grid { display: grid; grid-template-columns: 1fr 2fr; gap: 18px; }
.field { display: flex; flex-direction: column; gap: 9px; margin-bottom: 20px; }
.field span { color: var(--text-dim); font-size: 12px; }
.field :is(input, select) { border: 1px solid var(--line-strong); border-radius: 7px; background: var(--panel-deep); color: var(--text); padding: 12px; width: 100%; }
.form-error { color: var(--red); font-size: 12px; line-height: 1.8; }
.text-button { background: none; color: var(--green); border: 0; font-size: inherit; text-decoration: underline; }
.mobile-only { display: none; }
@media (max-width: 820px) { .directory-tools { align-items: stretch; flex-direction: column; gap: 18px; } .directory-search { width: 100%; } }
@media (max-width: 520px) {
  .directory-heading { flex-direction: column; align-items: flex-start; gap: 20px; }
  .directory-heading h1 { font-size: 23px; }
  .directory-heading .eyebrow { font-size: 8px; }
  .mobile-only { display: block; }
  .directory-filters { gap: 3px; }
  .directory-filters button { padding: 10px; gap: 6px; font-size: 11px; }
  .create-panel { padding: 20px; }
  .create-panel__login { flex-wrap: wrap; padding: 16px; }
  .create-panel__login > div { flex: 1; min-width: 150px; }
  .create-panel__login > .btn { width: 100%; }
  .create-panel__grid { grid-template-columns: 1fr; gap: 0; }
}
</style>
