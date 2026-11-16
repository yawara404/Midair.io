import { ref } from 'vue'

export const installPrompt = ref(null)
export const appInstalled = ref(false)

export function initPwa() {
  if (__STANDALONE__ || !import.meta.env.PROD || !window.isSecureContext) return
  appInstalled.value = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault()
    if (!appInstalled.value) installPrompt.value = event
  })
  window.addEventListener('appinstalled', () => {
    appInstalled.value = true
    installPrompt.value = null
  })
  if ('serviceWorker' in navigator) {
    const register = () => navigator.serviceWorker.register(`${import.meta.env.BASE_URL}sw.js?v=${__PWA_BUILD__}`, {
      scope: import.meta.env.BASE_URL,
      updateViaCache: 'none',
    }).catch(error => console.warn('[Midair PWA]', error))
    if (document.readyState === 'complete') register()
    else window.addEventListener('load', register, { once: true })
  }
}

export async function installApp() {
  const prompt = installPrompt.value
  if (!prompt) return
  installPrompt.value = null
  await prompt.prompt()
  await prompt.userChoice
}
