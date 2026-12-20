<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { Holding, HoldingType } from '~/types'

const UButton = resolveComponent('UButton')
const UDropdownMenu = resolveComponent('UDropdownMenu')

const table = useTemplateRef('table')

const props = defineProps<{
  id: string
  type: HoldingType
  title: string
}>()

/* // For mock data
const { data, status } = await useFetch<Holding[]>('/api/holdings', {
  lazy: true,
  default: () => []
})*/

// Dosen't work: Faild to load holdings
const {data, status, error} = await useAsyncData<Holding[]>(
  `holdings-${props.type}`,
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

const search = ref('')

const filteredHoldings = computed(() => {
    const query = search.value.toLowerCase().trim()

    if (!query) return holdings.value

    return holdings.value.filter(holding =>
        holding.name.toLowerCase().includes(query)
    )
})

const categoryColor = computed(() => {
  const colors: Record<HoldingType, string > = {
    stocks: '#60a5fa',
    pokemon: '#a78bfa',
    cs: '#d2ac31'
  }
  return colors[props.type]
})


const columns: TableColumn<Holding>[] = [
  {
    accessorKey: 'name',
    header: props.title,
    cell: ({ row }) => {
      return h('div', { class: 'flex flex-col gap-1' }, [
        h('p', { class: 'font-medium text-highlighted' }, row.original.name),
        h('p', { class: 'text-sm text-muted' }, row.original.id)
      ])
    }
  },
  {
    id: 'actions',
    cell: ({ row }) => {
      return h(
        'div',
        { class: 'text-right' },
        h(UButton, {
          label: 'View details',
          color: 'neutral',
          variant: 'ghost',
          trailingIcon: 'i-lucide-arrow-up-right',
          onClick: () => navigateTo({
            path: `/holdings/${encodeURIComponent(row.original.name)}/holding`,
            query: {
              type: row.original.type
            }
          })
        })
        )
    }
  }
]

const totalHoldings = computed(() => holdings.value.length)
</script>

<template>
  <UDashboardPanel :id="`category-${type}`">
    <template #header>
      <UDashboardNavbar :title="title">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>

        <template #right>
          <AssetsAddModal />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <!-- Statistics -->
      <div class="grid grid-cols-2 gap-4">
        <UCard>
          <p class="text-sm text-muted">Total {{ title }}</p>
          <p class="text-2xl font-semibold">
            {{ totalHoldings }}
          </p>
        </UCard>

        <UCard>
  <p class="text-sm text-muted">Category</p>
  <p
    class="text-2xl font-semibold"
    :style="{ color: categoryColor }"
  >
    {{ title }}
  </p>
  <div
    class="h-1 rounded-full mt-3"
    :style="{ backgroundColor: categoryColor }"
  />
</UCard>
      </div>

      <!-- Search -->
      <div class="flex items-center justify-between gap-2">
        <UInput
          v-model="search"
          class="max-w-sm"
          icon="i-lucide-search"
          :placeholder="`Search ${title.toLowerCase()}...`"
        />
      </div>

      <!-- Error -->
      <UAlert
        v-if="error"
        color="error"
        title="Failed to load holdings"
        :description="error.message"
      />

      <!-- Table -->
      <UTable
        :data="filteredHoldings"
        :columns="columns"
        :loading="status === 'pending'"
        class="shrink-0"
      />
    </template>
  </UDashboardPanel>
</template>