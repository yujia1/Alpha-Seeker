<template>
  <Line :data="chartData" :options="options" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import { Chart, LineElement, PointElement, LinearScale, CategoryScale, Legend, Tooltip } from 'chart.js'

Chart.register(LineElement, PointElement, LinearScale, CategoryScale, Legend, Tooltip)

const props = defineProps<{ prices: number[]; series: { A?: number[]; B?: number[]; C?: number[] } }>()

const chartData = computed(() => ({
  labels: props.prices,
  datasets: [
    props.series.A ? { label: 'A', data: props.series.A, borderColor: '#1f77b4', fill: false } : null,
    props.series.B ? { label: 'B', data: props.series.B, borderColor: '#ff7f0e', fill: false } : null,
    props.series.C ? { label: 'C', data: props.series.C, borderColor: '#2ca02c', fill: false } : null,
  ].filter(Boolean) as any,
}))

const options = { responsive: true, maintainAspectRatio: false }
</script>

<style scoped>
:global(canvas) { max-height: 360px; }
</style>


