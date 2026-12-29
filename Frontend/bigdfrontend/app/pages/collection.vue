<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import { upperFirst } from 'scule'
import { 
  getPaginationRowModel, 
  type Row 
} from '@tanstack/table-core'

import type { Holding, HoldingPrice, HoldingType } from '~/types'

const UButton = resolveComponent('UButton')
const UDropdownMenu = resolveComponent('UDropdownMenu')
const UCheckbox = resolveComponent('UCheckbox')

const toast = useToast()
const table = useTemplateRef('table')

const columnFilters = ref([{
  id: 'name',
  value: ''
}])

const columnVisibility = ref({})
const rowSelection = ref({})
const pagination = ref({
  pageIndex: 0,
  pageSize: 10
})

const {data, status, error} = await useAsyncData<Holding[]>(
  `all-holdings`,
  () => $fetch<Holding[]>(
    `/api/holdings/holdingList`
  ),
  {
    default: () => []
  }
)

const {
  volatility,
  livePrices,
  connect,
  disconnect,
  getKey
} = useLiveHoldings()

watch(
  data,
  (holdings) => {
    if (holdings.length) {
      connect(holdings)
    } else {
      disconnect()
    }
  },
  {immediate: true}
)
onUnmounted(disconnect)

const prices = ref<Record<string, HoldingPrice | null>>({})
async function fetchHoldingPrices() {
  try {
    const results = await Promise.all(
      data.value.map(async (holding) => {
        const key = `${holding.type}:${holding.id}`

        try {
          const records = await $fetch<HoldingPrice[]>(
            `/api/holdings/${encodeURIComponent(holding.name)}/price`,
            {
              query: {
                type: holding.type
              }
            }
          )

          const latest = records.length 
          ? [...records].sort(
            (a, b) =>
              new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
          )[0] ?? null
          : null 
          return [key, latest] as const
        } catch (error) {
            console.error(`Price fetch failed for ${holding.name}:`, error)
            return [key, null] as const
        }
      })
    )
    prices.value = Object.fromEntries(results)
  } catch (error) {
    console.error(`Failed to fetch holding prices:`, error)
  }
}

watch (
  data, 
  (holdings) => {
    if (holdings.length) {
      fetchHoldingPrices()
    }
  }, {immediate: true}
)

const search = computed({
  get: (): string => {
    return (
      table.value?.tableApi
        ?.getColumn('name')
        ?.getFilterValue() as string
    ) || ''
  },
  set: (value: string) => {
    table.value?.tableApi
      ?.getColumn('name')
      ?.setFilterValue(value || undefined)
  }
})

const typeFilter = ref<'all' | HoldingType>('all')

watch(typeFilter, (value) => {
  const column = table.value?.tableApi?.getColumn('type')

  if (!column) return

  column.setFilterValue(
    value === 'all' ? undefined : value
  )
}, { immediate: true}) 

const typeLabels: Record<HoldingType, string> = {
  cs: 'Counter-Strike',
  pokemon: 'Pokémon',
  stocks: 'Stocks'
}

const typeColors: Record<HoldingType, string> = {
  cs: '#d2ac31',
  pokemon: '#a78bfa',
  stocks: '#60a5fa'
}

function formatCurrency(value: number) {
  const currencyFormatter = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })
  return currencyFormatter.format(value)
}

function getEachCategoryValue(type: HoldingType) {
  return data.value
    .filter(holding => holding.type === type)
    .reduce((sum, holding) => {
      const key = `${holding.type}:${holding.id}`
      const price = prices.value[key]

      return sum + (price?.bid ?? 0)
    }, 0)
}

const categoryValues = computed(() => ({
  pokemon: getEachCategoryValue('pokemon'),
  cs: getEachCategoryValue('cs'),
  stocks: getEachCategoryValue('stocks'),
}))

function getPerformance(holding: Holding) {
  const priceKey = `${holding.type}:${holding.id}`
  const liveKey = getKey(holding.type, holding.name)

  const baseline = prices.value[priceKey]
  const live = livePrices.value[liveKey]
  const tick = volatility.value[liveKey]

  console.log('[PERFORMANCE DEBUG]', {
    liveKey,
    tick,
    predicted: tick?.predicted_volatility,
    type: typeof tick?.predicted_volatility
  })

  console.log('[PERFORMANCE] lookup:', {
    name: holding.name,
    id: holding.id,
    key: getKey(holding.type, holding.name),
    volatility: volatility.value[getKey(holding.type, holding.name)]
  })

  return {
    change: !baseline || !live || baseline.bid === 0 
      ? null
      : ((live.bid - baseline.bid) / baseline.bid) * 100, 

      volatility: tick?.predicted_volatility ?? null
  }
}


function getRowItems(row: Row<Holding>) {
  return [
    {
      type: 'label',
      label: 'Holding actions'
    },
    {
      label: 'Copy holding ID',
      icon: 'i-lucide-copy',
      onSelect() {
        navigator.clipboard.writeText(row.original.id.toString())
        
        toast.add({
          title: 'Copied to clipboard',
          description: 'Holding ID copied to clipboard'
        })
      }
    },
    {
      label: 'View price history',
      icon: 'i-lucide-chart-line',
      onSelect() {
        navigateTo({
            path: `/holdings/${encodeURIComponent(row.original.name)}/holding`,
            query: {
              type: row.original.type
            }
        })      
      }
    },
    {
      type: 'separator'
    },
    {
      label: 'Delete holding',
      icon: 'i-lucide-trash',
      color: 'error' as const,
      onSelect() {
        toast.add({
          title: 'Delete not implemented',
          description: 'Deletion will be available once API is connected'
        })
      }
    }
  ]
}

const columns = computed<TableColumn<Holding>[]>(() => {
  volatility.value
  livePrices.value
  prices.value 

  return [
    {
      id: 'select',
      header: ({ table }) =>
        h(UCheckbox, {
          'modelValue': table.getIsSomePageRowsSelected()
            ? 'indeterminate'
            : table.getIsAllPageRowsSelected(),
          'onUpdate:modelValue': (value: boolean | 'indeterminate') =>
            table.toggleAllPageRowsSelected(!!value),
          'ariaLabel': 'Select all'
        }),
      cell: ({ row }) =>
        h(UCheckbox, {
          'modelValue': row.getIsSelected(),
          'onUpdate:modelValue': (value: boolean | 'indeterminate') => 
          row.toggleSelected(!!value),
          'ariaLabel': 'Select row'
        })
    },
    {
      accessorKey: 'name',
      header: 'Holding',
      cell: ({ row }) => {
        return h('div', { class: 'flex flex-col gap-1' }, [
          h('p', { class: 'font-medium text-highlighted' }, row.original.name),
          h('p', { class: 'text-sm text-muted' }, row.original.id)
        ])
      }
    },
    {
      id: 'price',
      header: 'Current price',
      cell: ({ row }) => {
        const key = `${row.original.type}:${row.original.id}`
        const price = prices.value[key]

        if (!price) {
            return h('span', {
              class: 'text-muted text-sm'
            }, 'No price')
        }

        return h('div', {
            class: 'flex flex-col gap-1'
        }, [
          h('span', {
              class: 'font-semibold text-highlighted'
          }, `$${price.bid.toFixed(2)}`),

          h('span', {
              class: 'text-xs text-muted'
          }, `High: $${price.high.toFixed(2)} · Low: $${price.low.toFixed(2)}`),
        ])
      }
    },

    {
      id: 'performance',
      header: 'Performance',
      cell: ({ row  }) => {
        const performance = getPerformance(row.original)

        return h('div', {
          class: 'flex flex-col gap-1'
        }, [
          h('span', {
            class: [
            'font-semibold',
            performance.change === null
              ? 'text-muted'
              : performance.change >= 0
                ? 'text-success'
                : 'text-error'
            ]
          }, performance.change === null 
            ? '-'
            : `${performance.change >= 0 ? '+' : ''}${performance.change.toFixed(2)}%`
          ),

          h('span', {
            class: 'text-xs text-muted'
          }, performance.volatility === null 
            ? 'Volatility: -'
            : `Volatility: ${(performance.volatility * 100).toFixed(2)}%`
          )
        ])
      }
    },


    {
      accessorKey: 'type',
      header: 'Category',
      filterFn: 'equals',
      cell: ({ row }) => {
        const color = typeColors[row.original.type]

        return h('span', {
          class: 'inline-flex items-center rounded-md px-2 py-1 text-xs font-medium border',
          style: {
            backgroundColor: `${color}20`,
            color,
            borderColor: `${color}50`
          }
        }, typeLabels[row.original.type])
      }
    },

    {
      id: 'actions',
      cell: ({ row }) => {
        return h(
          'div',
          { class: 'text-right' },
          h(
            UDropdownMenu,
            {
              content: {
                align: 'end'
              },
              items: getRowItems(row)
            },
            () =>
              h(UButton, {
                icon: 'i-lucide-ellipsis-vertical',
                color: 'neutral',
                variant: 'ghost',
                class: 'ml-auto'
              })
          )
        )
      }
    }
  ]
})

const totalHoldings = computed(() => data.value?.length ?? 0)

const categoryCounts = computed(() => ({
  cs: data.value.filter(item => item.type === 'cs').length,
  pokemon: data.value.filter(item => item.type === 'pokemon').length,
  stocks: data.value.filter(item => item.type === 'stocks').length
}))

const totalCategories = computed(() => {
  return new Set(data.value.map(item => item.type)).size
})
</script>


<template>
  <UDashboardPanel id="holdings">
    <template #header>
      <UDashboardNavbar title="Collection">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>

        <template #right>
          <AssetsAddModal />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <!-- Collection statistics -->
      <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        <UCard>
          <p class="text-sm text-muted">Total holdings</p>
          <p class="text-2xl font-semibold">
            {{ totalHoldings }}
          </p>
        </UCard>

        <UCard>
          <p class="text-sm text-muted">Total value of collection:</p>
          <p class="text-2xl font-semibold">
            {{ formatCurrency(categoryValues.cs+categoryValues.pokemon+categoryValues.stocks) }}
          </p>
        </UCard>

        <UCard class="relative overflow-hidden">
          <div class="absolute left-0 top-0 h-full w-1 rounded-l-lg" style="background-color: #d2ac31" />
          
          <div class="pl-2">
              <p class="text-sm font-medium text-muted">Counter-Strike</p>
              <p class="text-2xl font-semibold mt-1">
                {{ formatCurrency(categoryValues.cs) }}
              </p>
              <p class="text-xs text-muted mt-2">
                {{ categoryCounts.cs }} {{categoryCounts.cs === 1 ? 'holding' : 'holdings'}}
              </p>
          </div>
        </UCard>

        <UCard class="relative overflow-hidden">
          <div class="absolute left-0 top-0 h-full w-1 rounded-l-lg" style="background-color: #a78bfa" />
          
          <div class="pl-2">
              <p class="text-sm font-medium text-muted">Pokémon</p>
              <p class="text-2xl font-semibold mt-1">
                {{ formatCurrency(categoryValues.pokemon) }}
              </p>
              <p class="text-xs text-muted mt-2">
                {{ categoryCounts.pokemon }} {{categoryCounts.pokemon === 1 ? 'holding' : 'holdings'}}
              </p>
          </div>
        </UCard>

        <UCard class="relative overflow-hidden">
          <div class="absolute left-0 top-0 h-full w-1 rounded-l-lg" style="background-color: #60a5fa" />
          
          <div class="pl-2">
              <p class="text-sm font-medium text-muted">Stocks & Asset</p>
              <p class="text-2xl font-semibold mt-1">
                {{ formatCurrency(categoryValues.stocks) }}
              </p>
              <p class="text-xs text-muted mt-2">
                {{ categoryCounts.stocks }} {{categoryCounts.stocks === 1 ? 'holding' : 'holdings'}}
              </p>
          </div>
        </UCard>
        
      </div>

      <!-- Search and filters -->
      <div class="flex flex-wrap items-center justify-between gap-2">
        <UInput
          v-model="search"
          class="max-w-sm"
          icon="i-lucide-search"
          placeholder="Search holdings..."
        />

        <div class="flex flex-wrap items-center gap-2">
          <USelect
            v-model="typeFilter"
            :items="[
              { label: 'All holdings', value: 'all' },
              { label: 'Counter-Strike', value: 'cs' },
              { label: 'Pokémon', value: 'pokemon' },
              { label: 'Stocks', value: 'stocks' }
            ]"
            placeholder="Category"
            class="min-w-36"
          />

          <UDropdownMenu
            :items="
              table?.tableApi
                ?.getAllColumns()
                .filter(column => column.getCanHide())
                .map(column => ({
                  label: upperFirst(column.id),
                  type: 'checkbox' as const,
                  checked: column.getIsVisible(),
                  onUpdateChecked(checked: boolean) {
                    table?.tableApi
                      ?.getColumn(column.id)
                      ?.toggleVisibility(checked)
                  },
                  onSelect(e?: Event) {
                    e?.preventDefault()
                  }
                }))
            "
            :content="{ align: 'end' }"
          >
            <UButton
              label="Display"
              color="neutral"
              variant="outline"
              trailing-icon="i-lucide-settings-2"
            />
          </UDropdownMenu>
        </div>
      </div>

      <!-- Holdings table -->
      <UTable
        ref="table"
        v-model:column-filters="columnFilters"
        v-model:column-visibility="columnVisibility"
        v-model:row-selection="rowSelection"
        v-model:pagination="pagination"
        :pagination-options="{
          getPaginationRowModel: getPaginationRowModel()
        }"
        class="shrink-0"
        :data="data"
        :columns="columns"
        :loading="status === 'pending'"
        :ui="{
          base: 'table-fixed border-separate border-spacing-0',
          thead: '[&>tr]:bg-elevated/50 [&>tr]:after:content-none',
          tbody: '[&>tr]:last:[&>td]:border-b-0',
          th: 'py-2 first:rounded-l-lg last:rounded-r-lg border-y border-default first:border-l last:border-r',
          td: 'border-b border-default',
          separator: 'h-0'
        }"
      />

      <!-- Pagination -->
      <div class="flex items-center justify-between gap-3 border-t border-default pt-4 mt-auto">
        <div class="text-sm text-muted">
          {{ table?.tableApi?.getFilteredSelectedRowModel().rows.length || 0 }}
          of
          {{ table?.tableApi?.getFilteredRowModel().rows.length || 0 }}
          holdings selected.
        </div>

        <UPagination
          :default-page="(table?.tableApi?.getState().pagination.pageIndex || 0) + 1"
          :items-per-page="table?.tableApi?.getState().pagination.pageSize"
          :total="table?.tableApi?.getFilteredRowModel().rows.length"
          @update:page="(p: number) => table?.tableApi?.setPageIndex(p - 1)"
        />
      </div>
    </template>
  </UDashboardPanel>
</template>