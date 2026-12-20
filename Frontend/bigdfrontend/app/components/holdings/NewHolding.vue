<script setup lang="ts">

const props = defineProps<{
    collapsed?: boolean
}>()

const { isOpen } = useHoldingsSliderover()

const items = [[
    {
        label: 'New Holding',
        icon: 'i-luicide-plus-circle',
        onSelect: () => {
            isOpen.value = true
        }
    }
]] satisfies DropdownMenuItem[][]
</script>

<template>
    <UButton
      :label="props.collapsed ? undefined : 'New Holding'"
      icon="i-lucide-plus"
      block
      :square="props.collapsed"
      color="primary"
      variant="soft"
      @click="isOpen = true"
    />
</template>