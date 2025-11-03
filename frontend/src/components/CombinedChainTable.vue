<template>
  <div class="card">
    <p class="section-title">Option Chain</p>
    <div class="scroll">
      <table class="chain">
        <thead>
          <tr>
            <th colspan="4" class="group">CALLS</th>
            <th class="strike-col">STRIKE</th>
            <th colspan="4" class="group">PUTS</th>
          </tr>
          <tr class="sub">
            <th>Bid</th>
            <th>Ask</th>
            <th>Last</th>
            <th>OI</th>
            <th class="strike-col">IV</th>
            <th>Bid</th>
            <th>Ask</th>
            <th>Last</th>
            <th>OI</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in mergedStrikes" :key="s">
            <td>{{ fmt(find(callsMap, s)?.bid) }}</td>
            <td>{{ fmt(find(callsMap, s)?.ask) }}</td>
            <td>{{ fmt(find(callsMap, s)?.last) }}</td>
            <td>{{ fmtInt(find(callsMap, s)?.oi) }}</td>
            <td class="strike-col">
              <div class="k">{{ s }}</div>
              <div class="iv" v-if="find(callsMap, s)?.iv != null">IV: {{ fmtPct(find(callsMap, s)?.iv) }}</div>
            </td>
            <td>{{ fmt(find(putsMap, s)?.bid) }}</td>
            <td>{{ fmt(find(putsMap, s)?.ask) }}</td>
            <td>{{ fmt(find(putsMap, s)?.last) }}</td>
            <td>{{ fmtInt(find(putsMap, s)?.oi) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ChainItem } from '../store/market'

const props = defineProps<{ calls: ChainItem[]; puts: ChainItem[] }>()

const strikes = computed<number[]>(() => Array.from(new Set([...(props.calls||[]).map(c=>c.strike), ...(props.puts||[]).map(p=>p.strike)])).sort((a,b)=>a-b))
const mergedStrikes = strikes

const callsMap = computed<Record<number, ChainItem>>(()=>Object.fromEntries((props.calls||[]).map(c=>[c.strike, c])))
const putsMap = computed<Record<number, ChainItem>>(()=>Object.fromEntries((props.puts||[]).map(p=>[p.strike, p])))

function find(map: any, k: number): ChainItem | undefined {
  const obj = map && map[k] !== undefined ? map : (map?.value ?? {})
  return obj[k]
}

function fmt(n?: number | null) { return n == null ? '—' : Number(n).toFixed(2) }
function fmtInt(n?: number | null) { return n == null ? '—' : Number(n).toFixed(0) }
function fmtPct(n?: number | null) { return n == null ? '' : (n*100).toFixed(1) + '%' }
</script>

<style scoped>
.scroll { max-height: 420px; overflow: auto; border: 1px solid var(--color-border); border-radius: 8px; }
table.chain { width: 100%; border-collapse: collapse; }
th, td { padding: 8px 10px; border-bottom: 1px solid var(--color-border); text-align: right; }
thead th { position: sticky; top: 0; background: var(--color-background-mute); z-index: 1; }
th.group { text-align: center; font-weight: 700; }
.sub th { font-weight: 500; }
.strike-col { text-align: center; width: 120px; }
.strike-col .k { font-weight: 700; }
.strike-col .iv { font-size: 11px; opacity: 0.8; }
tbody tr:nth-child(odd) { background: var(--color-background-soft); }
</style>


