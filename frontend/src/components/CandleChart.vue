<template>
  <div class="card" ref="containerEl">
    <p class="section-title">Price</p>
    <div class="legend">
      <button class="legend-item" :class="{ off: !showSma }" @click="toggleSma" title="Toggle SMA">
        <span class="swatch swatch-sma"></span>
        <span class="label">SMA({{ props.smaWindow ?? 20 }})</span>
      </button>
      <span class="spacer"></span>
      <button class="legend-item" :class="{ off: !showEma }" @click="toggleEma" title="Toggle EMA">
        <span class="swatch swatch-ema"></span>
        <span class="label">EMA({{ props.emaWindow ?? 50 }})</span>
      </button>
    </div>
    <div ref="chartEl" class="lc" />

    <p class="section-title" style="margin-top:12px">RSI</p>
    <div class="legend">
      <span class="swatch swatch-rsi"></span>
      <span class="label">RSI({{ props.rsiWindow ?? 14 }})</span>
    </div>
    <div ref="chartElRsi" class="lc rsi" />

    <p class="section-title" style="margin-top:12px">MACD</p>
    <div class="legend">
      <span class="swatch swatch-macd"></span>
      <span class="label">MACD({{ props.macdShortWindow ?? 12 }}/{{ props.macdLongWindow ?? 26 }}/{{ props.macdSignalWindow ?? 9 }})</span>
      <span class="spacer"></span>
      <span class="swatch swatch-macd-signal"></span>
      <span class="label">Signal</span>
      <span class="spacer"></span>
      <span class="swatch swatch-macd-hist"></span>
      <span class="label">Histogram</span>
    </div>
    <div ref="chartElMacd" class="lc macd" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { createChart, ColorType, LineStyle, type ISeriesApi } from 'lightweight-charts'

type Point = { t: number, o?: number, h?: number, l?: number, c: number, v?: number }
const props = defineProps<{ points: Point[], smaWindow?: number, emaWindow?: number, rsiWindow?: number, macdShortWindow?: number, macdLongWindow?: number, macdSignalWindow?: number }>()

const chartEl = ref<HTMLDivElement | null>(null)
const chartElRsi = ref<HTMLDivElement | null>(null)
const chartElMacd = ref<HTMLDivElement | null>(null)
const containerEl = ref<HTMLDivElement | null>(null)
let candle: ISeriesApi<'Candlestick'> | null = null
let smaLine: ISeriesApi<'Line'> | null = null
let emaLine: ISeriesApi<'Line'> | null = null
let rsiLine: ISeriesApi<'Line'> | null = null
let macdLine: ISeriesApi<'Line'> | null = null
let macdSignalLine: ISeriesApi<'Line'> | null = null
let macdHistSeries: ISeriesApi<'Histogram'> | null = null
let chart: any = null
let chartRsi: any = null
let chartMacd: any = null
const showSma = ref(true)
const showEma = ref(true)

function computeSMA(values: number[], window: number): (number | null)[] {
  const out: (number | null)[] = []
  let sum = 0
  for (let i = 0; i < values.length; i++) {
    sum += values[i]
    if (i >= window) sum -= values[i - window]
    out.push(i >= window - 1 ? +(sum / window) : null)
  }
  return out
}

function computeEMA(values: number[], window: number): (number | null)[] {
  const out: (number | null)[] = []
  if (values.length === 0 || window <= 1) return values.map(v => v)
  const k = 2 / (window + 1)
  let ema: number | null = null
  for (let i = 0; i < values.length; i++) {
    const v = values[i]
    if (ema == null) {
      if (i >= window - 1) {
        let seed = 0
        for (let j = i - window + 1; j <= i; j++) seed += values[j]
        ema = seed / window
        out.push(+ema)
      } else {
        out.push(null)
      }
    } else {
      ema = ema + k * (v - ema)
      out.push(+ema)
    }
  }
  return out
}

function computeRSI(values: number[], window = 14): (number | null)[] {
  const out: (number | null)[] = []
  let avgGain = 0
  let avgLoss = 0
  for (let i = 1; i < values.length; i++) {
    const change = values[i] - values[i - 1]
    const gain = Math.max(change, 0)
    const loss = Math.max(-change, 0)
    if (i <= window) {
      avgGain += gain
      avgLoss += loss
      out.push(null)
      if (i === window) {
        avgGain /= window
        avgLoss /= window
        const rs = avgLoss === 0 ? 100 : avgGain / avgLoss
        out[i] = +(100 - 100 / (1 + rs))
      }
    } else {
      avgGain = (avgGain * (window - 1) + gain) / window
      avgLoss = (avgLoss * (window - 1) + loss) / window
      const rs = avgLoss === 0 ? 100 : avgGain / avgLoss
      out.push(+(100 - 100 / (1 + rs)))
    }
  }
  if (out.length < values.length) out.unshift(null)
  return out
}

function computeMACD(values: number[], shortW = 12, longW = 26, signalW = 9) {
  const emaShort = computeEMA(values, shortW)
  const emaLong = computeEMA(values, longW)
  const macd: (number | null)[] = []
  for (let i = 0; i < values.length; i++) {
    const es = emaShort[i]
    const el = emaLong[i]
    macd.push(es != null && el != null ? +(es - el) : null)
  }
  const macdNums = macd.map(v => v ?? 0)
  const signal = computeEMA(macdNums, signalW)
  const hist: (number | null)[] = []
  for (let i = 0; i < values.length; i++) {
    const m = macd[i]
    const s = signal[i]
    hist.push(m != null && s != null ? +(m - s) : null)
  }
  return { macd, signal, hist }
}

function render() {
  if (!chartEl.value) return
  if (!chart) {
    const opts: any = {
      layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: '#c9d1d9' },
      grid: { vertLines: { color: 'rgba(110,118,129,0.2)' }, horzLines: { color: 'rgba(110,118,129,0.2)' } },
      width: chartEl.value.clientWidth,
      height: 260,
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: 'rgba(110,118,129,0.2)' },
      rightPriceScale: { borderColor: 'rgba(110,118,129,0.2)' },
      crosshair: { mode: 0 },
      branding: { visible: false }, // hide TradingView watermark
      logoVisible: false,
    }
    chart = createChart(chartEl.value, opts)
    candle = chart.addCandlestickSeries({ upColor: '#26a69a', downColor: '#ef5350', borderVisible: false, wickUpColor: '#26a69a', wickDownColor: '#ef5350' })
    smaLine = chart.addLineSeries({ color: '#f4b000', lineWidth: 2, priceLineVisible: false, lastValueVisible: true, lineStyle: LineStyle.Solid })
    emaLine = chart.addLineSeries({ color: '#8b5cf6', lineWidth: 2, priceLineVisible: false, lastValueVisible: true, lineStyle: LineStyle.Solid })
    if (chartElRsi.value && !chartRsi) {
      chartRsi = createChart(chartElRsi.value, {
        layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: '#c9d1d9' },
        grid: { vertLines: { color: 'rgba(110,118,129,0.2)' }, horzLines: { color: 'rgba(110,118,129,0.2)' } },
        width: chartElRsi.value.clientWidth,
        height: 120,
        rightPriceScale: { borderColor: 'rgba(110,118,129,0.2)' },
        timeScale: { timeVisible: true, secondsVisible: false, borderColor: 'rgba(110,118,129,0.2)' },
      })
      rsiLine = chartRsi.addLineSeries({ color: '#22d3ee', lineWidth: 2, priceLineVisible: true })
      // horizontal guides at 30/70
      rsiLine.createPriceLine({ price: 70, color: 'rgba(255,255,255,0.3)', lineStyle: LineStyle.Dashed, lineWidth: 1 })
      rsiLine.createPriceLine({ price: 30, color: 'rgba(255,255,255,0.3)', lineStyle: LineStyle.Dashed, lineWidth: 1 })
    }
    if (chartElMacd.value && !chartMacd) {
      chartMacd = createChart(chartElMacd.value, {
        layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: '#c9d1d9' },
        grid: { vertLines: { color: 'rgba(110,118,129,0.2)' }, horzLines: { color: 'rgba(110,118,129,0.2)' } },
        width: chartElMacd.value.clientWidth,
        height: 140,
        rightPriceScale: { borderColor: 'rgba(110,118,129,0.2)' },
        timeScale: { timeVisible: true, secondsVisible: false, borderColor: 'rgba(110,118,129,0.2)' },
      })
      macdLine = chartMacd.addLineSeries({ color: '#60a5fa', lineWidth: 2, priceLineVisible: false })
      macdSignalLine = chartMacd.addLineSeries({ color: '#fb923c', lineWidth: 2, priceLineVisible: false })
      macdHistSeries = chartMacd.addHistogramSeries({ base: 0, priceLineVisible: false })
    }
    const ro = new ResizeObserver(() => {
      chart.applyOptions({ width: chartEl.value!.clientWidth })
      if (chartRsi && chartElRsi.value) chartRsi.applyOptions({ width: chartElRsi.value.clientWidth })
      if (chartMacd && chartElMacd.value) chartMacd.applyOptions({ width: chartElMacd.value.clientWidth })
    })
    ro.observe(chartEl.value)
    if (chartElRsi.value) ro.observe(chartElRsi.value)
    if (chartElMacd.value) ro.observe(chartElMacd.value)
  }

  const hasOHLC = props.points.some(p => p.o !== undefined && p.h !== undefined && p.l !== undefined)
  const candles = props.points
    .filter(p => p.o != null && p.h != null && p.l != null)
    .map(p => ({ time: Math.floor(p.t / 1000), open: p.o!, high: p.h!, low: p.l!, close: p.c }))
  const closes = props.points.map(p => p.c)
  const smaWin = props.smaWindow ?? 20
  const emaWin = props.emaWindow ?? 50
  const rsiWin = props.rsiWindow ?? 14
  const smaVals = computeSMA(closes, smaWin)
  const emaVals = computeEMA(closes, emaWin)
  const rsiVals = computeRSI(closes, rsiWin)
  const macdShort = props.macdShortWindow ?? 12
  const macdLong = props.macdLongWindow ?? 26
  const macdSignal = props.macdSignalWindow ?? 9
  const macdData = computeMACD(closes, macdShort, macdLong, macdSignal)
  const smaSeries = props.points.map((p, i) => smaVals[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: smaVals[i]! })).filter(Boolean) as any
  const emaSeries = props.points.map((p, i) => emaVals[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: emaVals[i]! })).filter(Boolean) as any
  const rsiSeries = props.points.map((p, i) => rsiVals[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: rsiVals[i]! })).filter(Boolean) as any
  const macdSeries = props.points.map((p, i) => macdData.macd[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: macdData.macd[i]! })).filter(Boolean) as any
  const macdSignalSeries = props.points.map((p, i) => macdData.signal[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: macdData.signal[i]! })).filter(Boolean) as any
  const macdHistSeriesData = props.points.map((p, i) => macdData.hist[i] == null ? null : ({ time: Math.floor(p.t / 1000), value: macdData.hist[i]!, color: (macdData.hist[i]! >= 0 ? '#22c55e' : '#ef4444') })).filter(Boolean) as any

  if (hasOHLC && candles.length) candle!.setData(candles)
  else {
    // fallback: render close as line if OHLC missing
    if (!smaLine) smaLine = chart.addLineSeries({ color: '#4ea7ff' })
    smaLine.setData(props.points.map(p => ({ time: Math.floor(p.t / 1000), value: p.c })))
  }
  smaLine!.setData(smaSeries)
  emaLine!.setData(emaSeries)
  smaLine!.applyOptions({ visible: showSma.value })
  emaLine!.applyOptions({ visible: showEma.value })
  if (rsiLine) rsiLine.setData(rsiSeries)
  if (macdLine && macdSignalLine && macdHistSeries) {
    macdLine.setData(macdSeries)
    macdSignalLine.setData(macdSignalSeries)
    macdHistSeries.setData(macdHistSeriesData)
  }
}

function toggleSma() {
  showSma.value = !showSma.value
  if (smaLine) smaLine.applyOptions({ visible: showSma.value })
}
function toggleEma() {
  showEma.value = !showEma.value
  if (emaLine) emaLine.applyOptions({ visible: showEma.value })
}

watch(() => props.points, () => render(), { deep: true })
onMounted(() => render())
onBeforeUnmount(() => { chart?.remove(); chart = null; chartRsi?.remove(); chartRsi = null; chartMacd?.remove(); chartMacd = null })
</script>

<style scoped>
.lc { width: 100%; height: 260px; }
/* Hide TradingView watermark/icon if present */
.lc a { display: none !important; pointer-events: none !important; }
.legend {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 6px 8px;
  font-size: 12px;
  color: var(--color-text, #c9d1d9);
}
.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: transparent;
  border: none;
  color: inherit;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
}
.legend-item:hover { background: rgba(255,255,255,0.06); }
.legend-item.off { opacity: 0.45; }
.swatch {
  width: 10px;
  height: 10px;
  border-radius: 2px;
  display: inline-block;
}
.swatch-sma { background: #f4b000; }
.swatch-ema { background: #8b5cf6; }
.spacer { display: inline-block; width: 14px; }
.label { opacity: 0.9; }
.rsi { height: 120px; }
.swatch-rsi { background: #22d3ee; }
.macd { height: 140px; }
.swatch-macd { background: #60a5fa; }
.swatch-macd-signal { background: #fb923c; }
.swatch-macd-hist { background: linear-gradient(90deg,#22c55e,#ef4444); }
</style>


