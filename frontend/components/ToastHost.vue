<template>
  <div class="toast-wrap" aria-live="polite">
    <div v-for="t in items" :key="t.id" class="toast" :class="t.kind">{{ t.text }}</div>
  </div>
</template>
<script setup lang="ts">
const { items } = useToast()
</script>
