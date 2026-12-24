import type { AvatarProps } from '@nuxt/ui'

export type UserStatus = 'subscribed' | 'unsubscribed' | 'bounced'
export type SaleStatus = 'paid' | 'failed' | 'refunded'
export type HoldingType = 'cs' | 'pokemon' | 'stocks'
export type Period = 'daily' | 'weekly' | 'monthly'

export interface Stat {
  title: string
  icon: string
  value: number | string
  variation: number
  formatter?: (value: number) => string
}
export interface Range {
  start: Date
  end: Date
}

export interface Holding {
  id: string
  name: string
  type: HoldingType
}

export interface HoldingPrice {
  id: string //Holding.id
  bid: number
  high: number
  low: number
  timestamp: string
}

export interface HoldingHistory {
  holding: Holding
  prices: HoldingPrice[]
}

export interface VolatilityTick {
  id: string
  topic: string
  observed_variance: number
  predicted_variance: number
  predicted_volatility: number
  timestamp: string
}