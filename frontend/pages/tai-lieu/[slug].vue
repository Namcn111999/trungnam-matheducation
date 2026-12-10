<template>
  <div v-if="d" class="container section g-side grid">
    <div class="stack">
      <div class="breadcrumb"><NuxtLink to="/tai-lieu">Tài liệu</NuxtLink> / <span>{{ d.category }}</span></div>
      <h1>{{ d.title }}</h1>
      <div class="row wrap"><span class="tag brand">{{ d.category }}</span><span v-if="d.grade" class="tag gray">Lớp {{ d.grade }}</span><span class="small muted">{{ d.author_name }} · {{ d.downloads }} lượt tải</span></div>
      <p v-if="d.description">{{ d.description }}</p>
      <div v-if="d.preview_text" class="card"><h3>Xem trước</h3><MathText :text="d.preview_text" /></div>
    </div>
    <aside class="card stack">
      <b class="price">{{ d.access === 'paid' ? money(d.price) : ACCESS[d.access] }}</b>
      <button v-if="d.can_download" class="btn brand block" :disabled="busy" @click="download"><Ico name="download" /> Tải tài liệu</button>
      <template v-else>
        <NuxtLink v-if="!user" :to="`/dang-nhap?next=/tai-lieu/${d.slug}`" class="btn brand block">Đăng nhập để tải</NuxtLink>
        <template v-else>
          <button v-if="d.access === 'paid'" class="btn brand block" @click="navigateTo(`/thanh-toan?doc=${d.id}`)">Mua tài liệu</button>
          <NuxtLink to="/bang-gia" class="btn block" :class="d.access === 'paid' ? 'white' : 'cta'">Nâng cấp Pro – tải không giới hạn</NuxtLink>
        </template>
      </template>
      <p class="tiny muted">Tài liệu chỉ dùng cho mục đích học tập cá nhân.</p>
    </aside>
  </div>
</template>
<script setup lang="ts">
const route = useRoute()
const { api } = useApi()
const { user } = useAuth()
const toast = useToast()
const { data: d, error, refresh } = await useAsyncData(`doc-${route.params.slug}`, () => api<any>(`/documents/${route.params.slug}`, { anon: import.meta.server }))
if (error.value) throw createError({ statusCode: 404, statusMessage: 'Không tìm thấy tài liệu', fatal: true })
onMounted(() => { if (user.value) refresh() })
const busy = ref(false)
async function download() {
  busy.value = true
  try { const r = await api<any>(`/documents/${d.value.slug}/download`); window.open(r.url, '_blank') } catch (e: any) { toast.bad(e.message) }
  busy.value = false
}
useSeoMeta({ title: () => d.value?.title, description: () => d.value?.description || `${d.value?.category} Toán ${d.value?.grade ? 'lớp ' + d.value.grade : ''}` })
</script>
<style scoped>.price { font-size: 26px; font-weight: 900; color: var(--brand-t); }</style>
