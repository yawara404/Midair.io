<template>
  <router-link :to="`/station/${station.id}`" class="frequency-card" :style="{ '--station-accent': accents[index % accents.length] }">
    <div class="frequency-card__art" aria-hidden="true">
      <span class="frequency-card__orbit"></span><span class="frequency-card__orbit frequency-card__orbit--inner"></span>
      <AppIcon :name="station.is_bot ? 'music' : station.ai_dj_enabled ? 'mic' : 'radio'" />
      <span class="frequency-card__dial">{{ station.frequency.toFixed(1) }}<small>FM</small></span>
    </div>
    <div class="frequency-card__body">
      <div class="frequency-card__tags"><span class="live-label" :class="{ 'live-label--off': !station.is_live }"><i></i>{{ station.is_live ? 'ON AIR' : 'OFF AIR' }}</span><span>{{ station.is_bot ? 'AUTO DJ' : station.is_dedicated ? '専用局' : 'RADIO' }}</span></div>
      <h3>{{ station.callsign }}</h3>
      <p>{{ station.description || '周波数を合わせて、放送局をのぞいてみよう。' }}</p>
      <div class="frequency-card__foot"><span><AppIcon name="headphones" />{{ station.listener_count || 0 }} 人が受信中</span><span class="frequency-card__play"><AppIcon name="play" /></span></div>
    </div>
  </router-link>
</template>
<script setup>
import AppIcon from './AppIcon.vue'
defineProps({ station: { type: Object, required: true }, index: { type: Number, default: 0 } })
const accents = ['#e0e0e0', '#bdbdbd', '#c9c9c9', '#ababab']
</script>
<style scoped>
.frequency-card { display: block; overflow: hidden; border: 1px solid var(--line); background: var(--panel); border-radius: 5px; color: var(--text); text-decoration: none; transition: transform .2s, border-color .2s; min-width: 0; }
.frequency-card:hover { transform: translateY(-4px); border-color: var(--station-accent); }
.frequency-card__art { height: clamp(96px, 14dvh, 120px); position: relative; overflow: hidden; display: flex; align-items: center; padding: 20px; background: color-mix(in srgb, var(--station-accent) 9%, #161616); color: var(--station-accent); }
.frequency-card__art > .app-icon { width: 30px; height: 30px; position: relative; }
.frequency-card__orbit { position: absolute; width: 260px; height: 260px; border: 1px solid currentColor; opacity: .12; border-radius: 50%; right: -74px; top: -59px; }
.frequency-card__orbit--inner { width: 190px; height: 190px; right: -39px; top: -24px; }
.frequency-card__dial { position: absolute; right: 20px; bottom: 16px; font-size: 32px; font-weight: 500; letter-spacing: -2px; font-variant-numeric: tabular-nums; }
.frequency-card__dial small { margin-left: 6px; font-size: 10px; letter-spacing: 1px; }
.frequency-card__body { padding: 18px; }
.frequency-card__tags { display: flex; justify-content: space-between; align-items: center; color: var(--text-dim); font-size: 9px; letter-spacing: 1px; }
.frequency-card h3 { font-size: 15px; margin: 10px 0 7px; line-height: 1.5; overflow-wrap: anywhere; }
.frequency-card p { font-size: 12px; color: var(--text-dim); line-height: 1.8; margin: 0; height: 42px; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.frequency-card__foot { border-top: 1px solid var(--line); margin-top: 14px; padding-top: 12px; display: flex; justify-content: space-between; align-items: center; }
.frequency-card__foot > span:first-child { display: flex; align-items: center; gap: 7px; font-size: 11px; color: var(--text-dim); }
.frequency-card__foot .app-icon { width: 15px; height: 15px; }
.frequency-card__play { width: 30px; height: 30px; border: 1px solid var(--line-strong); display: grid; place-items: center; border-radius: 50%; color: var(--station-accent); transition: background .2s; }
.frequency-card:hover .frequency-card__play { background: var(--station-accent); border-color: var(--station-accent); color: #111111; }
@media (min-width: 701px) and (max-height: 680px) {
  .frequency-card__art { height: 78px; }
  .frequency-card__body { padding: 16px; }
  .frequency-card h3 { margin-top: 8px; margin-bottom: 6px; }
  .frequency-card__foot { margin-top: 10px; padding-top: 10px; }
}
@media (max-width: 600px) {
  .frequency-card__art { height: 110px; }
  .frequency-card__body { padding: 16px; }
}
</style>
