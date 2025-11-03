import { defineStore } from 'pinia'
import { apiGet } from '../lib/api'

export interface UnderlyingQuote {
  symbol: string
  bid?: number
  ask?: number
  last?: number
  close?: number
  mid?: number
  iv?: number | null
}

export interface OptionQuote {
  symbol?: string
  expiry?: string
  right?: string
  strike?: number
  bid?: number
  ask?: number
  last?: number
  mid?: number
  iv?: number | null
  delta?: number | null
  gamma?: number | null
  theta?: number | null
  vega?: number | null
}

export interface ChainItem {
  strike: number
  bid?: number
  ask?: number
  last?: number
  iv?: number | null
  oi?: number | null
  volume?: number | null
}

type MarketState = {
  underlying: UnderlyingQuote | null
  chain: ChainItem[]
  chainCalls?: ChainItem[]
  chainPuts?: ChainItem[]
  loading: boolean
  polygonHealth: Record<string, any> | null
  underlyingSeries?: { t: number, c: number, o?: number, h?: number, l?: number, v?: number }[]
  yahooExpirations?: string[]
}

export const useMarketStore = defineStore('market', {
  state: (): MarketState => ({
    underlying: null,
    chain: [],
    chainCalls: [],
    chainPuts: [],
    loading: false,
    polygonHealth: null,
    underlyingSeries: [],
    yahooExpirations: [],
  }),
  actions: {
    async checkPolygonHealth() {
      try {
        this.polygonHealth = await apiGet<Record<string, any>>('/health/polygon')
      } catch (e) {
        this.polygonHealth = { connected: false, error: 'unreachable' }
      }
    },
    async fetchUnderlying(symbol: string) {
      this.loading = true
      try {
        this.underlying = await apiGet<UnderlyingQuote>('/market/underlying', { symbol })
      } finally {
        this.loading = false
      }
    },
    async fetchUnderlyingYahoo(symbol: string) {
      this.loading = true
      try {
        this.underlying = await apiGet<UnderlyingQuote>('/yahoo/underlying', { symbol })
      } catch (e) {
        // swallow to avoid unhandled promise in UI; toast already shown by apiGet
        // keep previous underlying if any
      } finally {
        this.loading = false
      }
    },
    async fetchUnderlyingSeriesYahoo(symbol: string, range: string | null = '1mo', interval: '1d' | '1h' | '1m' = '1d', start?: string, end?: string) {
      try {
        const params: Record<string, any> = { symbol, interval }
        if (start || end) {
          if (start) params.start = start
          if (end) params.end = end
        } else {
          params.range = range ?? '1mo'
        }
        const res = await apiGet<{ symbol: string, points: { t: number, c: number }[] }>(
          '/yahoo/series', params
        )
        this.underlyingSeries = res.points || []
      } catch (e) {
        this.underlyingSeries = []
      }
    },
    async fetchChain(symbol: string, expiry: string, right: 'C' | 'P', strikesCsv?: string) {
      this.loading = true
      try {
        this.chain = await apiGet<ChainItem[]>('/market/chain', { symbol, expiry, right, strikesCsv })
      } finally {
        this.loading = false
      }
    },
    async fetchOptionQuote(symbol: string, expiry: string, strike: number, right: 'C' | 'P') {
      return await apiGet<OptionQuote>('/market/option-quote', { symbol, expiry, strike, right })
    },
    async fetchCalls(symbol: string, expiry: string, strikesCsv?: string) {
      this.loading = true
      try {
        this.chainCalls = await apiGet<ChainItem[]>('/market/chain', { symbol, expiry, right: 'C', strikesCsv })
      } finally {
        this.loading = false
      }
    },
    async fetchPuts(symbol: string, expiry: string, strikesCsv?: string) {
      this.loading = true
      try {
        this.chainPuts = await apiGet<ChainItem[]>('/market/chain', { symbol, expiry, right: 'P', strikesCsv })
      } finally {
        this.loading = false
      }
    },
    async fetchBothChains(symbol: string, expiry: string, strikesCsv?: string) {
      this.loading = true
      try {
        const [calls, puts] = await Promise.all([
          apiGet<ChainItem[]>('/market/chain', { symbol, expiry, right: 'C', strikesCsv }),
          apiGet<ChainItem[]>('/market/chain', { symbol, expiry, right: 'P', strikesCsv }),
        ])
        this.chainCalls = calls
        this.chainPuts = puts
      } finally {
        this.loading = false
      }
    },
    async fetchBothChainsYahoo(symbol: string, expiryISO: string) {
      // expiryISO: YYYY-MM-DD
      this.loading = true
      try {
        const [callsResp, putsResp] = await Promise.all([
          apiGet<{ results: ChainItem[] }>('/yahoo/option-chain', { symbol, expiry: expiryISO, type: 'calls' }),
          apiGet<{ results: ChainItem[] }>('/yahoo/option-chain', { symbol, expiry: expiryISO, type: 'puts' }),
        ])
        this.chainCalls = callsResp.results || []
        this.chainPuts = putsResp.results || []
      } finally {
        this.loading = false
      }
    },
    async fetchYahooExpirations(symbol: string) {
      try {
        const resp = await apiGet<{ expirations: string[] }>("/yahoo/expirations", { symbol })
        this.yahooExpirations = resp.expirations || []
        return this.yahooExpirations
      } catch (e) {
        this.yahooExpirations = []
        return []
      }
    },
  },
})


