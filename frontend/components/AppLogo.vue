<template>
  <NuxtLink to="/" class="logo" aria-label="Trung Nam - Math Education, về trang chủ">
    <svg :width="size" :height="size" viewBox="0 0 48 48" aria-hidden="true">
      <rect width="48" height="48" rx="14" fill="#A0653A" />
      <path d="M24.5 21c-3.4-2.4-7.8-3.1-12-2.4v15.6c4.2-.7 8.6 0 12 2.4z" fill="#FFFFFF" />
      <path d="M24.5 21c3.4-2.4 7.8-3.1 12-2.4v15.6c-4.2-.7-8.6 0-12 2.4z" fill="#FFF0DC" />
      <path d="M27.5 23.5c2-.9 4.2-1.2 6.5-1M27.5 27.5c2-.9 4.2-1.2 6.5-1" stroke="#E5B887" stroke-width="1.4" stroke-linecap="round" fill="none" />
      <path d="M5.5 26h3.8l3.6 6.5L18.6 10H42" fill="none" stroke="#FFC978" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    <span v-if="!compact" class="logo-text"><b>Trung Nam</b><small>Math Education</small></span>
  </NuxtLink>
</template>
<script setup lang="ts">
withDefaults(defineProps<{ size?: number; compact?: boolean }>(), { size: 40, compact: false })
</script>
<style scoped>
.logo { display: inline-flex; align-items: center; gap: 10px; color: var(--ink); }
.logo:hover { color: var(--ink); }
.logo-text { display: flex; flex-direction: column; line-height: 1.05; }
.logo-text b { font-size: 18px; font-weight: 900; }
.logo-text small { font-size: 11.5px; font-weight: 800; color: var(--brand-t); letter-spacing: .06em; text-transform: uppercase; }
</style>
