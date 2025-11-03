<template>
  <div class="grid" v-if="summaries">
    <div class="card">
      <h3>A</h3>
      <div class="kv"><span>Breakeven</span><b>{{ fmt(summaries.A?.breakeven ?? summaries.A?.approxBreakeven) }}</b></div>
      <div class="kv"><span>Max Gain</span><b>{{ fmt(summaries.A?.maxGain) }}</b></div>
      <div class="kv"><span>Max Loss</span><b>{{ fmt(summaries.A?.maxLoss) }}</b></div>
      <div class="kv" v-if="summaries.A?.netDebit"><span>Net Debit</span><b>{{ fmt(summaries.A?.netDebit) }}</b></div>
      <div class="kv" v-if="summaries.A?.netCredit"><span>Net Credit</span><b>{{ fmt(summaries.A?.netCredit) }}</b></div>
    </div>
    <div class="card">
      <h3>B</h3>
      <div class="kv"><span>Breakeven</span><b>{{ fmt(summaries.B?.breakeven ?? summaries.B?.approxBreakeven) }}</b></div>
      <div class="kv"><span>Max Gain</span><b>{{ fmt(summaries.B?.maxGain) }}</b></div>
      <div class="kv"><span>Max Loss</span><b>{{ fmt(summaries.B?.maxLoss) }}</b></div>
      <div class="kv" v-if="summaries.B?.netDebit"><span>Net Debit</span><b>{{ fmt(summaries.B?.netDebit) }}</b></div>
      <div class="kv" v-if="summaries.B?.netCredit"><span>Net Credit</span><b>{{ fmt(summaries.B?.netCredit) }}</b></div>
    </div>
    <div class="card">
      <h3>C</h3>
      <div class="kv"><span>Breakeven</span><b>{{ fmt(summaries.C?.approxBreakeven ?? summaries.C?.breakeven) }}</b></div>
      <div class="kv" v-if="summaries.C?.hedgeRatio !== undefined"><span>Hedge Ratio</span><b>{{ fmt(summaries.C?.hedgeRatio) }}</b></div>
    </div>
  </div>
  <div v-else>No summary.</div>
</template>

<script setup lang="ts">
const props = defineProps<{ summaries: Record<string, any> | null | undefined }>()
function fmt(v: any) {
  if (v === null || v === undefined) return ''
  if (typeof v === 'number') return Number(v).toFixed(2)
  return String(v)
}
</script>

<style scoped>
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.card { border: 1px solid #eee; padding: 10px; border-radius: 4px; background: #fff; }
.kv { display: flex; justify-content: space-between; padding: 4px 0; }
</style>


