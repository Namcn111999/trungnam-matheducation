<template>
  <div class="stack">
    <div class="page-head"><div><h1>Giáo án</h1><p>Theo Phụ lục IV – Công văn 5512. Dán giáo án có sẵn, nhờ AI soạn, hoặc soạn mới.</p></div>
      <div class="row"><button class="btn white" @click="blank">Soạn trống</button><button class="btn" @click="tab = 'new'"><Ico name="spark" :size="16" /> Tạo từ văn bản / AI</button></div></div>
    <div class="tabs"><button :class="{ on: tab === 'mine' }" @click="tab = 'mine'">Của tôi</button><button :class="{ on: tab === 'shared' }" @click="tab = 'shared'">Thư viện chia sẻ</button><button :class="{ on: tab === 'new' }" @click="tab = 'new'">Tạo mới</button></div>
    <div v-if="tab !== 'new'" class="grid g3">
      <NuxtLink v-for="p in plans" :key="p.id" :to="`/giao-vien/giao-an/${p.id}`" class="card link stack"><div class="row wrap"><span class="tag">Lớp {{ p.grade }}</span><span class="tag gray">{{ p.periods }} tiết</span><span v-if="p.is_shared" class="tag ok">Chia sẻ</span></div>
        <b>{{ p.title }}</b><span class="small muted">{{ p.sections.activities?.length || 0 }} hoạt động · sửa {{ ago(p.updated_at) }}</span></NuxtLink>
      <Empty v-if="loaded && !plans.length" title="Chưa có giáo án" icon="layers" />
    </div>
    <div v-else class="grid g-side">
      <div class="card stack">
        <textarea v-model="text" class="textarea mono" rows="22" placeholder="Dán giáo án (theo mẫu 5512) vào đây…" @input="schedule" />
        <div v-if="parsed" class="row wrap"><span class="tag ok">{{ parsed.info.title || 'Chưa có tên bài' }}</span><span class="tag gray">Lớp {{ parsed.info.grade || '?' }} · {{ parsed.info.periods }} tiết</span><span class="tag">{{ parsed.sections.activities.length }} hoạt động</span>
          <span v-for="w in parsed.warnings" :key="w" class="tag warn">{{ w }}</span></div>
        <button class="btn" style="align-self: flex-start" :disabled="!parsed?.info.title" @click="create">Lưu giáo án</button>
      </div>
      <AiPanel kind="lesson_plan" @text="(t) => { text = t; parse() }" />
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const { api } = useApi()
const tab = ref('mine'); const plans = ref<any[]>([]); const loaded = ref(false); const text = ref(''); const parsed = ref<any>(null)
async function load() { if (tab.value === 'new') return; plans.value = await api('/teacher/lesson-plans', { query: { shared: tab.value === 'shared' || undefined } }); loaded.value = true }
watch(tab, load); onMounted(load)
let t: any
function schedule() { clearTimeout(t); t = setTimeout(parse, 500) }
async function parse() { if (text.value.length > 20) parsed.value = await api('/teacher/lesson-plans/parse', { method: 'POST', body: { text: text.value } }) }
async function create() {
  const p = await api<any>('/teacher/lesson-plans', { method: 'POST', body: { title: parsed.value.info.title, grade: parsed.value.info.grade || 6, periods: parsed.value.info.periods || 1, sections: parsed.value.sections, source_text: text.value } })
  navigateTo(`/giao-vien/giao-an/${p.id}`)
}
async function blank() { const p = await api<any>('/teacher/lesson-plans', { method: 'POST', body: { title: 'Bài dạy mới', grade: 6 } }); navigateTo(`/giao-vien/giao-an/${p.id}`) }
useHead({ title: 'Giáo án' })
</script>
