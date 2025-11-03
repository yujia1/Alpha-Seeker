<template>
  <div class="card">
    <div class="row" style="justify-content: space-between">
      <h3 style="margin:0">Technical Indicators</h3>
      <span v-if="store.loading" class="badge warn">Loading…</span>
    </div>
    <div class="spacer"></div>
    <div class="row">
      <label>Options Ticker
        <input v-model="optionsTicker" placeholder="O:AAPL251107C00180000" />
      </label>
      <label>Type
        <select v-model="type">
          <option value="sma">SMA</option>
          <option value="ema">EMA</option>
          <option value="macd">MACD</option>
          <option value="rsi">RSI</option>
        </select>
      </label>
      <label v-if="type==='sma' || type==='ema'">Window
        <input type="number" v-model.number="window" min="2" />
      </label>
      <button class="btn primary" @click="run">Fetch</button>
    </div>
    <div class="spacer"></div>
    <div class="chart" v-if="chartReady">
      <canvas ref="canvasEl" height="160"></canvas>
    </div>
    <div class="spacer"></div>
    <div v-if="rows.length">
      <table>
        <thead>
          <tr>
            <th>Time</th>
            <th v-if="type==='macd'">MACD</th>
            <th v-if="type==='macd'">Signal</th>
            <th v-if="type==='macd'">Hist</th>
            <th v-else>Value</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.t">
            <td>{{ fmtTime(r.t) }}</td>
            <td v-if="type==='macd'">{{ fmt(r.value?.macd) }}</td>
            <td v-if="type==='macd'">{{ fmt(r.value?.signal) }}</td>
            <td v-if="type==='macd'">{{ fmt(r.value?.histogram) }}</td>
            <td v-else>{{ fmt(r.v) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
 </template>

<script setup lang="ts">
import { ref, computed, nextTick, onBeforeUnmount } from 'vue'
import { useIndicatorsStore } from '../store/indicators'
import { Chart, LineController, LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, BarController, BarElement } from 'chart.js'

Chart.register(LineController, LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, BarController, BarElement)

const store = useIndicatorsStore()
const optionsTicker = ref('O:AAPL251107C00180000')
const type = ref<'sma'|'ema'|'macd'|'rsi'>('sma')
const window = ref(20)

const canvasEl = ref<HTMLCanvasElement|null>(null)
let chart: Chart | null = null
const chartReady = ref(false)

async function run() {
  const params: any = { timespan: 'day', limit: 200, order: 'asc' }
  if (type.value === 'sma' || type.value === 'ema') params.window = window.value
  await store.fetch(type.value, optionsTicker.value, params)
  chartReady.value = true
  await nextTick()
  render()
}

const rows = computed(() => {
  if (!store.last) return []
  if (type.value === 'macd') return (store.last.values || []).map((v: any) => ({ t: v.timestamp, value: v.value }))
  return (store.last.values || [])
})

function fmt(n: any) { return n == null ? '' : Number(n).toFixed(4) }
function fmtTime(t: any) {
  if (!t) return ''
  if (typeof t === 'string') return t
  const d = new Date(Number(t))
  return d.toISOString().slice(0,10)
}

function render() {
  const ctx = canvasEl.value?.getContext('2d')
  if (!ctx || !store.last) return
  const values: any[] = store.last.values || []
  const labels = values.map(v => fmtTime(v.timestamp))

  if (type.value === 'macd') {
    const macd = values.map(v => v.value?.macd ?? null)
    const signal = values.map(v => v.value?.signal ?? null)
    const hist = values.map(v => v.value?.histogram ?? null)
    if (chart) { chart.destroy(); chart = null }
    chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels as any,
        datasets: [
          { label: 'MACD', data: macd as any, borderColor: '#A78BFA', pointRadius: 0, tension: 0.15, yAxisID: 'y' },
          { label: 'Signal', data: signal as any, borderColor: '#F472B6', pointRadius: 0, tension: 0.15, yAxisID: 'y' },
          { type: 'bar', label: 'Histogram', data: hist as any, backgroundColor: 'rgba(96,165,250,0.35)', borderColor: 'rgba(96,165,250,0.8)', yAxisID: 'y' },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: true } }, scales: { x: { type: 'category' }, y: { beginAtZero: false } } },
    })
    return
  }

  const series = values.map(v => v.value ?? null)
  if (chart) { chart.destroy(); chart = null }
  chart = new Chart(ctx, {
    type: 'line',
    data: { labels: labels as any, datasets: [ { label: type.value.toUpperCase(), data: series as any, borderColor: '#22C55E', backgroundColor: 'rgba(34,197,94,0.15)', pointRadius: 0, tension: 0.15 } ] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: true } }, scales: { x: { type: 'category' }, y: { beginAtZero: false } } },
  })
}

onBeforeUnmount(() => { chart?.destroy(); chart = null })
</script>

<style scoped></style>


