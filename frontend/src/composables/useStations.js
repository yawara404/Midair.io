import { ref } from 'vue'
import { api } from '../api'

// Keep station loading independent of optional data (such as the timetable).
export function useStations() {
  const stations = ref([])
  const loading = ref(true)
  const error = ref('')
  let request = null
  async function loadStations() {
    if (request) return request
    loading.value = true
    error.value = ''
    request = (async () => {
      try {
        const data = await api('/stations')
        stations.value = data.stations || []
      } catch (_) {
        error.value = '放送局を読み込めませんでした。通信環境を確認して、もう一度お試しください。'
      } finally {
        loading.value = false
        request = null
      }
    })()
    return request
  }
  return { stations, loading, error, loadStations }
}
