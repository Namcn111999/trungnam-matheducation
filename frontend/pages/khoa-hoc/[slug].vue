<template>
  <div v-if="c">
    <section class="cd-hero">
      <div class="container cd-grid">
        <div>
          <div class="breadcrumb"><NuxtLink to="/khoa-hoc">Khoá học</NuxtLink> / <NuxtLink :to="`/khoa-hoc?grade=${c.grade}`">Lớp {{ c.grade }}</NuxtLink></div>
          <span class="tag brand">{{ c.topic || 'Toán' }} · Lớp {{ c.grade }}</span>
          <h1 class="mt">{{ c.title }}</h1>
          <p class="lead">{{ c.short_description }}</p>
          <div class="row wrap small">
            <span class="row"><span class="avatar" style="width: 32px; height: 32px">{{ initials(c.teacher?.full_name) }}</span><b>{{ c.teacher?.full_name }}</b></span>
            <span class="muted">· {{ c.lesson_count }} bài học · {{ c.student_count }} học viên</span>
            <span v-if="c.access_days" class="muted">· Học trong {{ c.access_days }} ngày</span><span v-else class="muted">· Học trọn đời</span>
          </div>
        </div>
      </div>
    </section>
    <div class="container cd-grid section" style="padding-top: 28px">
      <div class="stack">
        <div v-if="c.description" class="card"><h3>Giới thiệu khoá học</h3><MathText :text="c.description" /></div>
        <div class="card">
          <div class="card-title">Nội dung khoá học <span class="small muted">{{ c.chapters.length }} chương · {{ c.lesson_count }} bài</span></div>
          <details v-for="(ch, i) in c.chapters" :key="ch.id" class="chap" :open="i === 0">
            <summary><b>Chương {{ i + 1 }}. {{ ch.title }}</b><span class="small muted">{{ ch.lessons.length }} bài</span></summary>
            <div v-for="l in ch.lessons" :key="l.id" class="lesson">
              <Ico :name="l.kind === 'video' ? 'play' : l.kind === 'exam' ? 'file' : 'book'" :size="18" />
              <span class="grow">{{ l.title }}</span>
              <NuxtLink v-if="l.is_preview || c.is_enrolled || c.can_manage" :to="`/hoc-sinh/hoc/${l.id}`" class="tag ok">{{ l.is_preview && !c.is_enrolled ? 'Học thử' : 'Học' }}</NuxtLink>
              <Ico v-else name="lock" :size="16" class="muted" />
              <span class="small muted nowrap">{{ duration(l.duration_seconds) }}</span>
            </div>
          </details>
        </div>
      </div>
      <aside class="buy card">
        <div class="thumb" :style="{ background: '#FBF1E6' }"><Ico name="play" :size="40" /></div>
        <div class="row" style="align-items: baseline"><b class="price">{{ money(c.effective_price) }}</b>
          <s v-if="c.sale_price != null && c.sale_price < c.price" class="muted">{{ money(c.price) }}</s></div>
        <template v-if="c.is_enrolled">
          <div class="progress"><i :style="{ width: (c.progress_percent || 0) + '%' }" /></div>
          <span class="small muted">Đã học {{ Math.round(c.progress_percent || 0) }}%</span>
          <NuxtLink :to="firstLesson" class="btn brand block lg">Vào học tiếp</NuxtLink>
        </template>
        <template v-else>
          <button class="btn brand block lg" @click="buy">{{ c.effective_price === 0 ? 'Đăng ký học miễn phí' : 'Mua khoá học' }}</button>
          <NuxtLink v-if="preview" :to="`/hoc-sinh/hoc/${preview}`" class="btn white block">Học thử miễn phí</NuxtLink>
          <NuxtLink to="/bang-gia" class="small center bold">Hoặc nâng cấp Pro để học nhiều khoá</NuxtLink>
        </template>
        <ul class="perks"><li><Ico name="check" :size="16" /> Video bài giảng HD, xem trên mọi thiết bị</li>
          <li><Ico name="check" :size="16" /> Bài tập & đề kiểm tra chấm tự động</li><li><Ico name="check" :size="16" /> Hỏi đáp trực tiếp với giáo viên</li>
          <li><Ico name="check" :size="16" /> Thanh toán QR, kích hoạt ngay</li></ul>
      </aside>
    </div>
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const { user } = useAuth()
const { data: c, error, refresh } = await useAsyncData(`course-${route.params.slug}`, () => api<any>(`/courses/${route.params.slug}`, { anon: import.meta.server }))
onMounted(() => { if (user.value) refresh() })
if (error.value) throw createError({ statusCode: 404, statusMessage: 'Không tìm thấy khoá học', fatal: true })
const preview = computed(() => c.value?.chapters.flatMap((ch: any) => ch.lessons).find((l: any) => l.is_preview)?.id)
const firstLesson = computed(() => { const ls = c.value?.chapters.flatMap((ch: any) => ch.lessons) || []; const next = ls.find((l: any) => !l.completed) || ls[0]; return next ? `/hoc-sinh/hoc/${next.id}` : '/hoc-sinh/khoa-hoc' })
function buy() {
  if (!user.value) return navigateTo({ path: '/dang-nhap', query: { next: route.fullPath } })
  navigateTo({ path: '/thanh-toan', query: { course: c.value.id } })
}
useSeoMeta({ title: () => c.value?.title, description: () => c.value?.short_description || `Khoá học Toán lớp ${c.value?.grade}`, ogTitle: () => c.value?.title })
useHead({ script: [{ type: 'application/ld+json', innerHTML: JSON.stringify({ '@context': 'https://schema.org', '@type': 'Course', name: c.value?.title, description: c.value?.short_description, provider: { '@type': 'Organization', name: 'Trung Nam - Math Education' }, offers: { '@type': 'Offer', price: c.value?.effective_price, priceCurrency: 'VND' } }) }] })
</script>
<style scoped>
.cd-hero { background: linear-gradient(180deg, #FFF6EB, var(--ground)); padding: 36px 0 8px; }
.cd-grid { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 28px; align-items: start; }
.lead { font-size: 18px; color: var(--body); }
.buy { position: sticky; top: 92px; display: flex; flex-direction: column; gap: 12px; }
.thumb { aspect-ratio: 16/9; border-radius: 14px; display: flex; align-items: center; justify-content: center; color: var(--brand-t); }
.price { font-size: 30px; font-weight: 900; color: var(--brand-t); }
.chap { border-top: 1px solid var(--line); padding: 12px 0; }
.chap summary { display: flex; justify-content: space-between; cursor: pointer; list-style: none; gap: 10px; }
.lesson { display: flex; align-items: center; gap: 10px; padding: 9px 4px 9px 12px; font-size: 15px; }
.perks { list-style: none; padding: 0; margin: 6px 0 0; font-size: 14px; color: var(--body); }
.perks li { display: flex; gap: 8px; padding: 4px 0; } .perks svg { color: var(--ok); margin-top: 3px; }
@media (max-width: 1100px) { .cd-grid { grid-template-columns: 1fr; } .buy { position: static; } }
</style>
