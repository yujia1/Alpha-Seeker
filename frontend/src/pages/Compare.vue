<template>
  <section class="grid">
    <div>
      <h2>Compare Strategies</h2>
      <StrategyForm />
    </div>
    <div>
      <h3>Results</h3>
      <div v-if="res">
        <div class="chart">
          <PnLChart :prices="res.prices" :series="res.series" />
        </div>
        <StrategySummary :summaries="res.summaries" />
      </div>
      <div v-else>Run a comparison to see results.</div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import StrategyForm from '../components/StrategyForm.vue'
import StrategySummary from '../components/StrategySummary.vue'
import PnLChart from '../components/PnLChart.vue'
import { useStrategiesStore } from '../store/strategies'

const store = useStrategiesStore()
const res = computed(() => store.lastResponse)
</script>

<style scoped>
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart { height: 360px; }
</style>


