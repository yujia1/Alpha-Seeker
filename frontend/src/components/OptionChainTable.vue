<template>
  <table v-if="items?.length">
    <thead>
      <tr>
        <th>Strike</th>
        <th>Bid</th>
        <th>Ask</th>
        <th>Last</th>
        <th>IV</th>
        <th>OI</th>
        <th>Vol</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="row in items" :key="row.strike">
        <td>{{ fmt(row.strike) }}</td>
        <td>{{ fmt(row.bid) }}</td>
        <td>{{ fmt(row.ask) }}</td>
        <td>{{ fmt(row.last) }}</td>
        <td>{{ fmtIv(row.iv) }}</td>
        <td>{{ fmtInt(row.oi) }}</td>
        <td>{{ fmtInt(row.volume) }}</td>
      </tr>
    </tbody>
  </table>
  <div v-else>No chain data.</div>
</template>

<script setup lang="ts">
import type { ChainItem } from '../store/market'
defineProps<{ items: ChainItem[] }>()

function fmt(n?: number | null) {
  if (n === null || n === undefined) return ''
  return Number(n).toFixed(2)
}
function fmtIv(n?: number | null) {
  if (n === null || n === undefined) return ''
  return `${(Number(n) * 100).toFixed(2)}%`
}
function fmtInt(n?: number | null) {
  if (n === null || n === undefined) return ''
  return Math.round(Number(n)).toLocaleString()
}
</script>

<style scoped></style>


