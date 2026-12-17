import { defineEventHandler } from 'h3'
import type { Holding } from '~/types'

const holdings: Holding[] = [
  // Stocks
  { id: 'AAPL', name: 'Apple Inc.', type: 'stock' },
  { id: 'MSFT', name: 'Microsoft Corporation', type: 'stock' },
  { id: 'NVDA', name: 'NVIDIA Corporation', type: 'stock' },
  { id: 'GOOGL', name: 'Alphabet Inc.', type: 'stock' },
  { id: 'AMZN', name: 'Amazon.com Inc.', type: 'stock' },
  { id: 'TSLA', name: 'Tesla Inc.', type: 'stock' },
  { id: 'META', name: 'Meta Platforms Inc.', type: 'stock' },
  { id: 'AMD', name: 'Advanced Micro Devices', type: 'stock' },
  { id: 'NFLX', name: 'Netflix Inc.', type: 'stock' },
  { id: 'V', name: 'Visa Inc.', type: 'stock' },

  // Counter-Strike
  { id: 'cs-001', name: 'AK-47 | Redline', type: 'cs' },
  { id: 'cs-002', name: 'AWP | Dragon Lore', type: 'cs' },
  { id: 'cs-003', name: 'Karambit | Doppler', type: 'cs' },
  { id: 'cs-004', name: 'M4A4 | Howl', type: 'cs' },
  { id: 'cs-005', name: 'Butterfly Knife | Fade', type: 'cs' },

  // Pokémon
  { id: 'pk-001', name: 'Charizard ex', type: 'pokemon' },
  { id: 'pk-002', name: 'Pikachu Illustrator', type: 'pokemon' },
  { id: 'pk-003', name: 'Umbreon VMAX Alt Art', type: 'pokemon' },
  { id: 'pk-004', name: 'Lugia V Alt Art', type: 'pokemon' },
  { id: 'pk-005', name: 'Mewtwo GX Shiny', type: 'pokemon' }
]

export default defineEventHandler(() => {
  return holdings
})
