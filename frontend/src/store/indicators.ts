import { defineStore } from 'pinia'
import { apiGet } from '../lib/api'

export type IndicatorType = 'sma' | 'ema' | 'macd' | 'rsi'

export const useIndicatorsStore = defineStore('indicators', {
  state: () => ({
    loading: false as boolean,
    last: null as any,
  }),
  actions: {
    async fetch(type: IndicatorType, optionsTicker: string, params: Record<string, any> = {}) {
      this.loading = true
      try {
        this.last = await apiGet(`/indicators/${type}`, { optionsTicker, ...params })
        return this.last
      } finally {
        this.loading = false
      }
    },
  },
})


