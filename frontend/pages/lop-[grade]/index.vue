<template>
  <div class="container section">
    <div class="breadcrumb"><NuxtLink to="/">Trang chủ</NuxtLink> / <span>Toán lớp {{ g }}</span></div>
    <div class="hub card soft">
      <div><span class="tag brand">Lớp {{ g }}</span><h1 class="mt">Toán lớp {{ g }}</h1>
        <p class="muted">Giải bài tập SGK, khoá học, đề kiểm tra và tài liệu Toán lớp {{ g }} — tất cả ở một nơi.</p></div>
      <div class="row wrap"><NuxtLink v-for="x in GRADES" :key="x" :to="`/lop-${x}`" class="chip" :class="{ on: x === g }">{{ x }}</NuxtLink></div>
    </div>
    <h2 class="mt2">Giải bài tập SGK</h2>
    <div v-if="books?.length" class="grid g3">
      <NuxtLink v-for="b in books" :key="b.id" :to="`/${b.path}`" class="card link"><b>{{ b.title }}</b><div class="small muted">{{ b.series }}</div></NuxtLink>
    </div>
    <Empty v-else title="Đang cập nhật lời giải" icon="book" />
    <h2 class="mt2">Khoá học</h2>
    <div v-if="courses?.items?.length" class="grid g4 m-scroll"><CourseCard v-for="c in courses.items" :key="c.id" :c="c" /></div>
    <Empty v-else title="Đang cập nhật khoá học" icon="play" />
    <h2 class="mt2">Tài liệu</h2>
    <div v-if="docs?.items?.length" class="grid g3">
      <NuxtLink v-for="d in docs.items" :key="d.id" :to="`/tai-lieu/${d.slug}`" class="card link row"><span class="icbox"><Ico name="file" /></span><div class="grow"><b>{{ d.title }}</b><div class="small muted">{{ d.category }} · {{ ACCESS[d.access] }}</div></div></NuxtLink>
    </div>
    <Empty v-else title="Đang cập nhật tài liệu" icon="file" />
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const g = Number(route.params.grade)
if (!(g >= 1 && g <= 12)) throw createError({ statusCode: 404, statusMessage: 'Không tìm thấy lớp', fatal: true })
const { data: books } = await useAsyncData(`books-${g}`, () => api<any[]>('/books', { query: { grade: g } }))
const { data: courses } = await useAsyncData(`courses-${g}`, () => api('/courses', { query: { grade: g, size: 8 } }))
const { data: docs } = await useAsyncData(`docs-${g}`, () => api('/documents', { query: { grade: g, size: 6 } }))
useSeoMeta({ title: `Toán lớp ${g}: giải bài tập SGK, khoá học, đề thi`, description: `Học tốt Toán lớp ${g}: lời giải SGK chi tiết, khoá học video, đề kiểm tra và tài liệu ôn tập.` })
</script>
<style scoped>.hub { display: flex; justify-content: space-between; gap: 20px; align-items: center; flex-wrap: wrap; }</style>
