<template>
  <div v-if="data" class="container section">
    <div class="breadcrumb"><NuxtLink to="/giai-bai-tap">Giải bài tập</NuxtLink> / <NuxtLink :to="`/lop-${data.book.grade}`">Lớp {{ data.book.grade }}</NuxtLink> / <span>{{ data.book.title }}</span></div>
    <div class="page-head"><div><h1>Giải {{ data.book.title }}</h1><p>{{ data.book.series }} · Lời giải chi tiết tất cả bài tập</p></div></div>
    <div class="stack">
      <div v-for="ch in data.nodes" :key="ch.id" class="card">
        <h2 class="h-ch">{{ ch.title }}</h2>
        <div class="grid g2">
          <div v-for="ls in ch.children" :key="ls.id" class="ls">
            <NuxtLink :to="link(ls.path)" class="bold">{{ ls.title }}</NuxtLink>
            <div class="ex">
              <NuxtLink v-for="ex in flat(ls.children)" :key="ex.id" :to="link(ex.path)" class="chip small">
                {{ ex.title }}<Ico v-if="ex.access === 'pro'" name="lock" :size="13" /></NuxtLink>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const p = route.params as any
const { data, error } = await useAsyncData(`book-${p.grade}-${p.series}-${p.book}`, () => api<any>(`/books/${p.grade}/${p.series}/${p.book}`))
if (error.value) throw createError({ statusCode: 404, statusMessage: 'Không tìm thấy sách', fatal: true })
const link = (path: string) => `/lop-${p.grade}/${p.series}/${p.book}/${path}`
const flat = (nodes: any[]): any[] => nodes.flatMap((n) => [n, ...flat(n.children || [])]).filter((n) => n.kind === 'exercise')
useSeoMeta({ title: () => `Giải ${data.value?.book.title}`, description: () => `Lời giải chi tiết ${data.value?.book.title} (${data.value?.book.series}), đầy đủ các chương, bài.` })
</script>
<style scoped>
.h-ch { font-size: 21px; }
.ls { padding: 10px 0; border-top: 1px dashed var(--line); }
.ex { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.ex .chip { padding: 4px 10px; font-size: 13px; }
</style>
