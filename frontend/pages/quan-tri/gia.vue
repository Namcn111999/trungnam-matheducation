<template>
  <div class="stack">
    <div class="page-head"><div><h1>Giá & gói Pro</h1><p>Mọi khoá học, tài liệu, gói thành viên đều có thể miễn phí hoặc trả phí — giá do quản trị quyết định.</p></div><button class="btn" @click="edit({})"><Ico name="plus" :size="16" /> Gói mới</button></div>
    <h3>Gói thành viên</h3>
    <div class="grid g3">
      <div v-for="p in plans" :key="p.id" class="card stack" :class="{ off: !p.is_active }">
        <div class="row between"><b>{{ p.name }}</b><span class="tag" :class="p.is_active ? 'ok' : 'gray'">{{ p.is_active ? 'Đang bán' : 'Tạm ẩn' }}</span></div>
        <span class="price">{{ vnd(p.sale_price ?? p.price) }} <s v-if="p.sale_price != null" class="small muted">{{ vnd(p.price) }}</s></span>
        <span class="small muted">{{ p.duration_days }} ngày · {{ p.max_students }} học sinh · mã {{ p.code }}</span>
        <button class="btn sm soft" style="align-self: flex-start" @click="edit(p)">Sửa</button>
      </div>
    </div>
    <h3 class="mt">Giá khoá học</h3>
    <div class="table-wrap"><table class="table"><thead><tr><th>Khoá học</th><th>Giá gốc</th><th>Giá bán</th><th>Gói Pro học được</th><th>Nổi bật</th><th /></tr></thead><tbody>
      <tr v-for="c in courses" :key="c.id"><td><b>{{ c.title }}</b><div class="tiny muted">Lớp {{ c.grade }} · {{ c.teacher?.full_name }}</div></td>
        <td><input v-model.number="c.price" type="number" min="0" step="1000" class="input" style="width: 130px" /></td>
        <td><input v-model.number="c.sale_price" type="number" min="0" step="1000" class="input" style="width: 130px" placeholder="—" /></td>
        <td><input v-model="c.included_in_pro" type="checkbox" class="cb" /></td><td><input v-model="c.is_featured" type="checkbox" class="cb" /></td>
        <td><button class="btn sm" @click="saveCourse(c)">Lưu</button></td></tr>
    </tbody></table></div>
    <Modal :open="!!f" :title="f?.id ? 'Sửa gói' : 'Gói mới'" @close="f = null">
      <form v-if="f" class="stack" @submit.prevent="savePlan">
        <div class="grid g2"><label class="field"><span>Mã gói</span><input v-model="f.code" class="input" :disabled="!!f.id" pattern="[a-z0-9_]{3,40}" required /></label><label class="field"><span>Tên</span><input v-model="f.name" class="input" required /></label></div>
        <div class="grid g2"><label class="field"><span>Giá (đ)</span><input v-model.number="f.price" type="number" min="0" step="1000" class="input" required /></label><label class="field"><span>Giá khuyến mãi</span><input v-model.number="f.sale_price" type="number" min="0" step="1000" class="input" /></label></div>
        <div class="grid g2"><label class="field"><span>Thời hạn (ngày)</span><input v-model.number="f.duration_days" type="number" min="1" class="input" required /></label><label class="field"><span>Số học sinh dùng chung</span><input v-model.number="f.max_students" type="number" min="1" max="6" class="input" /></label></div>
        <label class="field"><span>Mô tả</span><input v-model="f.description" class="input" /></label>
        <label class="field"><span>Quyền lợi (mỗi dòng một ý)</span><textarea v-model="f.featuresText" class="textarea" rows="4" /></label>
        <label class="check"><input v-model="f.is_active" type="checkbox" /> Đang bán</label>
        <button class="btn">Lưu gói</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const toast = useToast()
const plans = ref<any[]>([]); const courses = ref<any[]>([]); const f = ref<any>(null)
async function load() { plans.value = await api('/admin/plans'); courses.value = (await api<any>('/teacher/courses', { query: { size: 100 } })).items }
onMounted(load)
function edit(p: any) { f.value = { code: '', name: '', price: 0, sale_price: null, duration_days: 30, max_students: 1, description: '', is_active: true, ...p, featuresText: (p.features || []).join('\n') } }
async function savePlan() {
  const body: any = { ...f.value, features: f.value.featuresText.split('\n').map((s: string) => s.trim()).filter(Boolean), sale_price: f.value.sale_price || null }
  delete body.featuresText; delete body.id
  try { if (f.value.id) { delete body.code; await api(`/admin/plans/${f.value.id}`, { method: 'PATCH', body }) } else await api('/admin/plans', { method: 'POST', body }); f.value = null; toast.ok('Đã lưu gói'); load() } catch (e: any) { toast.bad(e.message) }
}
async function saveCourse(c: any) { try { await api(`/admin/courses/${c.id}/pricing`, { method: 'PATCH', body: { price: c.price, sale_price: c.sale_price === '' || c.sale_price == null ? null : c.sale_price, included_in_pro: !!c.included_in_pro, is_featured: !!c.is_featured } }); toast.ok('Đã cập nhật giá') } catch (e: any) { toast.bad(e.message) } }
useHead({ title: 'Giá & gói' })
</script>
<style scoped>.price { font-size: 24px; font-weight: 900; color: var(--role-t); } .off { opacity: .6; } .cb { width: 20px; height: 20px; accent-color: var(--role-b); }</style>
