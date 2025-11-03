<template>
  <section class="grid">
    <div class="card">
      <div class="row" style="justify-content: space-between">
        <h2 style="margin:0">Dashboard</h2>
        <div class="health" v-if="health">
          <span class="badge" :class="badgeClass">{{ badgeText }}</span>
        </div>
      </div>
      <div class="spacer"></div>
      <div class="row">
        <label>Ticker
          <input type="text" v-model="symbol" />
        </label>
        <label>Start
          <input type="date" v-model="startISO" />
        </label>
        <label>End
          <input type="date" v-model="endISO" />
        </label>
        <label>Window
          <input type="number" v-model.number="smaWin" min="2" style="width: 90px" />
        </label>
        <button class="btn primary" @click="onSearch" :disabled="loading">Search</button>
        <button class="btn same" @click="reset">Reset</button>
      </div>
    </div>
    <CandleChart :points="series" :smaWindow="smaWin" :emaWindow="smaWin" :rsiWindow="smaWin" />
  </section>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import CandleChart from '../components/CandleChart.vue'
import { useMarketStore } from '../store/market'

const store = useMarketStore()
const symbol = ref('^GSPC')
const startDefault = (() => { const d = new Date(); d.setFullYear(d.getFullYear() - 2); return d })()
const startISO = ref(startDefault.toISOString().slice(0,10))
const endISO = ref(new Date().toISOString().slice(0,10))
const smaWin = ref(20)
const series = computed(() => store.underlyingSeries || [])
const loading = computed(() => store.loading)
const health = computed(() => store.polygonHealth)
const badgeText = computed(() => {
  if (!health.value) return 'Checking Poly...'
  if (health.value.mockMode) return 'Mock mode'
  if (health.value.rateLimited) return 'Poly: Rate Limited'
  if (health.value.connected && health.value.auth) return 'Poly Live'
  if (health.value.connected && health.value.auth === false) return 'Poly: Auth Error'
  return 'Poly: Unavailable'
})
const badgeClass = computed(() => ({
  ok: health.value && health.value.connected && health.value.auth,
  warn: health.value && (health.value.rateLimited || health.value.auth === false),
  err: health.value && !health.value.connected && !health.value.mockMode,
}))

async function fetchSeries() {
  await store.fetchUnderlyingSeriesYahoo(symbol.value, null, '1d', startISO.value, endISO.value)
}
async function fetchChains() { /* removed chain from dashboard */ }
async function onSearch() {
  await fetchSeries()
  await fetchChains()
}
function reset() {
  symbol.value = '^GSPC'
  const d = new Date(); d.setFullYear(d.getFullYear() - 2)
  startISO.value = d.toISOString().slice(0,10)
  endISO.value = new Date().toISOString().slice(0,10)
  smaWin.value = 20
  store.underlyingSeries = []
}

onMounted(async () => {
  store.checkPolygonHealth()
  await fetchSeries()
})
</script>

<style scoped>
.health { margin: 8px 0; }
.badge { display: inline-block; padding: 4px 8px; border-radius: 999px; font-size: 12px; }
.badge.ok { background: #e6ffed; color: #067d2e; border: 1px solid #b7f0c0; }
.badge.warn { background: #fff7e6; color: #8a5800; border: 1px solid #ffe0a3; }
.badge.err { background: #ffe6e6; color: #8a0000; border: 1px solid #ffb3b3; }
.mt { margin-top: 8px; }
.spinner { margin: 12px 0; }
</style>


