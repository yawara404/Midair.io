import { defineStore } from 'pinia'
import { ref } from 'vue'

const STORAGE_KEY = 'midair_song_favorites'

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch (e) {
    return []
  }
}

function saveToStorage(list) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list))
  } catch (e) {}
}

export const useSongFavoritesStore = defineStore('songFavorites', () => {
  const favorites = ref(loadFromStorage())

  function isFavorite(videoId) {
    if (!videoId) return false
    return favorites.value.some((f) => f.videoId === videoId)
  }

  function addSong({ videoId, title, author }) {
    if (!videoId) return
    if (isFavorite(videoId)) return
    const item = {
      videoId,
      title: title || videoId,
      author: author || '',
      addedAt: new Date().toISOString(),
    }
    favorites.value = [item, ...favorites.value].slice(0, 200)
    saveToStorage(favorites.value)
  }

  function removeSong(videoId) {
    if (!videoId) return
    favorites.value = favorites.value.filter((f) => f.videoId !== videoId)
    saveToStorage(favorites.value)
  }

  function toggleFavorite(song) {
    if (!song || !song.videoId) return false
    if (isFavorite(song.videoId)) {
      removeSong(song.videoId)
      return false
    } else {
      addSong(song)
      return true
    }
  }

  return {
    favorites,
    isFavorite,
    addSong,
    removeSong,
    toggleFavorite,
  }
})
