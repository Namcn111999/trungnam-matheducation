<template>
  <div>
    <div class="page-head"><div><h1>Khoá học của tôi</h1><p>{{ list.length }} khoá học đang học</p></div><NuxtLink to="/khoa-hoc" class="btn ghost">Thêm khoá học</NuxtLink></div>
    <div class="grid g3">
      <div v-for="c in list" :key="c.course.id" class="card stack">
        <span class="tag brand" style="align-self: flex-start">Lớp {{ c.course.grade }}</span>
        <b style="font-size: 18px">{{ c.course.title }}</b>
        <div class="progress"><i :style="{ width: c.progress_percent + '%' }" /></div>
        <span class="small muted">Hoàn thành {{ Math.round(c.progress_percent) }}%{{ c.expires_at ? ' · hết hạn ' + dateVN(c.expires_at) : '' }}</span>
        <div class="row"><NuxtLink :to="c.last_lesson_id ? `/hoc-sinh/hoc/${c.last_lesson_id}` : `/khoa-hoc/${c.course.slug}`" class="btn">Học tiếp</NuxtLink><NuxtLink :to="`/khoa-hoc/${c.course.slug}`" class="btn white">Nội dung</NuxtLink></div>
      </div>
    </div>
    <Empty v-if="loaded && !list.length" title="Bạn chưa có khoá học nào" icon="play"><NuxtLink to="/khoa-hoc" class="btn">Khám phá khoá học</NuxtLink></Empty>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student'] })
const { api } = useApi()
const list = ref<any[]>([]); const loaded = ref(false)
onMounted(async () => { list.value = await api('/me/courses'); loaded.value = true })
useHead({ title: 'Khoá học của tôi' })
</script>
