<script setup lang="ts">
import { eachDayOfInterval, eachWeekOfInterval, eachMonthOfInterval, format } from 'date-fns'
import type { Period, Range, Holding, HoldingPrice, HoldingHistory } from '~/types'

const props = defineProps<{
  id: string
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

const formatNumber = new Intl.NumberFormat('en', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format

const formatDate = (date: Date): string => {
  return ({
    daily: format(date, 'd MMM'),
    weekly: format(date, 'd MMM yyyy'),
    monthly: format(date, 'MMM yyy')
  })[props.period]
}

// This is only for mock data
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

/*// Use this when the api endpoint is up and running
const {data, error, status} = await useAsyncData<DataRecord[]>(
  `chart-${props.id}`,
  async () => {
    const records = await $fetch<ApiPriceRecord[]>(
      `/api/${props.id}/history`, // TODO: get right api
      {
        query: {
          start: props.range.start,
          end: props.range.end
        }
      }
    )
    const sortedRecords = [...records].sort(
      (a,b) =>
        new Date(a.timestamp).getTime() -
        new Date(b.timestamp).getTime()
    )
    return sortedRecords.map(record => ({
      date: formatDate(new Date(record.timestamp)),
      timestamp: record.timestamp,
      high: record.high,
      low: record.low,
      bid: record.bid
    }))
  },
  {
    watch: [
      () => props.id,
      () => props.period,
      () => props.range
    ],
    default: () => []
  }
)
*/
const latest = computed(() => data.value?.at(-1))

const chartData = computed(() =>
  (data.value ?? []).map(record => ({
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
      index="date"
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
