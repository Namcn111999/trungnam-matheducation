<template>
  <div class="container section">
    <div class="page-head"><div><h1>Khoá học Toán</h1><p>{{ data?.total ?? 0 }} khoá học từ lớp 1 đến lớp 12, ôn thi vào 10, THPT và HSG.</p></div></div>
    <div class="row wrap mb">
      <button class="chip" :class="{ on: !grade }" @click="set({ grade: undefined })">Tất cả lớp</button>
      <button v-for="g in GRADES" :key="g" class="chip" :class="{ on: grade === g }" @click="set({ grade: g })">Lớp {{ g }}</button>
    </div>
    <div class="row wrap mb">
      <input v-model="q" class="input" style="max-width: 320px" placeholder="Tìm khoá học…" @keyup.enter="set({ q })" />
      <select v-model="sort" class="select" style="max-width: 200px" @change="set({ sort })">
        <option value="newest">Mới nhất</option><option value="popular">Nhiều học viên</option>
        <option value="price_asc">Giá thấp → cao</option><option value="price_desc">Giá cao → thấp</option>
      </select>
      <button v-for="t in topics || []" :key="t" class="chip" :class="{ on: topic === t }" @click="set({ topic: topic === t ? undefined : t })">{{ t }}</button>
    </div>
    <div v-if="pending" class="grid g4"><div v-for="i in 8" :key="i" class="skeleton" style="height: 300px" /></div>
    <div v-else-if="data?.items?.length" class="grid g4"><CourseCard v-for="c in data.items" :key="c.id" :c="c" /></div>
    <Empty v-else title="Chưa có khoá học phù hợp" text="Thử chọn lớp khác hoặc bỏ bộ lọc." icon="play" />
    <Pager v-if="data" :page="page" :total="data.total" :size="20" @go="(p) => set({ page: p })" />
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const route = useRoute()
const grade = computed(() => (route.query.grade ? Number(route.query.grade) : undefined))
const topic = computed(() => route.query.topic as string | undefined)
const page = computed(() => Number(route.query.page || 1))
const q = ref((route.query.q as string) || '')
const sort = ref((route.query.sort as string) || 'newest')
const set = (p: Record<string, any>) => navigateTo({ query: { ...route.query, page: undefined, ...p } })
const { data, pending } = await useAsyncData('courses', () => api('/courses', { query: { grade: grade.value, topic: topic.value, q: route.query.q, sort: route.query.sort, page: page.value, size: 20 } }), { watch: [() => route.query] })
const { data: topics } = await useAsyncData('topics', () => api<string[]>('/courses/topics').catch(() => []))
useSeoMeta({ title: () => (grade.value ? `Khoá học Toán lớp ${grade.value}` : 'Khoá học Toán lớp 1–12'), description: 'Khoá học Toán video ngắn gọn, có bài tập và đề kiểm tra chấm điểm tự động.' })
</script>
