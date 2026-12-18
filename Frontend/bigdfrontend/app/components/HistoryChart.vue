<script setup lang="ts">
import { eachDayOfInterval, eachWeekOfInterval, eachMonthOfInterval, format } from 'date-fns'
import type { Period, Range, Holding, HoldingPrice, HoldingHistory, HoldingType } from '~/types'

const props = defineProps<{
  id: string
  type: HoldingType
  period: Period
  range: Range
}>()

type ApiPriceRecord = {
  id: string
  bid: number
  high: number
  low: number
  timestamp: string
}

type DataRecord = {
  date: string
  bid: number
  high: number
  low: number
  timestamp: string
}

const formatNumber = new Intl.NumberFormat('en', { style: 'currency', currency: 'USD', maximumFractionDigits: 8 }).format

const formatDate = (date: Date): string => {
  return ({
    daily: format(date, 'd MMM'),
    weekly: format(date, 'd MMM yyyy'),
    monthly: format(date, 'MMM yyy')
  })[props.period]
}

/*// This is only for mock data
const {data, status, error} = await useFetch<HoldingPrice[]>(
  () => `/api/holdingPrice`,
  {
    query: {
      id: props.id
    }
  }
)
console.log('Holding ID:', props.id)
console.log('API data:', data.value)
console.log('API error:', error.value)
console.log('Fetch status:', status.value)
*/

// Use this when the api endpoint is up and running
const {data, error, status} = await useAsyncData<ApiPriceRecord[]>(
  `chart-${props.type}-${props.id}`,
  () => $fetch<ApiPriceRecord[]>(
      `/api/holdings/${encodeURIComponent(props.id)}/price`,
      {
        query: {
          type: props.type
        }
      }
  ),
  {
    watch: [
      () => props.id,
      () => props.type
    ],
    default: () => []
  }
)

// Logs for debugging
console.log('Holding ID:', props.id)
console.log('API data:', data.value)
console.log('API error:', error.value)
console.log('Fetch status:', status.value)

const sortedRecords = computed(() =>
  [...data.value].sort(
    (a,b) =>
      new Date(a.timestamp).getTime() -
      new Date(b.timestamp).getTime()
  )
)

const latest = computed(() => data.value?.at(-1))

const chartData = computed(() =>
  sortedRecords.value.map(record => ({
    date: formatDate(new Date(record.timestamp)),
    timestamp: record.timestamp,
    high: record.high,
    low: record.low,
    bid: record.bid
  }))
)

</script>

<template>
  <UCard :ui="{ root: 'overflow-visible', body: 'p-0! overflow-hidden rounded-b-[inherit]' }">
    <template #header>
      <div class="grid grid-cols-3 gap-4">
        <div>
          <p class="text-xs text-muted uppercase mb-1.5">
            Current high
          </p>
          <p class="text-3xl text-highlighted font-semibold">
            {{ latest ? formatNumber(latest.high): 'N/A' }}
          </p>
        </div>

        <div>
          <p class="text-xs text-muted uppercase mb-1.5">
            Current low
          </p>
          <p class="text-3xl text-highlighted font-semibold">
            {{ latest ? formatNumber(latest.low): 'N/A' }}
          </p>
        </div>
        <div>
          <p class="text-xs text-muted uppercase mb-1.5">
            Current bid
          </p>
          <p class="text-3xl text-highlighted font-semibold">
            {{ latest ? formatNumber(latest.bid): 'N/A' }}
          </p>
        </div>
      </div>
    </template>

    <UChart
      type="area"
      curve="monotone"
      :data="chartData"
      index="timestamp"
      :categories="[
        { key: 'high', label: 'Highest price' },
        { key: 'low', label: 'Lowest price' },
        { key: 'bid', label: 'Bid price' }
      ]"
      :x-axis="false"
      :y-axis="false"
      :grid="true"
      :format="formatNumber"
      :aspect-ratio="3"
      :initial-width="1152"
      class="-my-px"
      aria-label="high"
    />
  </UCard>
</template>
