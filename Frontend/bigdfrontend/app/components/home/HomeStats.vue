<script setup lang="ts">
import type { Holding } from '~/types'

const { data: holdings } = await useFetch<Holding[]>('/api/holdings', {
    default: () => []
})

const stats = computed(() => [
    {
        title: 'Total holdings',
        icon: 'i-lucide-layers',
        value: holdings.value.length
    }, {   
        title: 'Stocks & Assets',
        icon: 'i-lucide-circle-dollar-sign',
        value: holdings.value.filter(h => h.type === 'stock').length,
        to: '/categories/stock'
    }, {   
        title: 'Pokémon cards',
        icon: 'i-lucide-playing-cards-fan',
        value: holdings.value.filter(h => h.type === 'pokemon').length,
        to: '/categories/pokemon'
    }, {   
        title: 'Counter-Strike skin',
        icon: 'i-lucide-crosshair',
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
      :icon="stat.icon"
      :title="stat.title"
      variant="subtle"
      :ui="{
        container: 'gap-y-1.5',
        wrapper: 'items-start',
        leading: 'p-2.5 rounded-full bg-primary/10 ring ring-inset ring-primary/25 flex-col',
        title: 'font-normal text-muted text-xs uppercase'
      }"
      class="lg:rounded-none first:rounded-l-lg last:rounded-r-lg hover:z-1"
    >
      <span class="text-2xl font-semibold text-highlighted">
        {{ stat.value }}
      </span>
    </UPageCard>
  </UPageGrid>
</template>