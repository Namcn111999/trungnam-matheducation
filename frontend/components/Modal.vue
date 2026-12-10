<template>
  <Teleport to="body">
    <div v-if="open" class="modal-bg" @click.self="$emit('close')">
      <div class="modal" role="dialog" aria-modal="true" :style="{ maxWidth: width + 'px' }">
        <div class="row between mb">
          <h3 style="margin: 0">{{ title }}</h3>
          <button class="icon-btn" aria-label="Đóng" @click="$emit('close')"><Ico name="x" /></button>
        </div>
        <slot />
      </div>
    </div>
  </Teleport>
</template>
<script setup lang="ts">
withDefaults(defineProps<{ open: boolean; title?: string; width?: number }>(), { width: 520 })
defineEmits(['close'])
</script>
