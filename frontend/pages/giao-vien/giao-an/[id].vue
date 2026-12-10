<template>
  <div v-if="p" class="stack" style="max-width: 980px">
    <NuxtLink to="/giao-vien/giao-an" class="small bold"><Ico name="back" :size="14" /> Giáo án</NuxtLink>
    <div class="card stack">
      <div class="grid g3"><label class="field" style="grid-column: span 2"><span>Tên bài dạy</span><input v-model="p.title" class="input" /></label>
        <div class="grid g2"><label class="field"><span>Lớp</span><select v-model.number="p.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">{{ g }}</option></select></label>
          <label class="field"><span>Số tiết</span><input v-model.number="p.periods" type="number" min="1" class="input" /></label></div></div>
      <div class="row wrap"><button class="btn" @click="save">Lưu</button><button class="btn ghost" @click="docx"><Ico name="download" :size="16" /> Xuất Word</button>
        <label class="check"><input v-model="p.is_shared" type="checkbox" /> Chia sẻ cho giáo viên khác</label><button class="btn white sm" @click="dup">Nhân bản</button></div>
    </div>
    <div class="card stack"><h3>I. Mục tiêu</h3>
      <label class="field"><span>1. Kiến thức</span><textarea v-model="s.objectives.knowledge" class="textarea" rows="3" /></label>
      <label class="field"><span>2. Năng lực</span><textarea v-model="s.objectives.competence" class="textarea" rows="3" /></label>
      <label class="field"><span>3. Phẩm chất</span><textarea v-model="s.objectives.qualities" class="textarea" rows="2" /></label></div>
    <div class="card stack"><h3>II. Thiết bị dạy học và học liệu</h3><textarea v-model="s.equipment" class="textarea" rows="3" /></div>
    <div class="card stack"><div class="row between"><h3 style="margin: 0">III. Tiến trình dạy học</h3><button class="btn sm soft" @click="add">+ Hoạt động</button></div>
      <div v-for="(a, i) in s.activities" :key="i" class="act stack">
        <div class="row"><b>Hoạt động {{ i + 1 }}:</b><input v-model="a.name" class="input grow" /><input v-model.number="a.minutes" type="number" class="input" style="width: 90px" placeholder="phút" /><button class="icon-btn" aria-label="Xoá hoạt động" @click="s.activities.splice(i, 1)"><Ico name="trash" :size="16" /></button></div>
        <label v-for="k in keys" :key="k[0]" class="field"><span>{{ k[1] }}</span><textarea v-model="a[k[0]]" class="textarea" rows="2" /></label>
      </div></div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const route = useRoute()
const { api, base, access } = useApi()
const toast = useToast()
const p = ref<any>(null)
const s = computed(() => p.value.sections)
const keys = [['goal', 'a) Mục tiêu'], ['content', 'b) Nội dung'], ['product', 'c) Sản phẩm'], ['organization', 'd) Tổ chức thực hiện']]
onMounted(async () => { p.value = await api(`/teacher/lesson-plans/${route.params.id}`) })
const add = () => s.value.activities.push({ name: '', minutes: null, goal: '', content: '', product: '', organization: '' })
async function save() { try { await api(`/teacher/lesson-plans/${p.value.id}`, { method: 'PUT', body: { title: p.value.title, grade: p.value.grade, periods: p.value.periods, sections: p.value.sections, is_shared: p.value.is_shared } }); toast.ok('Đã lưu giáo án') } catch (e: any) { toast.bad(e.message) } }
async function docx() {
  await save()
  const blob = await $fetch<Blob>(`${base}/teacher/lesson-plans/${p.value.id}/docx`, { headers: { Authorization: `Bearer ${access.value}` }, responseType: 'blob' })
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `Giao-an-${p.value.title}.docx`; a.click()
}
async function dup() { const c = await api<any>(`/teacher/lesson-plans/${p.value.id}/duplicate`, { method: 'POST' }); navigateTo(`/giao-vien/giao-an/${c.id}`) }
useHead({ title: 'Soạn giáo án' })
</script>
<style scoped>.act { padding: 16px; border-radius: 16px; background: #FFFCF8; border: 1px solid var(--line); }</style>
