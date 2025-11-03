<template>
  <form @submit.prevent="onSubmit" class="row">
    <input v-model="local" placeholder="Symbol e.g., AAPL" />
    <button type="submit">Load</button>
  </form>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{ modelValue?: string }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: string): void; (e: 'select', v: string): void }>()
const local = ref(props.modelValue ?? '')
watch(() => props.modelValue, v => (local.value = v ?? ''))

function onSubmit() {
  emit('update:modelValue', local.value.trim().toUpperCase())
  emit('select', local.value.trim().toUpperCase())
}
</script>

<style scoped>
.row { display: flex; gap: 8px; }
input { padding: 6px 8px; }
</style>


