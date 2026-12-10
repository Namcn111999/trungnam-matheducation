<template>
  <svg aria-hidden="true" :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    :stroke-width="sw" stroke-linecap="round" stroke-linejoin="round" style="flex: none" v-html="ICONS[name] || ''" />
</template>
<script setup lang="ts">
import { ICONS } from '~/utils/icons'
withDefaults(defineProps<{ name: string; size?: number; sw?: number }>(), { size: 20, sw: 2 })
</script>
