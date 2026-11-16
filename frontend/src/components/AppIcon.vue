<template>
  <svg class="app-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path v-for="(path, i) in paths[name] || paths.radio" :key="i" :d="path" />
  </svg>
</template>
<script setup>
defineProps({ name: { type: String, default: 'radio' } })
const paths = {
  radio: ['M4 8h16v12H4z', 'M5 8 17 3', 'M8 12h.01', 'M8 16h.01', 'M12 12h5', 'M12 16h5'],
  home: ['m3 10 9-7 9 7', 'M5 9v12h5v-7h4v7h5V9'],
  compass: ['M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0', 'm16 8-3 5-5 3 3-5z'],
  calendar: ['M4 5h16v16H4z', 'M8 3v4', 'M16 3v4', 'M4 10h16', 'M8 14h2', 'M14 14h2'],
  mic: ['M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z', 'M5 10v2a7 7 0 0 0 14 0v-2', 'M12 19v3', 'M8 22h8'],
  arrow: ['M4 12h16', 'm14 6 6 6-6 6'],
  play: ['m9 5 11 7-11 7z'],
  headphones: ['M3 14v-3a9 9 0 0 1 18 0v3', 'M3 12h4v9H3z', 'M17 12h4v9h-4z'],
  search: ['M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0', 'm15 15 6 6'],
  music: ['M9 18V5l11-2v13', 'M9 5v5l11-2', 'M9 18a3 3 0 1 1-3-3c2 0 3 1 3 3', 'M20 16a3 3 0 1 1-3-3c2 0 3 1 3 3'],
  message: ['M21 4H3v14h4v4l5-4h9z', 'M7 9h10', 'M7 13h6'],
  signal: ['M5 16v4', 'M10 12v8', 'M15 8v12', 'M20 4v16'],
  clock: ['M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0', 'M12 7v5l3 2'],
  plus: ['M12 5v14', 'M5 12h14'],
  close: ['m6 6 12 12', 'M6 18 18 6'],
}
</script>
