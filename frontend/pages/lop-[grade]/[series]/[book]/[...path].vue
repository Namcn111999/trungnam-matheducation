<template>
  <div v-if="d" class="container section sol-grid">
    <article class="stack">
      <nav class="breadcrumb" aria-label="Đường dẫn">
        <NuxtLink :to="`/lop-${d.book.grade}`">Toán {{ d.book.grade }}</NuxtLink> /
        <NuxtLink :to="bookUrl">{{ d.book.title }}</NuxtLink>
        <template v-for="(b, i) in d.breadcrumb" :key="b.path"> / <NuxtLink v-if="i < d.breadcrumb.length - 1" :to="`${bookUrl}/${b.path}`">{{ b.title }}</NuxtLink><span v-else>{{ b.title }}</span></template>
      </nav>
      <h1 class="sol-h">{{ d.node.title }} {{ d.problem ? '' : '' }}<span class="muted"> – {{ d.book.title }}</span></h1>

      <div v-if="d.summary" class="card soft role-student"><h3>Tóm tắt lý thuyết</h3><MathText :text="d.summary" /></div>

      <template v-if="d.problem">
        <div class="card"><div class="card-title">Đề bài <span v-if="d.node.page" class="tag gray">Trang {{ d.node.page }}</span></div><MathText :text="d.problem" /></div>
        <div v-if="d.hint" class="card flat hintbox"><b><Ico name="spark" :size="16" /> Gợi ý</b><MathText :text="d.hint" /></div>
        <div class="card role-student">
          <div class="card-title">Lời giải chi tiết <span v-if="d.free_left != null" class="tag">Còn {{ d.free_left }} lượt miễn phí hôm nay</span></div>
          <MathText v-if="d.answer" :text="d.answer" />
          <div v-else class="lock">
            <Ico name="lock" :size="28" />
            <b>{{ lockText.title }}</b><p class="small muted">{{ lockText.text }}</p>
            <NuxtLink :to="lockText.to" class="btn">{{ lockText.cta }}</NuxtLink>
          </div>
        </div>
      </template>

      <div v-if="d.children.length" class="card">
        <h3>Các bài trong mục này</h3>
        <div class="list"><NuxtLink v-for="c in d.children" :key="c.id" :to="`${bookUrl}/${c.path}`" class="li">
          <Ico :name="c.has_solution ? 'check' : 'book'" :size="18" /> {{ c.title }}</NuxtLink></div>
      </div>

      <div class="row between nav2">
        <NuxtLink v-if="d.prev" :to="`${bookUrl}/${d.prev.path}`" class="btn white"><Ico name="back" :size="16" /> {{ d.prev.title }}</NuxtLink><span v-else />
        <NuxtLink v-if="d.next" :to="`${bookUrl}/${d.next.path}`" class="btn white">{{ d.next.title }} <Ico name="chevron" :size="16" /></NuxtLink>
      </div>
    </article>
    <aside class="stack side">
      <div class="card role-arena soft"><b>Luyện thêm cùng bạn bè?</b><p class="small">Thử sức ở Đấu trường Toán lớp {{ d.book.grade }}.</p><NuxtLink to="/dau-truong" class="btn cta sm">Vào đấu</NuxtLink></div>
      <div class="card"><b>Chưa hiểu bài?</b><p class="small muted">Đặt câu hỏi, thầy cô và các bạn sẽ trả lời.</p><NuxtLink to="/hoi-dap?ask=1" class="btn soft sm">Hỏi ngay</NuxtLink></div>
      <div class="card"><b>Khoá học lớp {{ d.book.grade }}</b><p class="small muted">Học bài bản qua video ngắn có bài tập.</p><NuxtLink :to="`/khoa-hoc?grade=${d.book.grade}`" class="btn ghost sm">Xem khoá học</NuxtLink></div>
    </aside>
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const { user } = useAuth()
const p = route.params as any
const nodePath = (Array.isArray(p.path) ? p.path : [p.path]).join('/')
const bookUrl = `/lop-${p.grade}/${p.series}/${p.book}`
const site = useRuntimeConfig().public.siteUrl
const { data: d, error, refresh } = await useAsyncData(`sol-${bookUrl}/${nodePath}`, () => api<any>(`/solve/${p.grade}/${p.series}/${p.book}/${nodePath}`, { anon: import.meta.server }))
if (error.value) throw createError({ statusCode: 404, statusMessage: 'Không tìm thấy bài', fatal: true })
onMounted(() => { if (user.value && d.value?.problem) refresh() })  // trang SSR ẩn danh (có cache) → lấy lại theo tài khoản
const lockText = computed(() => ({
  login: { title: 'Đăng nhập để xem lời giải', text: 'Miễn phí — chỉ cần tài khoản học sinh.', cta: 'Đăng nhập', to: `/dang-nhap?next=${route.fullPath}` },
  pro: { title: 'Lời giải dành cho thành viên Pro', text: 'Mở khoá toàn bộ lời giải, video và đề thi.', cta: 'Nâng cấp Pro', to: '/bang-gia' },
  paid: { title: 'Nội dung trả phí', text: 'Mua lẻ hoặc nâng cấp Pro để xem.', cta: 'Xem bảng giá', to: '/bang-gia' },
  limit: { title: 'Bạn đã dùng hết lượt miễn phí hôm nay', text: 'Quay lại ngày mai hoặc nâng cấp Pro để xem không giới hạn.', cta: 'Nâng cấp Pro', to: '/bang-gia' },
} as any)[d.value?.locked || 'login'])
useSeoMeta({ title: () => d.value?.seo_title, description: () => d.value?.seo_description, ogTitle: () => d.value?.seo_title, ogDescription: () => d.value?.seo_description })
useHead({
  link: [{ rel: 'canonical', href: site + route.path }],
  script: [{ type: 'application/ld+json', innerHTML: () => JSON.stringify([
    { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: (d.value?.breadcrumb || []).map((b: any, i: number) => ({ '@type': 'ListItem', position: i + 1, name: b.title, item: site + bookUrl + '/' + b.path })) },
    ...(d.value?.problem ? [{ '@context': 'https://schema.org', '@type': 'QAPage', mainEntity: { '@type': 'Question', name: d.value.seo_title, text: d.value.problem, answerCount: 1, ...(d.value.answer ? { acceptedAnswer: { '@type': 'Answer', text: d.value.answer } } : {}) } }] : []),
  ]) }],
})
</script>
<style scoped>
.sol-grid { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 28px; align-items: start; }
.sol-h { font-size: 30px; }
.hintbox { background: var(--cta-s); border-color: #F7E2AC; }
.lock { text-align: center; padding: 24px; display: flex; flex-direction: column; align-items: center; gap: 6px; color: var(--role-t); }
.lock b { color: var(--ink); font-size: 18px; }
.list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
.li { display: flex; gap: 8px; align-items: center; padding: 8px 10px; border-radius: 10px; color: var(--ink); font-weight: 700; }
.li:hover { background: var(--brand-s); }
.side { position: sticky; top: 92px; }
@media (max-width: 1100px) { .sol-grid { grid-template-columns: 1fr; } .side { position: static; } }
@media (max-width: 700px) { .list { grid-template-columns: 1fr; } .sol-h { font-size: 24px; } .nav2 { flex-direction: column; align-items: stretch; } }
</style>
