<template>
  <div v-if="pages > 1" class="row center mt2" style="justify-content: center">
    <button class="btn white sm" :disabled="page <= 1" @click="$emit('go', page - 1)">Trước</button>
    <span class="small bold">Trang {{ page }} / {{ pages }}</span>
    <button class="btn white sm" :disabled="page >= pages" @click="$emit('go', page + 1)">Sau</button>
  </div>
</template>
<script setup lang="ts">
const props = defineProps<{ page: number; total: number; size: number }>()
defineEmits(['go'])
const pages = computed(() => Math.max(1, Math.ceil(props.total / props.size)))
</script>
