import { defineStore } from 'pinia'
import { apiPost } from '../lib/api'

export interface CompareBody {
  symbol: string
  exchange?: string
  currency?: string
  expiry: string
  priceMin: number
  priceMax: number
  priceStep: number
  strategyA?: { qtyLong: number; kHigh: number; qtyShort: number; kLow: number; premLong?: number | null; premShort?: number | null }
  strategyB?: { qtyShort: number; kLow: number; qtyLong: number; kHigh: number; premShort?: number | null; premLong?: number | null }
  strategyC?: { sharesShort: number; shortEntry: number; qtyCalls: number; kCall: number; premCall?: number | null }
}

export interface CompareResponse {
  prices: number[]
  series: { A?: number[]; B?: number[]; C?: number[] }
  summaries: Record<string, any>
  usedPremiums: Record<string, any>
  metadata: { timestamp: string; mockMode: boolean }
}

export const useStrategiesStore = defineStore('strategies', {
  state: () => ({
    lastResponse: null as CompareResponse | null,
    loading: false,
  }),
  actions: {
    async compare(body: CompareBody) {
      this.loading = true
      try {
        this.lastResponse = await apiPost<CompareResponse>('/strategies/compare', body)
      } finally {
        this.loading = false
      }
    },
  },
})


