<script setup lang="ts">
import type { HoldingType } from '~/types'

const categories = [
    { label: 'Stock & Assets', value: 'stock' },
    { label: 'Pokémon cards', value: 'pokemon' },
    { label: 'Counter-Strike skins', value: 'cs' },
] satisfies { label: string, value: HoldingType }[]

const selectedCategory = ref<HoldingType>('stock')

const categoryLabel = computed(() =>
    categories.find(category => category.value === selectedCategory.value)?.label
)
</script>

<template>
  <UCard :ui="{ root: 'overflow-visible', body: 'p-0! overflow-hidden rounded-b-[inherit]' }">
    <template #header>
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p class="text-xs text-muted uppercase mb-1.5">
            Price history
          </p>
          <p class="text-xl font-semibold text-highlighted">
            {{ categoryLabel }}
          </p>
          <p class="text-sm text-muted mt-1">
            Historical price performance
          </p>
        </div>

        <USelect
          v-model="selectedCategory"
          :items="categories"
          value-key="value"
          label-key="label"
          class="w-full sm:w-56"
        />
      </div>
    </template>

    <div class="flex flex-col items-center justify-center py-16 px-6 text-center">
      <div class="rounded-full bg-primary/10 p-4 mb-4">
        <UIcon
          name="i-lucide-chart-no-axes-combined"
          class="size-8 text-primary"
        />
      </div>

      <p class="font-medium text-highlighted">
        No price history available yet
      </p>

      <p class="text-sm text-muted mt-1 max-w-sm">
        Historical prices for {{ categoryLabel }} will appear here once price data is connected.
      </p>
    </div>
  </UCard>
</template>