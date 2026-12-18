<script setup lang="ts">
import { sub } from 'date-fns'
import type { DropdownMenuItem } from '@nuxt/ui'
import type { Period, Range, Holding, HoldingHistory, HoldingType } from '~/types'

const props = defineProps<{
  id: string
  type: HoldingType
}>()

const route = useRoute()
const holdingId = computed(() => route.params.id as string)
const holdingType = computed(() => route.query.type as HoldingType)

const {data: holding, status, error} = await useAsyncData<HoldingHistory>(
  `holding-${holdingId.value}`,
  () => $fetch<HoldingHistory>(
    `/api/holdings/${encodeURIComponent(holdingId.value)}/history`,
    {
      query: {
        type: holdingType.value
      }
    }
  ),
  {
    watch: [holdingId, holdingType]
  }
)

const holdingData = computed(() =>
  holding.value?.holding
)

const { isNotificationsSlideoverOpen } = useDashboard()

const range = shallowRef<Range>({
  start: sub(new Date(), { days: 14 }),
  end: new Date()
})
const period = ref<Period>('daily')
</script>

<template>
  <UDashboardPanel id="holding">
    <template #header>
      <UDashboardNavbar :title="holdingData?.name ?? 'Holding name N/A'" :ui="{ right: 'gap-3' }">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>

        <template #right>
          <!-- <UDropdownMenu :items="items">
            <UButton icon="i-lucide-plus" size="md" class="rounded-full" />
          </UDropdownMenu> -->
        </template>
      </UDashboardNavbar>

      <UDashboardToolbar>
        <template #left>
          <!-- NOTE: The `-ms-1` class is used to align with the `DashboardSidebarCollapse` button here. -->
          <HomeDateRangePicker v-model="range" class="-ms-1" />

          <HomePeriodSelect v-model="period" :range="range" />
        </template>
      </UDashboardToolbar>
    </template>

    <template #body>
      <HistoryChart :id="holdingId" :type="holdingType" :period="period" :range="range" />
    </template>
  </UDashboardPanel>
</template>
