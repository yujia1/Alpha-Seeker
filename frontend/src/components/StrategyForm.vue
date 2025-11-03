<template>
  <form class="col" @submit.prevent="submit">
    <div class="row">
      <label>Symbol <input v-model="symbol" /></label>
      <label v-if="exps.length">Expiry
        <select v-model="expiryISO">
          <option v-for="d in exps" :key="d" :value="d">{{ d }}</option>
        </select>
      </label>
      <label v-else>Expiry (YYYYMMDD) <input v-model="expiry" /></label>
      <label>Price Min <input v-model.number="priceMin" type="number" step="0.1" /></label>
      <label>Price Max <input v-model.number="priceMax" type="number" step="0.1" /></label>
      <label>Step <input v-model.number="priceStep" type="number" step="0.1" /></label>
      <label class="row" style="align-items:center; gap:6px;">
        <input type="checkbox" v-model="fetchMids" /> Fetch mids from IB
      </label>
    </div>

    <fieldset>
      <legend>Strategy A (Long Put Spread)</legend>
      <div class="row">
        <label>qtyLong <input v-model.number="a.qtyLong" type="number" /></label>
        <label>kHigh <input v-model.number="a.kHigh" type="number" step="0.5" /></label>
        <label>qtyShort <input v-model.number="a.qtyShort" type="number" /></label>
        <label>kLow <input v-model.number="a.kLow" type="number" step="0.5" /></label>
        <label>premLong <input :disabled="fetchMids" v-model.number="a.premLong" type="number" step="0.01" /></label>
        <label>premShort <input :disabled="fetchMids" v-model.number="a.premShort" type="number" step="0.01" /></label>
      </div>
    </fieldset>

    <fieldset>
      <legend>Strategy B (Short Call Spread)</legend>
      <div class="row">
        <label>qtyShort <input v-model.number="b.qtyShort" type="number" /></label>
        <label>kLow <input v-model.number="b.kLow" type="number" step="0.5" /></label>
        <label>qtyLong <input v-model.number="b.qtyLong" type="number" /></label>
        <label>kHigh <input v-model.number="b.kHigh" type="number" step="0.5" /></label>
        <label>premShort <input :disabled="fetchMids" v-model.number="b.premShort" type="number" step="0.01" /></label>
        <label>premLong <input :disabled="fetchMids" v-model.number="b.premLong" type="number" step="0.01" /></label>
      </div>
    </fieldset>

    <fieldset>
      <legend>Strategy C (Short + Protective Calls)</legend>
      <div class="row">
        <label>sharesShort <input v-model.number="c.sharesShort" type="number" /></label>
        <label>shortEntry <input v-model.number="c.shortEntry" type="number" step="0.01" /></label>
        <label>qtyCalls <input v-model.number="c.qtyCalls" type="number" /></label>
        <label>kCall <input v-model.number="c.kCall" type="number" step="0.5" /></label>
        <label>premCall <input :disabled="fetchMids" v-model.number="c.premCall" type="number" step="0.01" /></label>
      </div>
    </fieldset>

    <div class="row">
      <button :disabled="loading" type="submit">Compare</button>
    </div>
  </form>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useStrategiesStore } from '../store/strategies'

const store = useStrategiesStore()
const loading = computed(() => store.loading)

const props = defineProps<{ expirations?: string[]; selectedExpiryISO?: string; selectedSymbol?: string }>()
const exps = computed(() => props.expirations || [])

const symbol = ref(props.selectedSymbol || 'QBTS')
const expiryISO = ref(props.selectedExpiryISO || '')
const expiry = ref('20251107')

watch(expiryISO, (v) => {
  if (v) expiry.value = v.replaceAll('-', '')
})
watch(() => props.selectedExpiryISO, (v) => {
  if (v) expiryISO.value = v
})
watch(() => props.selectedSymbol, (v) => {
  if (v) symbol.value = v
})
const priceMin = ref(15)
const priceMax = ref(60)
const priceStep = ref(0.5)

const a = ref({ qtyLong: 1, kHigh: 45, qtyShort: 1, kLow: 35, premLong: null as number|null, premShort: null as number|null })
const b = ref({ qtyShort: 1, kLow: 40, qtyLong: 1, kHigh: 45, premShort: null as number|null, premLong: null as number|null })
const c = ref({ sharesShort: 200, shortEntry: 35.04, qtyCalls: 2, kCall: 45, premCall: null as number|null })
const fetchMids = ref(true)

async function submit() {
  const body = {
    symbol: symbol.value,
    expiry: expiry.value,
    priceMin: priceMin.value,
    priceMax: priceMax.value,
    priceStep: priceStep.value,
    strategyA: fetchMids.value ? { ...a.value, premLong: null, premShort: null } : a.value,
    strategyB: fetchMids.value ? { ...b.value, premShort: null, premLong: null } : b.value,
    strategyC: fetchMids.value ? { ...c.value, premCall: null } : c.value,
  }
  await store.compare(body)
}
</script>

<style scoped>
.col { display: flex; flex-direction: column; gap: 12px; }
.row { display: flex; gap: 12px; flex-wrap: wrap; }
label { display: flex; flex-direction: column; font-size: 12px; }
input { padding: 6px 8px; }
</style>


