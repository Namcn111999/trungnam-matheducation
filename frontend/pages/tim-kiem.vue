<template>
  <div class="container section" style="max-width: 900px">
    <h1>Tìm kiếm</h1>
    <form class="row" @submit.prevent="navigateTo({ query: { q: text } })"><input v-model="text" class="input grow" placeholder="Bài 2.4 trang 31, hệ phương trình, đề thi vào 10…" autofocus /><button class="btn brand">Tìm</button></form>
    <template v-if="data">
      <h3 class="mt2">Lời giải bài tập ({{ data.solutions.length }})</h3>
      <NuxtLink v-for="s in data.solutions" :key="s.url" :to="s.url" class="card link res"><b>{{ s.title }}</b><span class="small muted">{{ s.book }}</span></NuxtLink>
      <h3 class="mt2">Khoá học ({{ data.courses.length }})</h3>
      <NuxtLink v-for="s in data.courses" :key="s.url" :to="s.url" class="card link res"><b>{{ s.title }}</b><span class="small muted">Lớp {{ s.grade }}</span></NuxtLink>
      <h3 class="mt2">Tài liệu ({{ data.documents.length }})</h3>
      <NuxtLink v-for="s in data.documents" :key="s.url" :to="s.url" class="card link res"><b>{{ s.title }}</b><span class="small muted">{{ s.category }}</span></NuxtLink>
    </template>
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const text = ref((route.query.q as string) || '')
const { data } = await useAsyncData('search', () => (route.query.q ? api<any>('/search', { query: { q: route.query.q, limit: 20 } }) : Promise.resolve(null)), { watch: [() => route.query.q] })
useSeoMeta({ title: () => (route.query.q ? `Tìm: ${route.query.q}` : 'Tìm kiếm'), robots: 'noindex' })
</script>
<style scoped>.res { display: flex; flex-direction: column; padding: 14px 18px; margin-bottom: 8px; }</style>
