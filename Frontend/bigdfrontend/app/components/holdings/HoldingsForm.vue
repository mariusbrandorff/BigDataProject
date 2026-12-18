<script setup lang="ts">
import type { HoldingType } from "~/types"

const emit = defineEmits<{
    success: []
}>()

const name = ref('')
const type = ref('')

const loading = ref(false)
const toast = useToast()

const types = [
    { label: 'Stock or Assets', value: 'stocks' },
    { label: 'Pokémon card', value: 'pokemon' },
    { label: 'Counter-Strike skin', value: 'cs' },
]

const submit = async() => {
    if (!name.value.trim() || !type.value) return
        
      try{
          await $fetch(`/api/holdings/post/${encodeURIComponent(type.value)}/${encodeURIComponent(name.value.trim())}`,
        {
          method: `POST`
        }
    )

    console.log(`200 successful`)
    toast.add({
        title: 'The Holding has been added to your collection',
        color: 'success'
    })

    name.value = ''
    type.value = ''
    emit ('success')

    } catch (error) {
          console.error("Faild to POST: ", error)

          toast.add({
                title: 'The Holding couldnt be added...',
                color: 'error'
        }) 
    } finally {
        loading.value = false
    }
}

</script>

<template>
  <form class="space-y-4" @submit.prevent="submit">
    <UFormField label="Name" required>
      <UInput
        v-model="name"
        placeholder="e.g. Bitcoin"
        class="w-full"
      />
    </UFormField>

    <UFormField label="Type" required>
      <USelect
        v-model="type"
        :items="types"
        value-key="value"
        placeholder="Select a type"
        class="w-full"
      />
    </UFormField>

    <UButton
      type="submit"
      label="Create Holding"
      icon="i-lucide-send"
      block
      :loading = "loading"
      :disabled="!name.trim() || !type"
    />
  </form>
</template>