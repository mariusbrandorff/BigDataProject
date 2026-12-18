//import { defineEventHandler, getRouterParam, createError } from 'h3'
import { defineEventHandler, getQuery, createError } from 'h3'
import type { HoldingPrice } from '~/types'

const prices: Record<string, HoldingPrice[]> = {
  // Stocks
  AAPL: [
    { id: 'AAPL', bid: 10, high: 17, low: 14, timestamp: '2026-12-08T10:00:00Z' },
    { id: 'AAPL', bid: 140, high: 120, low: 100, timestamp: '2026-12-09T10:00:00Z' },
    { id: 'AAPL', bid: 16, high: 18, low: 15, timestamp: '2026-12-10T10:00:00Z' },
    { id: 'AAPL', bid: 160, high: 185, low: 150, timestamp: '2026-12-11T10:00:00Z' },
    { id: 'AAPL', bid: 16, high: 18, low: 15, timestamp: '2026-12-12T10:00:00Z' },
    { id: 'AAPL', bid: 160, high: 15, low: 150, timestamp: '2026-12-13T10:00:00Z' },
    { id: 'AAPL', bid: 160, high: 185, low: 10, timestamp: '2026-12-14T10:00:00Z' },
    { id: 'AAPL', bid: 60, high: 15, low: 50, timestamp: '2026-12-15T10:00:00Z' },
    { id: 'AAPL', bid: 10, high: 18, low: 150, timestamp: '2026-12-16T10:00:00Z' },
    { id: 'AAPL', bid: 160, high: 185, low: 150, timestamp: '2026-12-17T10:00:00Z' }
  ],
  MSFT: [
    { id: 'MSFT', bid: 420, high: 435, low: 410, timestamp: '2026-12-15T10:00:00Z' },
    { id: 'MSFT', bid: 425, high: 440, low: 415, timestamp: '2026-12-16T10:00:00Z' },
    { id: 'MSFT', bid: 430, high: 445, low: 420, timestamp: '2026-12-17T10:00:00Z' }
  ],
  NVDA: [
    { id: 'NVDA', bid: 130, high: 140, low: 125, timestamp: '2026-12-15T10:00:00Z' },
    { id: 'NVDA', bid: 135, high: 145, low: 128, timestamp: '2026-12-16T10:00:00Z' },
    { id: 'NVDA', bid: 140, high: 150, low: 135, timestamp: '2026-12-17T10:00:00Z' }
  ],

  // Counter-Strike
  'cs-001': [
    { id: 'cs-001', bid: 25, high: 30, low: 22, timestamp: '2026-12-15T10:00:00Z' },
    { id: 'cs-001', bid: 27, high: 32, low: 24, timestamp: '2026-12-16T10:00:00Z' },
    { id: 'cs-001', bid: 29, high: 35, low: 26, timestamp: '2026-12-17T10:00:00Z' }
  ],

  // Pokémon
  'pk-001': [
    { id: 'pk-001', bid: 100, high: 120, low: 90, timestamp: '2026-12-15T10:00:00Z' },
    { id: 'pk-001', bid: 110, high: 130, low: 100, timestamp: '2026-12-16T10:00:00Z' },
    { id: 'pk-001', bid: 120, high: 140, low: 110, timestamp: '2026-12-17T10:00:00Z' }
  ]
}

export default defineEventHandler((event) => {
  const id = getQuery(event).id

  if (typeof id !== 'string' || !prices[id]) {
    throw createError({
      statusCode: 404,
      statusMessage: 'Holding prices not found'
    })
  }

  return prices[id]
})