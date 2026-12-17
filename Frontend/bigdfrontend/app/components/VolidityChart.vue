<script setup lang="ts">
import { eachDayOfInterval, eachWeekOfInterval, eachMonthOfInterval, format } from 'date-fns'
import type { Period, Range } from '~/types'

const props = defineProps<{
  id: number
  period: Period
  range: Range
}>()

type ApiPriceRecord = {
  topic: string
  id: number
  bid: number
  high: number
  low: number
  timestamp: string
}

type DataRecord = {
  date: string
  high: number
  low: number
  bid: number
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

const {data, error, status} = await useAsyncData<DataRecord[]>(
  `chart-${props.id}`,
  async () => {
    const records = await $fetch<ApiPriceRecord[]>(
      `/api/${props.id}`, // TODO: get right api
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

const total = computed(() => ({
  high: data.value.reduce((acc: number, { high }) => high, 0),
  low: data.value.reduce((acc: number, { low }) => low, 0),
  bid: data.value.reduce((acc: number, { bid }) => bid, 0)
  })
)

const latest = computed(() => data.value.at(-1))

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
      :data="data"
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
