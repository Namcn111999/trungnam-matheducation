<template>
  <img v-if="src" :src="src" :alt="alt" loading="lazy" style="border-radius: 12px; max-height: 480px" />
  <div v-else class="skeleton" style="height: 160px; width: 240px" />
</template>
<script setup lang="ts">
// Ảnh riêng tư: xin link có thời hạn rồi mới hiển thị
const props = withDefaults(defineProps<{ id: number; alt?: string }>(), { alt: 'Ảnh đính kèm' })
const { api } = useApi()
const src = ref('')
onMounted(async () => { try { src.value = (await api<any>(`/media/${props.id}/download`, { query: { redirect: false } })).url } catch {} })
</script>
