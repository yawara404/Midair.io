<template>
  <div class="login-page">
    <section class="login-story" aria-label="Midair.ioについて"><p class="eyebrow">YOUR PLACE ON THE AIR.</p><h1>聴く人から、<br />届ける人へ。</h1><p>お気に入りの局を見つけて、音楽や会話に出会う。<br />いつかは、自分の周波数から誰かに届ける。</p><div class="login-story__features"><span><AppIcon name="headphones" />お気に入りの放送局を保存</span><span><AppIcon name="radio" />自分だけのラジオ局を開局</span><span><AppIcon name="mic" />AI DJといっしょにオンエア</span></div><router-link to="/" class="text-link">まずは登録せずに聴いてみる<AppIcon name="arrow" /></router-link></section>
    <section class="login__card" aria-labelledby="login-title">
      <span class="login__mark"><AppIcon name="radio" /></span><p class="eyebrow">WELCOME TO MIDAIR</p>
      <h2 id="login-title">{{ isRegister ? 'あなたのアカウントをつくる' : 'おかえりなさい。' }}</h2>
      <p class="login__sub">{{ isRegister ? '小さなラジオのある日常を、ここから。' : 'いつもの周波数が、あなたを待っています。' }}</p>
      <form @submit.prevent="submit">
        <label v-if="isRegister" class="field"><span>ユーザー名</span><input v-model="username" name="username" type="text" required maxlength="100" autocomplete="username" placeholder="ラジオネームを入力" /></label>
        <label class="field"><span>{{ isRegister ? 'メールアドレス' : 'メールアドレス / ユーザー名' }}</span><input v-model="email" name="email" :type="isRegister ? 'email' : 'text'" required :autocomplete="isRegister ? 'email' : 'username'" placeholder="you@example.com" :aria-describedby="error ? 'login-error' : undefined" /></label>
        <label class="field"><span>パスワード</span><div class="password-field"><input v-model="password" name="password" :type="showPassword ? 'text' : 'password'" required :minlength="isRegister ? 6 : undefined" :autocomplete="isRegister ? 'new-password' : 'current-password'" :placeholder="isRegister ? '6文字以上で入力' : 'パスワードを入力'" :aria-describedby="error ? 'login-error' : undefined" /><button type="button" :aria-label="showPassword ? 'パスワードを隠す' : 'パスワードを表示'" :aria-pressed="showPassword" @click="showPassword = !showPassword">{{ showPassword ? '隠す' : '表示' }}</button></div></label>
        <p v-if="error" id="login-error" class="login__error" role="alert">{{ error }}</p>
        <button class="btn btn--primary login__submit" type="submit" :disabled="busy">{{ busy ? '処理中…' : isRegister ? 'アカウントを作成' : 'ログイン' }}<AppIcon name="arrow" /></button>
      </form>
      <div class="login__divider"><span>または</span></div>
      <a class="btn btn--ghost login__discord" :href="discordUrl">Discordでログイン</a>
      <p class="login__switch">{{ isRegister ? 'アカウントをお持ちの方は' : 'はじめての方は' }}<button type="button" :disabled="busy" @click="toggleMode">{{ isRegister ? 'ログイン' : '新規登録' }}</button></p>
      <p class="login__terms"><router-link to="/terms">利用規約</router-link>と<router-link to="/privacy">プライバシーポリシー</router-link>をご確認ください。</p>
    </section>
  </div>
</template>
<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, discordLoginUrl } from '../api'
import { useAuthStore } from '../stores/auth'
import AppIcon from '../components/AppIcon.vue'
const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const isRegister = ref(false)
const username = ref('')
const email = ref('')
const password = ref('')
const showPassword = ref(false)
const error = ref('')
const busy = ref(false)
const destination = computed(() => {
  const target = route.query.redirect
  return typeof target === 'string' && target.startsWith('/') && !target.startsWith('//') && !target.includes('\\') && !target.startsWith('/login') ? target : '/stations'
})
const discordUrl = computed(() => discordLoginUrl(new URL(router.resolve(destination.value).href, location.href).href))
function toggleMode() { isRegister.value = !isRegister.value; error.value = ''; password.value = ''; showPassword.value = false }
async function submit() {
  if (busy.value) return
  error.value = ''
  busy.value = true
  try {
    const data = isRegister.value ? { username: username.value.trim(), email: email.value.trim(), password: password.value } : { email: email.value.trim(), password: password.value }
    const result = await api(isRegister.value ? '/auth/register' : '/auth/login', { method: 'POST', body: JSON.stringify(data) })
    auth.setAuth(result.access_token, result.user)
    await router.replace(destination.value)
  } catch (err) { error.value = err.message }
  finally { busy.value = false }
}
</script>
<style scoped>
.login-page { display: grid; grid-template-columns: 1fr 440px; gap: 80px; max-width: 1050px; align-items: center; margin: 0 auto; padding: 0; flex-shrink: 0; }
.login-story h1 { font-size: clamp(30px, 4vw, 48px); font-weight: 650; letter-spacing: -.04em; line-height: 1.65; margin: 22px 0; }
.login-story > p:not(.eyebrow) { font-size: 12px; color: var(--text-dim); line-height: 2.1; }
.login-story__features { display: grid; gap: 22px; margin: 32px 0 42px; }
.login-story__features span { display: flex; align-items: center; gap: 14px; color: var(--text-dim); font-size: 12px; }
.login-story__features .app-icon { color: var(--green); width: 19px; height: 19px; }
.login__card { padding: 36px; border: 1px solid var(--line); background: var(--panel); border-radius: 14px; }
.login__mark { display: grid; place-items: center; width: 42px; height: 42px; background: var(--green); border-radius: 11px; color: #191919; margin-bottom: 28px; }
.login__mark .app-icon { width: 27px; height: 27px; }
.login__card .eyebrow { font-size: 8px; margin-bottom: 14px; }
.login__card h2 { font-size: 22px; line-height: 1.5; margin: 0 0 10px; font-weight: 600; }
.login__sub { color: var(--text-dim); font-size: 11px; line-height: 1.8; margin: 0 0 28px; }
.field { display: flex; flex-direction: column; gap: 9px; margin-bottom: 20px; }
.field > span { color: var(--text-dim); font-size: 11px; }
.field input { width: 100%; padding: 12px 14px; color: var(--text); background: var(--panel-deep); border: 1px solid var(--line-strong); border-radius: 7px; font-size: 12px; }
.field input::placeholder { color: var(--faint); }
.password-field { position: relative; }
.password-field input { padding-right: 55px; }
.password-field button { position: absolute; right: 3px; top: 3px; bottom: 3px; padding: 8px 10px; border: 0; background: transparent; color: var(--text-dim); font-size: 10px; }
.login__error { color: var(--red); font-size: 12px; line-height: 1.8; margin: 0 0 16px; }
.login__submit, .login__discord { width: 100%; min-height: 44px; }
.login__submit { justify-content: space-between; padding-left: 18px; padding-right: 18px; }
.login__submit .app-icon { width: 17px; }
.login__divider { display: flex; align-items: center; gap: 12px; margin: 22px 0; font-size: 9px; color: var(--faint); }
.login__divider::before, .login__divider::after { content: ''; flex: 1; height: 1px; background: var(--line); }
.login__switch { font-size: 11px; color: var(--text-dim); text-align: center; margin: 24px 0; }
.login__switch button { background: none; border: 0; color: var(--green); font-size: 11px; margin-left: 6px; padding: 5px; }
.login__terms { border-top: 1px solid var(--line); margin: 0; padding-top: 18px; font-size: 9px; color: var(--faint); line-height: 1.9; text-align: center; }
.login__terms a { color: var(--text-dim); }
@media (max-width: 900px) { .login-page { gap: 35px; grid-template-columns: 1fr 390px; } .login__card { padding: 28px; } }
@media (max-width: 740px) { .login-page { display: flex; flex-direction: column-reverse; max-width: 440px; padding: 8px 0; gap: 36px; } .login__card { width: 100%; } .login-story { width: 100%; padding: 8px; } .login-story h1 { font-size: 28px; } .login-story__features { gap: 16px; margin: 24px 0; } }
</style>
