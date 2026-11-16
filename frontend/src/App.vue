<template>
  <div class="app-shell">
    <a class="skip-link" href="#main-content">コンテンツへスキップ</a>
    <header class="app-nav">
      <!-- モバイル用ハンバーガーボタン（左上） -->
      <button
        class="app-nav__burger"
        :class="{ 'is-open': menuOpen }"
        type="button"
        aria-label="メニュー"
        aria-controls="main-navigation"
        :aria-expanded="menuOpen ? 'true' : 'false'"
        @click.stop="menuOpen = !menuOpen"
      >
        <span></span><span></span><span></span>
      </button>

      <router-link to="/" class="app-nav__brand" aria-label="Midair.io ホーム"><span class="brand-mark"><AppIcon name="radio" /></span>Midair<span class="brand-suffix">.io</span></router-link>

      <nav id="main-navigation" aria-label="メインナビゲーション" class="app-nav__links" :class="{ 'is-open': menuOpen }" @click="menuOpen = false">
        <router-link to="/" class="app-nav__home"><AppIcon name="home" />ホーム</router-link>
        <router-link to="/stations"><AppIcon name="compass" />周波数を探す</router-link>
        <router-link to="/frequencies"><AppIcon name="radio" />周波数マップ</router-link>
        <router-link to="/timetable"><AppIcon name="calendar" />番組表</router-link>
        <router-link to="/studio"><AppIcon name="mic" />スタジオ</router-link>
        <router-link v-if="auth.isLoggedIn" to="/profile" class="app-nav__profile">マイページ</router-link>
        <router-link v-if="auth.isAdmin" to="/admin" class="app-nav__admin">管理</router-link>
      </nav>
      <div class="app-nav__auth">
        <template v-if="auth.isLoggedIn">
          <router-link to="/profile" class="app-nav__user" title="マイページ">
            {{ auth.user?.username || 'マイページ' }}
          </router-link>
          <button class="btn btn--ghost" @click="auth.logout()">ログアウト</button>
        </template>
        <router-link v-else to="/login" class="btn btn--ghost">ログイン</router-link>
      </div>

      <!-- ヘルプメニュー（右上） -->
      <div class="app-nav__help" :class="{ 'is-open': helpOpen }">
        <button
          class="app-nav__help-btn"
          type="button"
          aria-label="ヘルプ"
          :aria-expanded="helpOpen ? 'true' : 'false'"
          title="ヘルプ"
          @click.stop="helpOpen = !helpOpen"
        >?</button>
        <div v-if="helpOpen" class="help" @click.stop>
          <div class="help__head">
            <span>ヘルプ</span>
            <button class="help__close" type="button" aria-label="閉じる" @click="helpOpen = false">✕</button>
          </div>

          <div class="help__body">
            <section class="help__sec">
              <h4>アプリとして使う</h4>
              <p v-if="appInstalled" class="pwa-install-note">インストール済みのアプリで利用中です。</p>
              <template v-else>
                <button v-if="installPrompt" class="btn btn--primary" type="button" @click="installApp">Midair.ioをインストール</button>
                <p class="pwa-install-note">iPhone・iPadではSafariの共有メニューから「ホーム画面に追加」。PCやAndroidではブラウザの「アプリをインストール」から追加できます。</p>
              </template>
            </section>
            <section class="help__sec">
              <h4>はじめかた</h4>
              <ul>
                <li><b>ホーム</b>：周波数ダイヤルで局を選ぶ（±0.1は長押しで連続調整）</li>
                <li><b>掲示板へ</b>：選んだ局のチャットに参加（匿名OK）</li>
                <li><b>周波数マップ</b>：空きスロットの確認・開局・予約・専用局の申請</li>
                <li><b>プリセット局</b>（開局周波数・リクエスト天国・語り部の部屋・アーカイブ見本局・Miaちゃん・自動DJ局）は<b>常時ON AIR</b>。停波しないので、いつ合わせても砂嵐（またはDJの声）が聞こえます</li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>周波数は2つのエリアに分かれています</h4>
              <ul>
                <li>
                  <b>専用局帯（{{ dedicatedText }}）</b>：
                  24時間常設の専用局の申請専用。一般の開局・時間枠予約はできません
                </li>
                <li>
                  <b>自由な周波数（{{ freeText }}）</b>：
                  誰でも自由に開局・時間枠予約できる一般エリア。専用局は作れません
                </li>
                <li>ダイヤルの位置は OSD に <b>DEDICATED AREA / FREE AREA</b> として表示されます</li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>DJと話す</h4>
              <ul>
                <li>DJは「<b>DJさん</b>」「<b>hey DJ</b>」と呼びかけたときだけ返事します（大文字小文字・全角半角は問いません）</li>
                <li>「<b>DJを呼ぶ</b>」ボタンでも呼べます</li>
                <li>「<b>DJを呼ぶ</b>」を押すと<b>モーダル</b>が開きます。呼ぶと<b>しばらく（既定10分）DJが滞在</b>して独り口も話し、呼ばれないまま時間が過ぎると<b>自動退出</b>して黙ります（自動DJ局は常時おしゃべり）。滞在時間はモーダル（または掲示板の <b>🎙 DJ設定</b>）から 5分/10分/15分/30分/60分/退出しない に変更できます（開局者・管理者のみ）</li>
                <li>無言の時間が続くと、DJが<b>約2分おきに独り口</b>を話します（<b>今流れている曲</b>に連動して内容が変わります）</li>
                <li>AIチャットbotの「Miaちゃん」局（88.0MHz）は呼びかけなしでも返信します</li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>DJ（パーソナリティ）の使い方</h4>
              <ul>
                <li>
                  <b>開局</b>：「周波数を探す」→「＋ 開局する」で空き周波数（自由な周波数 {{ freeText }}）を選び、
                  コールサイン・放送方針・AI DJキャラクターを設定します
                </li>
                <li>
                  <b>スタジオ</b>：局の編集／BGM切替（YouTube URL）／ミュート／ON AIR・OFF AIR／廃局／番組表の追加
                </li>
                <li>
                  <b>AI DJの設定</b>：スタジオの「AI DJ」チェックで有効・無効、キャラクター設定で口調や呼び方を指定
                  （例: 落ち着いた低音の深夜DJ）。設定は返信・曲コメント・曲紹介に反映されます
                </li>
                <li>
                  <b>呼びかけ必須</b>：リスナーが「DJさん」「hey DJ」と呼んだときだけ返事します
                  （「DJを呼ぶ」ボタンも可）。無言の時間が続いたときは<b>約2分おきに独り口</b>を話します
                </li>
                <li>
                  <b>曲に連動</b>：DJの独り口は<b>今流れている曲</b>に触れます（BGMを切り替えると内容も変わります）
                </li>
                <li>
                  <b>リクエスト</b>：「抽選」で曲を候補に追加できます。曲が終わるごとに候補から1曲を抽選します。
                  候補がないときは自動DJや専用局の通常選曲を使います。スタジオのBGM切替は放送者の操作です
                </li>
                <li>
                  <b>24時間流すには</b>：{{ autoOffText }}で自動停波するため、
                  常設したい場合は専用局（{{ dedicatedText }}）を申請してください（専用局は自動停波の対象外）
                </li>
                <li>
                  <b>おまかせで流す</b>：プリセット局「DJ BOT」（84.0MHz）／「Vocaloid BOT」（85.0MHz）が
                  24時間ランダム選曲でオンエアしています（登録不要・そのまま聴けます）
                </li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>放送のルール</h4>
              <ul>
                <li>
                  <b>切り忘れ対策</b>：{{ autoOffText }}で自動停波します
                  （専用局・自動DJ局・番組枠は対象外）
                </li>
                <li>停波（OFF AIR）のスロットは砂嵐表示。周波数は廃局するまで確保されます</li>
                <li>停波の前に放送内で予告が流れます</li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>主な機能</h4>
              <ul>
                <li><b>周波数を探す</b>：局の一覧。空き周波数（自由な周波数）で開局できます</li>
                <li><b>番組表</b>：日別の番組予定（EPG）。開始/終了で自動 ON AIR・停波</li>
                <li><b>スタジオ</b>：自分の局の編集・BGM・AI DJ・番組管理</li>
                <li><b>マイページ</b>：右上のユーザー名から。局管理・曲のログ</li>
                <li><b>専用局</b>：周波数マップ内の申請フォームから（専用局帯のみ・24時間常設）</li>
              </ul>
            </section>
            <section class="help__sec">
              <h4>権限について</h4>
              <ul>
                <li>リスナー：チャット・リクエスト・専用局の申請</li>
                <li>パーソナリティ：開局した局の運営（BGM切替・ON AIR/停波・モデレーション）</li>
                <li>専用局マスター：承認された専用局の運営</li>
                <li>管理者：専用局申請の審査（管理メニュー）</li>
              </ul>
            </section>
            <p class="help__foot">Midair.io — 深夜ラジオのアジト</p>
          </div>
        </div>
      </div>
    </header>
    <main id="main-content" tabindex="-1" class="app-main" :class="{ 'app-main--station': route.path.startsWith('/station/'), 'app-main--home': ['/', '/about', '/privacy', '/terms', '/sitemap'].includes(route.path) }">
      <div v-if="appError" class="app-crash">
        <h3>画面の読み込み中にエラーが発生しました</h3>
        <p>{{ appError.message || '予期せぬエラーが発生しました' }}</p>
        <div class="app-crash__actions">
          <button class="btn btn--primary" type="button" @click="reloadApp">
            再読み込み
          </button>
          <router-link to="/" class="btn btn--ghost" @click="appError = null">
            ホームに戻る
          </router-link>
        </div>
      </div>
      <router-view v-else />
    </main>

    <!-- 操作の結果を伝える通知（右下・数秒で消える／タップでも閉じる） -->
    <ToastHost />
  </div>
</template>

<script setup>
import { onMounted, onBeforeUnmount, ref, computed, watch, onErrorCaptured } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { api } from './api'
import ToastHost from './components/ToastHost.vue'
import AppIcon from './components/AppIcon.vue'
import { installPrompt, appInstalled, installApp } from './pwa'

const auth = useAuthStore()
const route = useRoute()
const appError = ref(null)

onErrorCaptured((err) => {
  console.error('[Midair.io App Error Captured]', err)
  appError.value = err
  return false
})

function reloadApp() {
  appError.value = null
  window.location.reload()
}
// モバイルのハンバーガーメニュー開閉
const menuOpen = ref(false)
// ヘルプメニュー開閉
const helpOpen = ref(false)

// ヘルプに載せる周波数帯・切り忘れ対策の設定（/api/bands から取得。失敗時は既定値を表示）
const BANDS_FALLBACK = {
  bands: [
    { key: 'dedicated', dedicated: true, min: 76.0, max: 79.9 },
    { key: 'free', dedicated: false, min: 80.0, max: 89.0 },
  ],
  auto_off: { after_minutes: 360, idle_minutes: 120, notice_minutes: 5 },
}
const bandInfo = ref(BANDS_FALLBACK)

function rangeText(bands) {
  if (!bands.length) return '—'
  return bands.map((b) => `${b.min.toFixed(1)}〜${b.max.toFixed(1)}MHz`).join(' と ')
}

function minutesText(minutes) {
  if (minutes >= 60 && minutes % 60 === 0) return `${minutes / 60}時間`
  return `${minutes}分`
}

const dedicatedText = computed(() =>
  rangeText(bandInfo.value.bands.filter((b) => b.dedicated))
)
const freeText = computed(() =>
  rangeText(bandInfo.value.bands.filter((b) => !b.dedicated))
)
// 「ON AIR から6時間、または無人（リスナー0人）のまま2時間」形式
const autoOffText = computed(() => {
  const cfg = bandInfo.value.auto_off || {}
  const parts = []
  if (cfg.after_minutes > 0) parts.push(`ON AIR から${minutesText(cfg.after_minutes)}`)
  if (cfg.idle_minutes > 0) parts.push(`無人（リスナー0人）のまま${minutesText(cfg.idle_minutes)}`)
  if (!parts.length) return '放置された放送は停波しません（自動停波は無効）'
  return parts.join('、または ')
})

// 遷移したら閉じる
watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
    helpOpen.value = false
  }
)

// メニュー外をクリックしたら閉じる
function onDocClick(e) {
  const nav = document.querySelector('.app-nav')
  if (nav && !nav.contains(e.target)) menuOpen.value = false
  const help = document.querySelector('.app-nav__help')
  if (help && !help.contains(e.target)) helpOpen.value = false
}
watch([menuOpen, helpOpen], ([m, h]) => {
  if (m || h) document.addEventListener('click', onDocClick, true)
  else document.removeEventListener('click', onDocClick, true)
})
function onEscape(e) {
  if (e.key === 'Escape') { menuOpen.value = false; helpOpen.value = false }
}
onMounted(() => document.addEventListener('keydown', onEscape))
onBeforeUnmount(() => {
  document.removeEventListener('click', onDocClick, true)
  document.removeEventListener('keydown', onEscape)
})

onMounted(async () => {
  await auth.hydrateFromUrl()
  // 保存済みトークンだけある状態でもユーザー情報を読み込む
  await auth.ensureUser()
  // ヘルプに載せる帯域・切り忘れ対策の設定（失敗時は既定値のまま）
  try {
    const res = await api('/bands')
    if (res && res.bands) {
      bandInfo.value = {
        bands: res.bands,
        auto_off: res.auto_off || BANDS_FALLBACK.auto_off,
      }
    }
  } catch (e) {
    /* 既定値で表示する */
  }
})
</script>

<style src="./styles/theme.css"></style>
