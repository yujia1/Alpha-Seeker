<template>
  <div class="card">
    <p class="section-title">Price</p>
    <canvas ref="canvasEl" height="140"></canvas>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { Chart, LineController, LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend } from 'chart.js'
import zoomPlugin from 'chartjs-plugin-zoom'

Chart.register(LineController, LineElement, PointElement, LinearScale, CategoryScale, Tooltip, Legend, zoomPlugin)

const props = defineProps<{ points: { t: number, c: number }[] }>()

const canvasEl = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

function render() {
  const ctx = canvasEl.value?.getContext('2d')
  if (!ctx) return
  const labels = (props.points || []).map(p => new Date(p.t).toLocaleDateString())
  const values = (props.points || []).map(p => p.c)
  if (chart) {
    chart.data.labels = labels as any
    chart.data.datasets[0].data = values as any
    chart.update()
    return
  }
  chart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels as any,
      datasets: [{
        label: 'Close',
        data: values as any,
        borderColor: '#4ea7ff',
        backgroundColor: 'rgba(78,167,255,0.2)',
        pointRadius: 0,
        tension: 0.15,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { type: 'category', ticks: { source: 'auto', maxRotation: 0, autoSkip: true } },
        y: { beginAtZero: false },
      },
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        zoom: {
          pan: { enabled: true, mode: 'x' },
          zoom: { wheel: { enabled: true }, pinch: { enabled: true }, mode: 'x' },
          limits: { x: { min: 'original', max: 'original' }, y: { min: 'original', max: 'original' } },
        },
        decimation: { enabled: true, algorithm: 'min-max' },
      },
    },
  })
}

watch(() => props.points, () => render(), { deep: true })
onMounted(() => render())
onBeforeUnmount(() => { chart?.destroy(); chart = null })
</script>

<style scoped>
.card { height: 220px; }
</style>


