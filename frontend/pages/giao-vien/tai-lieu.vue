<template>
  <div class="stack">
    <div class="page-head"><div><h1>Tài liệu</h1><p>Tải lên đề thi, chuyên đề, phiếu bài tập cho học sinh.</p></div><button class="btn" @click="open = true"><Ico name="upload" :size="16" /> Tải tài liệu</button></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Tài liệu</th><th>Loại</th><th>Lớp</th><th>Quyền xem</th><th>Lượt tải</th><th /></tr></thead><tbody>
      <tr v-for="d in list" :key="d.id"><td><NuxtLink :to="`/tai-lieu/${d.slug}`" class="bold">{{ d.title }}</NuxtLink></td><td>{{ d.category }}</td><td>{{ d.grade || '–' }}</td>
        <td><select :value="d.access" class="select" style="width: 140px; padding: 6px 10px" @change="(e: any) => patch(d, { access: e.target.value })"><option v-for="(v, k) in ACCESS" :key="k" :value="k" :disabled="k === 'paid' && !isAdmin">{{ v }}</option></select></td>
        <td>{{ d.downloads }}</td><td class="row"><button class="btn sm white" @click="patch(d, { is_published: !d.is_published })">{{ d.is_published ? 'Ẩn' : 'Hiện' }}</button><button class="icon-btn" aria-label="Xoá" @click="del(d)"><Ico name="trash" :size="16" /></button></td></tr>
    </tbody></table></div>
    <Empty v-if="loaded && !list.length" title="Chưa có tài liệu" icon="file" />
    <Modal :open="open" title="Tải tài liệu" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <label class="field"><span>Tệp (PDF, Word…)</span><input type="file" class="input" required @change="(e: any) => (file = e.target.files[0])" /></label>
        <label class="field"><span>Tên tài liệu</span><input v-model="f.title" class="input" required minlength="3" /></label>
        <div class="grid g2"><label class="field"><span>Loại</span><select v-model="f.category" class="select"><option v-for="c in cats" :key="c">{{ c }}</option></select></label>
          <label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option :value="null">Không</option><option v-for="g in GRADES" :key="g" :value="g">{{ g }}</option></select></label></div>
        <label class="field"><span>Ai được tải</span><select v-model="f.access" class="select"><option value="free">Mọi người</option><option value="login">Thành viên đăng nhập</option><option value="pro">Thành viên Pro</option><option v-if="isAdmin" value="paid">Bán lẻ</option></select></label>
        <label v-if="f.access === 'paid'" class="field"><span>Giá bán (đ)</span><input v-model.number="f.price" type="number" min="1000" step="1000" class="input" /></label>
        <label class="field"><span>Mô tả</span><textarea v-model="f.description" class="textarea" rows="3" /></label>
        <label class="field"><span>Nội dung xem trước (tuỳ chọn, hỗ trợ $LaTeX$)</span><textarea v-model="f.preview_text" class="textarea" rows="3" /></label>
        <button class="btn" :disabled="busy">{{ busy ? 'Đang tải…' : 'Đăng tài liệu' }}</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const { api, base, access } = useApi()
const { user } = useAuth()
const toast = useToast()
const isAdmin = computed(() => user.value?.role === 'admin')
const cats = ['Đề thi', 'Chuyên đề', 'Phiếu bài tập', 'Đề cương ôn tập', 'Bồi dưỡng HSG', 'Bài giảng']
const list = ref<any[]>([]); const loaded = ref(false); const open = ref(false); const busy = ref(false); const file = ref<File | null>(null)
const f = reactive<any>({ title: '', category: 'Đề thi', grade: null, access: 'login', price: 0, description: '', preview_text: '' })
const load = async () => { list.value = (await api<any>('/teacher/documents', { query: { size: 100 } })).items; loaded.value = true }
onMounted(load)
async function create() {
  busy.value = true
  try {
    const fd = new FormData(); fd.append('file', file.value!)
    const m = await $fetch<any>(base + '/media/upload', { method: 'POST', body: fd, headers: { Authorization: `Bearer ${access.value}` } })
    await api('/teacher/documents', { method: 'POST', body: { ...f, file_id: m.id } }); open.value = false; toast.ok('Đã đăng tài liệu'); load()
  } catch (e: any) { toast.bad(e.message || 'Không tải được tệp') }
  busy.value = false
}
async function patch(d: any, body: any) { try { await api(`/teacher/documents/${d.id}`, { method: 'PATCH', body }); load() } catch (e: any) { toast.bad(e.message) } }
async function del(d: any) { if (confirm('Xoá tài liệu?')) { await api(`/teacher/documents/${d.id}`, { method: 'DELETE' }); load() } }
useHead({ title: 'Tài liệu' })
</script>
