<template>
  <div class="card">
    <h3>Short Strategy</h3>
    <StrategyForm :expirations="expirations" :selectedExpiryISO="expiryISO" :selectedSymbol="symbol" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import StrategyForm from '../components/StrategyForm.vue'
import { useMarketStore } from '../store/market'

const market = useMarketStore()
const symbol = ref('AAPL')
const expirations = computed(() => market.yahooExpirations || [])
const expiryISO = ref('')

watch(symbol, async () => {
  const exps = await market.fetchYahooExpirations(symbol.value)
  if (exps && exps.length) expiryISO.value = exps[0]
})

onMounted(async () => {
  const exps = await market.fetchYahooExpirations(symbol.value)
  if (exps && exps.length) expiryISO.value = exps[0]
})
</script>


