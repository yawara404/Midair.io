<template>
  <section class="lottery" aria-labelledby="lottery-heading">
    <header><h3 id="lottery-heading">抽選候補 <span>{{ candidates.length }}</span></h3></header>
    <p class="lottery__rule">曲の終了ごとに1曲を抽選。当選した曲が次に流れます。</p>
    <p v-if="error" class="lottery__empty" role="alert">候補を取得できませんでした。<button type="button" @click="$emit('reload')">再読み込み</button></p>
    <p v-else-if="!candidates.length" class="lottery__empty">候補はまだありません。<br>聴きたい曲の「抽選」を押して参加できます。</p>
    <ol v-else class="lottery__list" aria-label="次の曲の抽選候補">
      <li v-for="entry in candidates" :key="entry.id"><a :href="`https://youtu.be/${entry.youtube_id}`" target="_blank" rel="noopener" :title="entry.title">{{ entry.title }}</a><span>{{ entry.requested_by_name }}</span></li>
    </ol>
    <div v-if="winner" class="lottery__winner" aria-live="polite"><span>当選した曲</span><strong>{{ winner.title }}</strong></div>
    <p class="lottery__note">1曲につき1口。抽選が終わると候補はすべてリセットされます。</p>
  </section>
</template>
<script setup>
defineProps({ candidates: { type: Array, default: () => [] }, winner: { type: Object, default: null }, error: Boolean })
defineEmits(['reload'])
</script>
<style scoped>
.lottery { min-width: 0; background: var(--panel); border: 1px solid var(--line); border-radius: 5px; overflow: hidden; }
.lottery header { padding: 14px 12px; border-bottom: 1px solid var(--line); }
.lottery h3 { margin: 0; font-size: 12px; font-weight: 600; display: flex; gap: 8px; align-items: center; }
.lottery h3 span { font-size: 10px; color: var(--text-dim); }
.lottery__rule, .lottery__note { margin: 0; padding: 12px; font-size: 10px; line-height: 1.8; color: var(--text-dim); }
.lottery__empty { margin: 0; padding: 18px 12px; font-size: 11px; line-height: 1.9; color: var(--text-dim); }
.lottery__empty button { border: 0; color: var(--text); background: none; text-decoration: underline; font: inherit; padding: 4px; }
.lottery__list { margin: 0; padding: 0; list-style: none; max-height: 280px; overflow-y: auto; }
.lottery__list li { padding: 12px; border-bottom: 1px solid var(--line); }
.lottery__list a { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; color: var(--text); text-decoration: none; font-size: 12px; line-height: 1.7; overflow-wrap: anywhere; }
.lottery__list li > span { display: block; margin-top: 5px; font-size: 10px; color: var(--faint); overflow-wrap: anywhere; }
.lottery__winner { padding: 12px; border-top: 1px solid var(--line); background: #202020; }
.lottery__winner span { display: block; font-size: 10px; color: var(--text-dim); margin-bottom: 5px; }
.lottery__winner strong { font-size: 12px; line-height: 1.7; overflow-wrap: anywhere; }
.lottery__note { border-top: 1px solid var(--line); }
</style>
