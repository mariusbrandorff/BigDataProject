<script setup lang="ts">
import type { Holding } from '~/types'

/* // For mock data
const { data: holdings } = await useFetch<Holding[]>('/api/holdings', {
    default: () => []
})*/

const {data: holdings, status, error} = await useAsyncData<Holding[]>(
  `overview-holdings`,
  () => $fetch<Holding[]>(
    `/api/holdings/holdingList`
  ),
  {
    default: () => []
  }
)

const stats = computed(() => [
    {
        title: 'Total holdings',
        icon: 'i-lucide-layers',
        value: holdings.value.length
    }, {   
        title: 'Stocks & Assets',
        icon: 'i-lucide-circle-dollar-sign',
        color: '#60a5fa',
        value: holdings.value.filter(h => h.type === 'stocks').length,
        to: '/categories/stocks'
    }, {   
        title: 'Pokémon cards',
        icon: 'i-lucide-playing-cards-fan',
        color: '#a78bfa',
        value: holdings.value.filter(h => h.type === 'pokemon').length,
        to: '/categories/pokemon'
    }, {   
        title: 'Counter-Strike skin',
        icon: 'i-lucide-crosshair',
        color: '#d2ac31',
        value: holdings.value.filter(h => h.type === 'cs').length,
        to: '/categories/cs'
    }
])
</script>

<template>
  <UPageGrid class="lg:grid-cols-4 gap-4 sm:gap-6 lg:gap-px">
    <UPageCard
  v-for="stat in stats"
  :key="stat.title"
  :title="stat.title"
  variant="subtle"
  :ui="{
    container: 'gap-y-1.5',
    wrapper: 'items-start'
  }"
  class="lg:rounded-none first:rounded-l-lg last:rounded-r-lg hover:z-1"
>
  <template #leading>
    <span
      class="p-2.5 rounded-full ring ring-inset flex items-center justify-center"
      :style="{
        backgroundColor: `${stat.color}20`,
        color: stat.color,
        '--tw-ring-color': `${stat.color}50`
      }"
    >
      <UIcon :name="stat.icon" class="size-5" />
    </span>
  </template>

  <span class="text-2xl font-semibold text-highlighted">
    {{ stat.value }}
  </span>
</UPageCard>
  </UPageGrid>
</template>