<template>
  <div class="container section">
    <div class="page-head"><div><h1>Giải bài tập SGK Toán</h1><p>Chọn lớp và bộ sách để xem lời giải chi tiết từng bài, từng trang.</p></div></div>
    <div class="row wrap mb">
      <button class="chip" :class="{ on: !grade }" @click="grade = 0">Tất cả</button>
      <button v-for="g in GRADES" :key="g" class="chip" :class="{ on: grade === g }" @click="grade = g">Lớp {{ g }}</button>
    </div>
    <div v-for="(list, g) in grouped" :key="g" class="mt2">
      <h2 class="h-g"><NuxtLink :to="`/lop-${g}`">Toán lớp {{ g }}</NuxtLink></h2>
      <div class="grid g4">
        <NuxtLink v-for="b in list" :key="b.id" :to="`/${b.path}`" class="card link book">
          <div class="cover" :style="{ background: coverBg(b.grade) }"><b>{{ b.grade }}</b><span>{{ b.kind.toUpperCase() }}</span></div>
          <div><b>{{ b.title }}</b><div class="small muted">{{ b.series }}</div></div>
        </NuxtLink>
      </div>
    </div>
    <Empty v-if="!Object.keys(grouped).length" title="Chưa có sách cho lớp này" icon="book" />
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const grade = ref(0)
const { data: books } = await useAsyncData('books', () => api<any[]>('/books'))
const grouped = computed(() => {
  const out: Record<number, any[]> = {}
  for (const b of books.value || []) if (!grade.value || b.grade === grade.value) (out[b.grade] ||= []).push(b)
  return out
})
const coverBg = (g: number) => ['#A0653A', '#2BB39A', '#7C6CF2', '#FF8A65', '#3B82F6', '#E0A21C'][g % 6]
useSeoMeta({ title: 'Giải bài tập SGK Toán lớp 1–12', description: 'Lời giải chi tiết bài tập SGK Toán Kết nối tri thức, Chân trời sáng tạo, Cánh diều từ lớp 1 đến lớp 12.' })
</script>
<style scoped>
.h-g a { color: var(--ink); }
.book { display: flex; gap: 14px; align-items: center; }
.cover { width: 56px; height: 72px; border-radius: 10px; color: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; flex: none; line-height: 1; }
.cover b { font-size: 24px; font-weight: 900; } .cover span { font-size: 10px; font-weight: 800; }
</style>
