<template>
  <span v-if="inline" class="math-text" v-html="html" />
  <div v-else class="math-text" v-html="html" />
</template>
<script setup lang="ts">
// Markdown + công thức LaTeX ($...$, $$...$$) — render được cả trên máy chủ (SEO)
import katex from 'katex'
import { marked } from 'marked'
const props = defineProps<{ text?: string | null; inline?: boolean }>()

function renderMath(src: string): string {
  const store: string[] = []
  const keep = (h: string) => `@@M${store.push(h) - 1}@@`
  let s = src.replace(/\$\$([\s\S]+?)\$\$/g, (_, t) => keep(safe(t, true)))
  s = s.replace(/\\\[([\s\S]+?)\\\]/g, (_, t) => keep(safe(t, true)))
  s = s.replace(/\$([^$\n]+?)\$/g, (_, t) => keep(safe(t, false)))
  s = s.replace(/\\\((.+?)\\\)/g, (_, t) => keep(safe(t, false)))
  s = escapeHtml(s)
  const out = props.inline ? marked.parseInline(s, { async: false }) as string : marked.parse(s, { async: false, breaks: true }) as string
  return out.replace(/@@M(\d+)@@/g, (_, i) => store[+i])
}
function safe(tex: string, display: boolean) {
  try { return katex.renderToString(tex, { displayMode: display, throwOnError: false, strict: 'ignore' }) } catch { return tex }
}
function escapeHtml(s: string) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}
const html = computed(() => renderMath(props.text || ''))
</script>
