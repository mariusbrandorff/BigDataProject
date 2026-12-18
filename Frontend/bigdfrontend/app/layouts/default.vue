<script setup lang="ts">
import type { NavigationMenuItem } from '@nuxt/ui'
import NewHolding from '~/components/holdings/NewHolding.vue'

const route = useRoute()
const toast = useToast()

const { isOpen } = useHoldingsSliderover()

const open = ref(false)

const links = computed(() => [[{
  label: 'Home',
  icon: 'i-lucide-house',
  to: '/',
  onSelect: () => {
    open.value = false
  }
}, {
  label: 'Collection',
  icon: 'i-lucide-layout-grid-plus',
  to: '/collection',
  onSelect: () => {
    open.value = false
  }
}, {
  label: 'Categories',
  icon: 'i-lucide-shapes',
  defaultOpen: true,
  type: 'trigger',
  children: [
    {
    label: 'Stocks & Assets',
    icon: 'i-lucide-circle-dollar-sign',
    to: '/categories/stocks',
    class: route.path.startsWith('/categories/stocks')
          ? '!text-[#60a5fa] [&_svg]:!text-[#60a5fa]'
          : '',
    ui: {
      childLinkIcon: '!text-[#60a5fa]'
    },
    onSelect: () => {
      open.value = false
    }
  }, 
  {
    label: 'Pokémon cards',
    icon: 'i-lucide-playing-cards-fan',
    to: '/categories/pokemon',
    class: route.path.startsWith('/categories/pokemon')
          ? '!text-[#a78bfa] [&_svg]:!text-[#a78bfa]'
          : '',
    onSelect: () => {
      open.value = false
    }
  }, 
  {
    label: 'Counter-Strike skin',
    icon: 'i-lucide-crosshair',
    to: '/categories/cs',
    class: route.path.startsWith('/categories/cs')
          ? '!text-[#d2ac31] [&_svg]:!text-[#d2ac31]'
          : '',
    onSelect: () => {
      open.value = false
    }
  }
  ]
  }
]] satisfies NavigationMenuItem[][])

const groups = computed(() => [{
  id: 'links',
  label: 'Go to',
  items: links.value.flat()
}, {
  id: 'code',
  label: 'Code',
  items: [{
    id: 'source',
    label: 'View page source',
    icon: 'i-simple-icons-github',
    to: `https://github.com/nuxt-ui-templates/dashboard/blob/main/app/pages${route.path === '/' ? '/index' : route.path}.vue`,
    target: '_blank'
  }]
}])

onMounted(async () => {
  const cookie = useCookie('cookie-consent')
  if (cookie.value === 'accepted') {
    return
  }

  toast.add({
    title: 'We use first-party cookies to enhance your experience on our website.',
    duration: 0,
    close: false,
    actions: [{
      label: 'Accept',
      color: 'neutral',
      variant: 'outline',
      onClick: () => {
        cookie.value = 'accepted'
      }
    }, {
      label: 'Opt out',
      color: 'neutral',
      variant: 'ghost'
    }]
  })
})
</script>

<template>
  <UDashboardGroup unit="rem">
    <UDashboardSidebar
      id="default"
      v-model:open="open"
      collapsible
      resizable
      class="bg-elevated/25"
      :ui="{ footer: 'lg:border-t lg:border-default' }"
    >
      <template #header="{ collapsed }">
        <TeamsMenu :collapsed="collapsed" />
      </template>

      <template #default="{ collapsed }">
        <UDashboardSearchButton :collapsed="collapsed" class="bg-transparent ring-default" />

        <NewHolding :collapsed="collapsed" />

        <UNavigationMenu
          :collapsed="collapsed"
          :items="links[0]"
          orientation="vertical"
          tooltip
          popover
        />
      </template>

      <template #footer="{ collapsed }">
        <UserMenu :collapsed="collapsed" />
      </template>
    </UDashboardSidebar>
    <UDashboardSearch :groups="groups" />

    <slot />
    <USlideover
      v-model:open="isOpen"
      title="New Holding"
      description="Add a new holding to your collection."
    >
      <template #body>
        <HoldingsForm @success="isOpen = false" />
      </template>
    </USlideover>
  </UDashboardGroup>
</template>
