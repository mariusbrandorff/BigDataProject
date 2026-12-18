<script setup lang="ts">
import {
    eachDayOfInterval,
    eachWeekOfInterval,
    endOfDay,
    endOfWeek,
    endOfMonth,
    format
} from 'date-fns'

import type { Holding, HoldingPrice, HoldingType, Period, Range } from '~/types'

const props = defineProps<{
  id: string
  type: HoldingType
  title: string
}>()

type PriceHistory = {
    type: Holding['type']
    records: HoldingPrice[]
}

/*
const { data: holdings, error: holdingsError } = await useFetch<Holding[]>(
    '/api/holdings',
    {
        default: () => []
    }
)*/

const {data, statusAPI, errorAPI} = await useAsyncData<Holding[]>(
  `home-holdings`,
  () => $fetch<Holding[]>(
    `/api/holdings/holdingList`
  ),
  {
    default: () => []
  }
)

const holdings = computed(() => 
    data.value.filter(holding => holding.type === props.type)
)

const {
    data: histories,
    status, 
    error
} = await useAsyncData<PriceHistory[]>(
    'overview-price-histories',
    async () => {
        const results = await Promise.all(
            holdings.value.map(async (holding) => {
                try {
                    const records = await $fetch<HoldingPrice[]>('/api/holdingPrice', {
                        query: {
                            id: holding.id
                        }
                    })

                    return {
                        type: holding.type,
                        records: [...records].sort(
                            (a, b) => 
                                new Date(a.timestamp).getTime() - 
                                new Date(b.timestamp).getTime()
                        )
                    }
                } catch (error) {
                    console.warn(`No price history were found for this id: ${holding.id}`, error)
                
                    return{
                        type: holding.type,
                        records: []
                    }
                }
            })
        )
        
        return results        
    },
    {
        watch: [
            () => holdings.value.map(h => h.id).join(',')
        ], 
        default: () => []
    }
)

const range = shallowRef<Range>({
    start: new Date(Date.now() - 14 * 24 * 60 * 60 * 1000),
    end: new Date()
})

const period = ref<Period>('daily')

const formatNumber = (value: number) => 
    new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        maximumFractionDigits: 2
    }).format(value)

function getDates(): Date[] {
    switch (period.value)
    {
        case 'daily':       return eachDayOfInterval(range.value)
        case 'weekly':      return eachWeekOfInterval(range.value)
        case 'monthly':     return eachMonthOfInterval(range.value)
    }
}

function getPeriodEnd(date: Date): Date {
    switch (period.value) {
        case 'daily':       return endOfDay(date)
        case 'weekly':      return endOfWeek(date)
        case 'monthly':     return endOfMonth(date)
    }
}

function formatDate(date: Date): string {
    switch (period.value) {
        case 'daily':       return format(date, 'd MMM')
        case 'weekly':      return format(date, 'd MMM yyyy')
        case 'monthly':     return format(date, 'MMM YYYY')
    }
}

const chartData = computed(() => {
    const dates = getDates()

    return dates.map((date) => {
        const cutoff = getPeriodEnd(date)
        const totals = {
            cs: 0,
            pokemon: 0,
            stocks: 0
        }

        for (const history of histories.value) {
            let latest: HoldingPrice | undefined

            for (const record of history.records) {
                if (new Date(record.timestamp) <= cutoff) {
                    latest = record
                } else {
                    break
                }
            }

            if (latest) {
                totals[history.type] += latest.bid
            }
        }

            return {
                date: formatDate(date),
                timestamp: date.getTime(),
                ...totals,
                total: totals.cs + totals.pokemon + totals.stocks
            }
        })
    })

const latest = computed(() => chartData.value.at(-1))

</script>

<template>
  <UCard :ui="{ root: 'overflow-visible', body: 'p-0! overflow-hidden rounded-b-[inherit]' }">
    <template #header>
      <div class="flex flex-col gap-4">
        <div>
          <p class="text-xs text-muted uppercase mb-1.5">
            Total collection value
          </p>

          <p class="text-3xl text-highlighted font-semibold">
            {{ latest ? formatNumber(latest.total) : formatNumber(0) }}
          </p>
        </div>

        <UDashboardToolbar>
          <template #left>
            <HomeDateRangePicker v-model="range" class="-ms-1" />
            <HomePeriodSelect v-model="period" :range="range" />
          </template>
        </UDashboardToolbar>
      </div>
    </template>

    <UAlert
      v-if="holdingsError || error"
      color="error"
      title="Unable to load price history"
      :description="holdingsError?.message || error?.message"
      class="m-4"
    />

    <div
      v-else-if="status === 'pending'"
      class="py-12 text-center text-muted"
    >
      Loading price history...
    </div>

    <div
      v-else-if="!chartData.length || !histories.some(h => h.records.length)"
      class="py-12 text-center"
    >
      <UIcon
        name="i-lucide-chart-no-axes-combined"
        class="size-8 text-muted mb-3"
      />

      <p class="font-medium text-highlighted">
        No price history available
      </p>

      <p class="text-sm text-muted mt-1">
        Historical prices will appear here once available.
      </p>
    </div>

    <UChart
  type="area"
  curve="monotone"
  :data="chartData"
  index="date"
  :categories="[
    { key: 'cs', label: 'Counter-Strike' },
    { key: 'pokemon', label: 'Pokémon' },
    { key: 'stocks', label: 'Stocks' },
    { key: 'total', label: 'Total' }
  ]"
  :colors="[
    '#d2ac31',
    '#a78bfa',
    '#60a5fa',
    '#22c55e'
  ]"
  :x-axis="false"
  :y-axis="false"
  :grid="true"
  :format="formatNumber"
  :aspect-ratio="3"
  :initial-width="1152"
  class="-my-px"
  aria-label="Collection value history"
/>
  </UCard>
</template>