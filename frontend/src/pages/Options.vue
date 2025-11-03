<template>
  <section class="grid">
    <div class="card">
      <h2 style="margin:0">Option Chain</h2>
      <div class="row">
        <label>Ticker
          <input type="text" v-model="symbol" />
        </label>
        <label>Expiry
          <select v-model="expiryISO">
            <option v-for="d in expirations" :key="d" :value="d">{{ d }}</option>
          </select>
        </label>
        <button class="btn primary" @click="loadChains" :disabled="loading">Load Chains</button>
      </div>
    </div>

    <CombinedChainTable :calls="calls" :puts="puts" />

    <!-- Short Strategies section removed (available under /strategy/short) -->
  </section>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useMarketStore } from '../store/market'
import CombinedChainTable from '../components/CombinedChainTable.vue'
import StrategyForm from '../components/StrategyForm.vue'
import StrategySummary from '../components/StrategySummary.vue'
import PnLChart from '../components/PnLChart.vue'
import { useStrategiesStore } from '../store/strategies'

const market = useMarketStore()
const strategies = useStrategiesStore()
const symbol = ref('AAPL')
const expiryISO = ref('')
const loading = computed(() => market.loading)
const calls = computed(() => market.chainCalls || [])
const puts = computed(() => market.chainPuts || [])
const res = computed(() => strategies.lastResponse)
const expirations = computed(() => market.yahooExpirations || [])

async function loadChains() {
  if (!expiryISO.value) return
  await market.fetchBothChainsYahoo(symbol.value, expiryISO.value)
}

watch(symbol, async () => {
  const exps = await market.fetchYahooExpirations(symbol.value)
  if (exps && exps.length) {
    expiryISO.value = exps[0]
  }
})

onMounted(async () => {
  const exps = await market.fetchYahooExpirations(symbol.value)
  if (exps && exps.length) {
    expiryISO.value = exps[0]
  }
})
</script>

<style scoped>
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart { height: 360px; }
.wide { grid-column: 1 / -1; }
</style>


