<template>
  <div class="empty">
    <div class="icbox" style="margin: 0 auto 12px; width: 56px; height: 56px; border-radius: 18px"><Ico :name="icon" :size="26" /></div>
    <b>{{ title }}</b>
    <p v-if="text" class="small">{{ text }}</p>
    <slot />
  </div>
</template>
<script setup lang="ts">
withDefaults(defineProps<{ title: string; text?: string; icon?: string }>(), { icon: 'book' })
</script>
